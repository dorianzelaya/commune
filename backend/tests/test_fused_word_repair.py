"""The English fused-word repair: 23 restored spaces and nothing else.

These run the real migration against a real SQLite database holding real
verses, because the things that matter here are behavioural: that it
restores exactly one space, that it refuses anything else, that it leaves
Spanish alone, that a second run does nothing, and that the manifest gate
stops a replacement that changed after the review.
"""
import json
import os
import sys

import pytest
from sqlalchemy import create_engine, text as sql
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import migrations.repair_fused_words as rfw          # noqa: E402

# All 23 damaged verses exactly as production holds them, plus the
# clean neighbours the cached rows resolve through. Generated from the
# production export; the damage is real and is not invented here.
VERSES = [
    ('luke', 10, 12, 'Isay to you, it shall be more tolerable for Sodom in that day, than for that city.'),
    ('luke', 12, 59, 'Isay to thee, thou shalt not go out thence, until thou pay the very last mite.'),
    ('luke', 15, 7, 'Isay to you, that even so there shall be joy in Heaven upon one sinner that doth penance, than upon ninety nine just that need not penance.'),
    ('luke', 17, 34, 'Isay to you, in that night there shall be two in one bed: the one shall be taken, and the other shall be left:'),
    ('luke', 18, 8, 'Isay to you that he will quickly revenge them. But yet the Son of man coming, shall he find trow you, faith in the earth?'),
    ('luke', 18, 14, 'Isay to you, this man went down into his house justified more than he: because every one that exalteth himself, shall be humbled; and he that humbleth himself, shall be exalted.'),
    ('mark', 2, 11, 'Isay to thee, arise, take up thy couch, and go into thy house.'),
    ('romans', 11, 11, 'Isay then, have they so stumbled, that they should fall? God forbid. But by their offence, salvation is to the Gentiles, that they may emulate them.'),
    ('2-kings', 19, 36, 'Ithy servant will go forward a little from Jordan with thee: I need not this recompense,'),
    ('ezechiel', 23, 22, 'Therefore Ooliba, thus saith our Lord God: Behold Iwill raise up all thy lovers against thee, of whom thy soul is filled: & I will gather them together against thee round about,'),
    ('genesis', 28, 15, 'And Iwill be thy keeper whither soever thou goest, and will bring thee back into this land: neither will I leave thee, till I shall have accomplished all things which I have said.'),
    ('2-esdras', 4, 13, 'Iset the people in a place behind the wall round about in order, with their swords, and spears, and bows.'),
    ('ecclesiasticus', 51, 26, 'Istretched forth my hands on high, & I lamented foolishness.'),
    ('tobias', 12, 19, 'Iseemed indeed to eat with you, and to drink: but I use an invisible meat and drink, which cannot be seen of men.'),
    ('amos', 4, 11, 'Isubverted you, as God subverted Sodom and Gomorth, and you were made as a fire-brand hastily caught from the burning: & you returned not to me, saith our Lord.'),
    ('job', 10, 22, 'Aland of misery and darkness, where is the shadow of death, and no order, but everlasting horror inhabiteth.'),
    ('acts', 14, 3, 'Along time therefore they abode, dealing confidently in our Lord, who gave testimony to the word of his grace, granting signs and wonders to be done by their hands.'),
    ('ecclesiasticus', 9, 15, 'Anew friend, is as new wine: it shall wax old, and thou shalt drink it with sweetness.'),
    ('exodus', 23, 7, 'Alie thou shalt avoid. The innocent and just person thou shalt not put to death: because I abhor the impious man.'),
    ('2-kings', 22, 9, 'Asmoke arose out of his nostrils, and a fire from his mouth shall devour: coals were kindled from him.'),
    ('proverbs', 22, 14, 'Adeep pit the mouth of a strange woman: he with whom our Lord is angry, shall fall into it.'),
    ('wisdom', 4, 1, 'Ohow beautiful is the chaste generation with glory! For the memory thereof is immortal: because it is known both with God and with men.'),
    ('wisdom', 12, 1, 'Ohow good and sweet is thy spirit o Lord in all!'),
    ('luke', 18, 13, 'And the Publican standing a far off would not so much as lift up his eyes toward Heaven; but he knocked his breast, saying: God be merciful to me a sinner.'),
    ('exodus', 23, 6, "Thou shalt not decline the poor man's judgment."),
    ('exodus', 23, 8, 'Neither shalt thou take bribes, which do blind also the wise, and pervert the words of the just.'),
    ('wisdom', 4, 2, 'When it is present, they imitate it, and they desire it when it hath withdrawn it-self, and it triumpheth crowned for ever, winning the reward of undefiled conflicts.'),
    ('proverbs', 29, 11, 'A fool uttereth all his spirit: a wiseman deferreth and reserveth till afterward.'),
    ('luke', 18, 9, 'And he said also to certain that trusted in themselves as just, and despised others, this parable:'),
    ('luke', 18, 10, 'Two men went up into the Temple to pray: the one a Pharisee, and the other a Publican.'),
    ('luke', 18, 11, 'The Pharisee standing, prayed thus with himself: God, I give thee thanks that I am not as the rest of men, extortioners, unjust, adulterers, as also this Publican.'),
    ('luke', 18, 12, 'I fast twice in a week: I give tithes of all that I possess.'),
]


@pytest.fixture()
def db(monkeypatch):
    engine = create_engine('sqlite://')
    s = sessionmaker(bind=engine)()
    s.execute(sql('create table bible_verses (book_slug text, '
                  'chapter_num int, verse_num int, text text, '
                  'book_title text)'))
    s.execute(sql('create table scripture_passages (id integer primary key, '
                  'category text, reference text, text text, text_es text)'))
    s.execute(sql('create table daily_content (id integer primary key, '
                  'date text, first_reading_ref text, first_reading_text text, '
                  'first_reading_text_es text, psalm_ref text, '
                  'psalm_text text, psalm_text_es text, '
                  'second_reading_ref text, second_reading_text text, '
                  'second_reading_text_es text, gospel_ref text, '
                  'gospel_text text, gospel_text_es text)'))
    s.execute(sql('insert into bible_verses (book_slug, chapter_num, '
                  'verse_num, text, book_title) values (:s,:c,:v,:t,:b)'),
              [{'s': a, 'c': b, 'v': c, 't': d, 'b': a.title()}
               for a, b, c, d in VERSES])
    s.commit()
    monkeypatch.setattr(rfw, 'SessionLocal', lambda: s)
    yield s
    s.close()


def verse(db, slug, ch, v):
    return db.execute(sql('select text from bible_verses where book_slug=:s '
                          'and chapter_num=:c and verse_num=:v'),
                      {'s': slug, 'c': ch, 'v': v}).scalar()


# --------------------------------------------------------------------------
# The splice itself.
# --------------------------------------------------------------------------

def test_the_splice_restores_exactly_one_space():
    out, why = rfw.repaired('Isay to you, this man', 'Isay', 'I say')
    assert out == 'I say to you, this man'
    assert why == ''
    assert len(out) == len('Isay to you, this man') + 1


def test_the_splice_changes_nothing_but_whitespace():
    """Spelling, grammar, capitalisation and punctuation are not touched."""
    src = ('Isubverted you, as God subverted Sodom and Gomorth, and you were '
           'made as a fire-brand hastily caught from the burning: & you '
           'returned not to me, saith our Lord.')
    out, _ = rfw.repaired(src, 'Isubverted', 'I subverted')
    assert out.replace(' ', '') == src.replace(' ', '')
    assert 'Gomorth' in out and 'fire-brand' in out and '& you' in out


def test_an_already_repaired_verse_is_left_alone():
    out, why = rfw.repaired('I say to you', 'Isay', 'I say')
    assert out is None
    assert why == 'already repaired'


def test_a_verse_holding_the_token_twice_is_refused():
    """Two candidates and no way to know which lost the space."""
    out, why = rfw.repaired('Isay this and Isay that', 'Isay', 'I say')
    assert out is None
    assert 'occurs 2 times' in why


def test_the_token_is_matched_on_a_word_boundary_only():
    """'Isay' inside a longer word is not this damage."""
    out, why = rfw.repaired('Isayings of the prophet', 'Isay', 'I say')
    assert out is None
    assert 'not in this verse' in why


def test_a_missing_verse_is_refused_not_invented():
    out, why = rfw.repaired(None, 'Isay', 'I say')
    assert out is None
    assert 'no such verse' in why


# --------------------------------------------------------------------------
# The repair list.
# --------------------------------------------------------------------------

def test_every_repair_is_an_explicit_address_with_its_own_replacement():
    assert len(rfw.REPAIRS) == 23
    keys = [(r[0], r[1], r[2]) for r in rfw.REPAIRS]
    assert len(set(keys)) == 23, 'no address appears twice'
    for slug, ch, v, fused, split, witness, _internal in rfw.REPAIRS:
        assert fused.replace(' ', '') == split.replace(' ', ''), (slug, ch, v)
        assert len(split) == len(fused) + 1, 'one space, no other change'
        assert witness.strip(), f'{slug} {ch}:{v} has no source evidence'


def test_the_names_that_look_like_this_damage_are_not_in_the_list():
    """Aher, Acan, Abed, Arod and Ared are personal names in genealogies and
    were rejected by reading them in context."""
    tokens = {r[3] for r in rfw.REPAIRS}
    for name in ('Aher', 'Acan', 'Abed', 'Arod', 'Ared', 'Herod', 'Ithamar',
                 'Obed', 'Osee', 'Aram'):
        assert name not in tokens


def test_every_write_names_one_address(db, tmp_path, monkeypatch):
    """No pattern, no LIKE, no string replacement in the database.

    Checked against the statements the run actually issues. An earlier
    version of this test read the source text instead and passed against
    code it should have failed, twice, so it reads the statements now.
    """
    log = []
    real = db.execute

    def spy(stmt, params=None, *a, **k):
        log.append((' '.join(str(stmt).lower().split()), params))
        return real(stmt, params, *a, **k) if params is not None else real(stmt)

    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text) "
        "values (1, 'Justice', 'Exodus 23:6-7', 'Alie thou shalt avoid.')"))
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    monkeypatch.setattr(db, 'execute', spy)
    assert rfw.main(['--approved', m, '--apply']) == 0

    writes = [(q, p) for q, p in log if q.startswith('update ')]
    assert writes, 'the run wrote something'
    for q, p in writes:
        assert ' like ' not in q and 'replace(' not in q and 'regexp' not in q
        if 'update bible_verses' in q:
            # one verse, by address, with its exact previous text
            assert 'book_slug = :s' in q and 'chapter_num = :c' in q
            assert 'verse_num = :v' in q and 'text = :old' in q
            assert set(p) == {'new', 'old', 's', 'c', 'v'}
        elif 'update scripture_passages' in q:
            assert 'id = :id' in q and 'text = :old' in q and 'reference = :ref' in q
        else:
            assert 'update daily_content' in q
            assert 'id = :id' in q
    # and nothing was deleted or inserted into the Bible
    assert not [q for q, _p in log
                if q.startswith(('delete from bible_verses',
                                 'insert into bible_verses'))]


# --------------------------------------------------------------------------
# End to end.
# --------------------------------------------------------------------------

def test_a_dry_run_writes_nothing(db, capsys):
    assert rfw.main([]) == 0
    assert verse(db, 'luke', 18, 14).startswith('Isay')
    assert 'Nothing was written' in capsys.readouterr().out


def test_the_manifest_carries_the_exact_current_and_proposed_text(db, tmp_path):
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    entries = json.load(open(m))['entries']
    by = {e['key']: e for e in entries}
    e = by['bible_verses luke 18:14']
    assert e['expected_current'] == verse(db, 'luke', 18, 14)
    assert e['replacement'] == e['expected_current'].replace('Isay', 'I say', 1)
    assert e['reference'] == 'luke 18:14'


def test_the_apply_repairs_only_the_listed_addresses(db, tmp_path):
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    before = db.execute(sql('select count(*) from bible_verses')).scalar()
    assert rfw.main(['--approved', m, '--apply']) == 0
    assert verse(db, 'luke', 18, 14).startswith('I say to you')
    assert verse(db, 'exodus', 23, 7).startswith('A lie thou shalt avoid')
    assert verse(db, 'wisdom', 4, 1).startswith('O how beautiful')
    assert verse(db, 'wisdom', 12, 1).startswith('O how good')
    assert verse(db, 'amos', 4, 11).startswith('I subverted you')
    # untouched, and it was never a candidate
    assert verse(db, 'proverbs', 29, 11).startswith('A fool uttereth')
    assert verse(db, 'luke', 18, 13).startswith('And the Publican')
    assert db.execute(sql('select count(*) from bible_verses')).scalar() == before


def test_running_it_twice_changes_nothing_the_second_time(db, tmp_path, capsys):
    m = str(tmp_path / 'm.json')
    rfw.main(['--write-manifest', m])
    rfw.main(['--approved', m, '--apply'])
    after_first = verse(db, 'luke', 18, 14)
    capsys.readouterr()
    assert rfw.main([]) == 0
    out = capsys.readouterr().out
    assert 'already repaired' in out
    assert verse(db, 'luke', 18, 14) == after_first


def test_a_replacement_altered_after_approval_is_refused(db, tmp_path, capsys):
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    data = json.load(open(m))
    for e in data['entries']:
        e['replacement'] = e['replacement'].upper()
    t = str(tmp_path / 't.json')
    json.dump(data, open(t, 'w'), ensure_ascii=False)
    assert rfw.main(['--approved', t, '--apply']) == 1
    assert 'NOTHING WAS WRITTEN' in capsys.readouterr().out
    assert verse(db, 'luke', 18, 14).startswith('Isay'), 'every verse intact'
    assert verse(db, 'exodus', 23, 7).startswith('Alie')


def test_text_that_moved_since_the_review_blocks_the_whole_run(db, tmp_path, capsys):
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    db.execute(sql("update bible_verses set text = 'edited elsewhere' where "
                   "book_slug='amos' and chapter_num=4 and verse_num=11"))
    db.commit()
    assert rfw.main(['--approved', m, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    # Two guards cover this and the earlier one fires first: the verse is
    # now neither repairable nor already repaired. Either message is a
    # refusal; what matters is that nothing was written.
    assert ('could neither be repaired' in out
            or 'does not propose it' in out), out[-300:]
    assert verse(db, 'luke', 18, 14).startswith('Isay'), 'nothing was written'


def test_the_apply_needs_a_manifest(db, capsys):
    assert rfw.main(['--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert verse(db, 'luke', 18, 14).startswith('Isay')


def test_write_manifest_refuses_to_run_with_apply(db, tmp_path):
    with pytest.raises(SystemExit):
        rfw.main(['--write-manifest', str(tmp_path / 'm.json'), '--apply'])


# --------------------------------------------------------------------------
# Cached English text, and Spanish.
# --------------------------------------------------------------------------

def test_a_cached_seek_passage_is_rebuilt_from_the_repaired_verses(db, tmp_path):
    """Not string-patched: resolved again, so it cannot end up saying
    something the Bible does not."""
    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text, "
        "text_es) values (1, 'Justice', 'Exodus 23:6-7', :t, 'texto es')"),
        {'t': "Thou shalt not decline the poor man's judgment. Alie thou "
              'shalt avoid. The innocent and just person thou shalt not put '
              'to death: because I abhor the impious man.'})
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    assert rfw.main(['--approved', m, '--apply']) == 0
    got = db.execute(sql('select text, text_es from scripture_passages '
                         'where id=1')).first()
    assert 'A lie thou shalt avoid' in got[0]
    assert 'Alie' not in got[0]
    assert got[1] == 'texto es', 'the Spanish column is not touched'


def test_the_manifest_holds_the_rebuilt_cache_text_before_it_is_written(
        db, tmp_path):
    """The dry run resolves through the repairs it is about to make.

    Without that overlay it resolved against the Bible as it still stood,
    proposed the text already there, and the row dropped out of the
    manifest -- leaving the cache contradicting the Bible this migration
    had just corrected.
    """
    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text, "
        "text_es) values (1, 'Chastity', 'Wisdom 4:1', :t, null)"),
        {'t': 'Ohow beautiful is the chaste generation with glory! For the '
              'memory thereof is immortal: because it is known both with '
              'God and with men.'})
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    by = {e['key']: e for e in json.load(open(m))['entries']}
    e = by['scripture_passages #1']
    assert e['expected_current'].startswith('Ohow beautiful')
    assert e['replacement'].startswith('O how beautiful')


def test_a_cached_reading_is_rebuilt_the_same_way(db, tmp_path):
    db.execute(sql(
        "insert into daily_content (id, date, gospel_ref, gospel_text, "
        "gospel_text_es) values (1, '2026-12-08', 'Luke 18:13-14', :t, "
        "'evangelio es')"),
        {'t': 'And the Publican standing a far off would not so much as lift '
              'up his eyes toward Heaven; but he knocked his breast, saying: '
              'God be merciful to me a sinner. Isay to you, this man went '
              'down into his house justified more than he: because every one '
              'that exalteth himself, shall be humbled; and he that humbleth '
              'himself, shall be exalted.'})
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    assert rfw.main(['--approved', m, '--apply']) == 0
    got = db.execute(sql('select gospel_text, gospel_text_es from '
                         'daily_content where id=1')).first()
    assert 'I say to you' in got[0] and 'Isay' not in got[0]
    assert got[1] == 'evangelio es', 'the Spanish column is not touched'


def test_cached_text_whose_words_differ_is_never_rewritten(db, tmp_path):
    """The opt-in flag restores spaces. A cached row whose words are simply
    not our edition's is an editorial matter for the Seek replacement, and
    this migration will not touch it however it is invoked."""
    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text) "
        "values (1, 'Justice', 'Exodus 23:6', "
        "'Do not deny justice to your poor people in their lawsuits.')"))
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m, ]) == 0
    assert rfw.main(['--approved', m, '--apply', '--also-refresh-stale-cache']) == 0
    assert db.execute(sql('select text from scripture_passages where id=1')
                      ).scalar().startswith('Do not deny justice')


def test_space_only_tells_the_two_apart():
    assert rfw.space_only('Afool uttereth', 'A fool uttereth') is True
    assert rfw.space_only('I want wisdom', 'I lack wisdom') is False
    assert rfw.space_only('the Lord', 'our Lord') is False


def test_the_migration_names_no_spanish_column(db):
    """Not bible_verses_es, not text_es, not a flag. Read the source: the
    database here has no Spanish tables at all, so a stray write would be
    an error rather than silent damage, and this says so directly."""
    import inspect
    src = inspect.getsource(rfw)
    body = src[src.index('def main('):]
    for forbidden in ('bible_verses_es', 'bible_editions_es',
                      'seek_migrated', 'readings_migrated'):
        assert forbidden not in body, forbidden
    assert 'text_es' not in body.replace('FORBIDDEN', '')


def test_the_row_count_guard_rolls_the_run_back(db, tmp_path, monkeypatch, capsys):
    """35,856 verses in, 35,856 out. This migration edits text and must
    never add or remove a verse."""
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    real = rfw.english_text

    def sneak(d, reference, source, overlay):
        d.execute(sql("insert into bible_verses (book_slug, chapter_num, "
                      "verse_num, text, book_title) values "
                      "('luke', 99, 99, 'x', 'Luke')"))
        monkeypatch.setattr(rfw, 'english_text', real)
        return real(d, reference, source, overlay)

    monkeypatch.setattr(rfw, 'english_text', sneak)
    db.execute(sql("insert into scripture_passages (id, category, reference, "
                   "text) values (1, 'Justice', 'Exodus 23:6-7', 'Alie x')"))
    db.commit()
    assert rfw.main(['--approved', m, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert verse(db, 'luke', 18, 14).startswith('Isay')


# --------------------------------------------------------------------------
# Failing closed.
#
# The four ways this migration could have applied the verse repairs while
# knowing less than it should: a cache it could not read, a citation it
# could not resolve, a verse in a state it does not recognise, and a
# manifest entry it quietly stopped proposing.
# --------------------------------------------------------------------------

def test_an_unreadable_daily_content_blocks_the_run(db, tmp_path, capsys):
    """The first version caught the error, rolled back, printed a note and
    applied the verse repairs anyway -- leaving cached readings holding the
    damaged text with nothing to say so."""
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    db.execute(sql('drop table daily_content'))
    db.commit()
    assert rfw.main(['--approved', m, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'daily_content could not be read' in out
    assert verse(db, 'luke', 18, 14).startswith('Isay')


def test_an_unreadable_daily_content_also_blocks_the_dry_run(db, capsys):
    db.execute(sql('drop table daily_content'))
    db.commit()
    assert rfw.main([]) == 1
    assert 'daily_content could not be read' in capsys.readouterr().out


def test_skipping_the_readings_has_to_be_asked_for(db, tmp_path, capsys):
    """A database that genuinely has no daily_content is a deliberate
    statement, not something to infer from an error."""
    db.execute(sql('drop table daily_content'))
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m, '--no-daily-readings']) == 0
    assert 'were NOT inspected' in capsys.readouterr().out
    assert rfw.main(['--approved', m, '--apply', '--no-daily-readings']) == 0
    assert verse(db, 'luke', 18, 14).startswith('I say')


def test_an_unresolvable_reading_blocks_the_run(db, tmp_path, capsys):
    """A citation that will not resolve is the case where this migration
    cannot tell whether the slot reads through a repaired verse."""
    db.execute(sql(
        "insert into daily_content (id, date, gospel_ref, gospel_text) "
        "values (1, '2026-12-08', 'Zorbulon 4:2', 'some cached text')"))
    db.commit()
    assert rfw.main([]) == 1
    out = capsys.readouterr().out
    assert 'could not be resolved' in out


def test_an_unresolvable_seek_row_on_a_repaired_verse_blocks_the_run(
        db, tmp_path, monkeypatch, capsys):
    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text) "
        "values (1, 'Justice', 'Exodus 23:6-7', 'Alie thou shalt avoid.')"))
    db.commit()
    real = rfw.english_text

    def fail_for_exodus(d, reference, source, overlay):
        if 'Exodus' in reference:
            return None, 'pretend the resolver cannot read this'
        return real(d, reference, source, overlay)

    monkeypatch.setattr(rfw, 'english_text', fail_for_exodus)
    assert rfw.main([]) == 1
    out = capsys.readouterr().out
    assert 'could not be resolved' in out
    assert 'Exodus 23:6-7' in out


def test_a_seek_row_that_will_not_resolve_at_all_blocks_the_run(db, capsys):
    """Its addresses are unknown, so whether it reads through a repaired
    verse is unknown too, and not knowing is not the same as knowing it is
    unaffected. All 1,237 production rows resolve today, so this fires only
    if that stops being true."""
    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text) "
        "values (1, 'Hope', 'Zorbulon 4:2', 'some cached text')"))
    db.commit()
    assert rfw.main([]) == 1
    out = capsys.readouterr().out
    assert 'could not be resolved' in out
    assert 'addresses are unknown' in out
    assert verse(db, 'luke', 18, 14).startswith('Isay')


def test_a_verse_in_an_unrecognised_state_blocks_the_run(db, tmp_path, capsys):
    """Not repairable and not already repaired: a state nobody predicted,
    so the run refuses rather than applying the other 22 and reporting
    success."""
    db.execute(sql("update bible_verses set text = 'Isay this and Isay that' "
                   "where book_slug='mark' and chapter_num=2 and verse_num=11"))
    db.commit()
    assert rfw.main([]) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'could neither be repaired' in out
    assert 'mark 2:11' in out
    assert verse(db, 'luke', 18, 14).startswith('Isay'), 'nothing was written'


def test_a_missing_verse_blocks_the_run(db, capsys):
    db.execute(sql("delete from bible_verses where book_slug='amos'"))
    db.commit()
    assert rfw.main([]) == 1
    out = capsys.readouterr().out
    assert 'could neither be repaired' in out
    assert 'amos 4:11' in out


def test_an_approved_key_this_run_stops_proposing_blocks_the_run(
        db, tmp_path, capsys):
    """The manifest is read as a whole, so applying part of it is wrong."""
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    data = json.load(open(m))
    data['entries'].append({'key': 'bible_verses nahum 1:1',
                            'reference': 'nahum 1:1',
                            'expected_current': 'something',
                            'replacement': 'something else'})
    t2 = str(tmp_path / 't.json')
    json.dump(data, open(t2, 'w'), ensure_ascii=False)
    assert rfw.main(['--approved', t2, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'does not propose it' in out
    assert verse(db, 'luke', 18, 14).startswith('Isay')


# --------------------------------------------------------------------------
# Different database states.
# --------------------------------------------------------------------------

def test_a_database_where_most_verses_are_already_repaired(db, tmp_path, capsys):
    """Production's latest export has 20 of the 23 already done. The
    migration has to handle that without complaint and repair only the
    three that remain."""
    for slug, ch, v, fused, split, _w, _i in rfw.REPAIRS:
        if (slug, ch, v) in (('ecclesiasticus', 9, 15), ('exodus', 23, 7),
                             ('proverbs', 22, 14)):
            continue
        cur = verse(db, slug, ch, v)
        db.execute(sql('update bible_verses set text = :t where '
                       'book_slug=:s and chapter_num=:c and verse_num=:v'),
                   {'t': cur.replace(fused, split, 1), 's': slug, 'c': ch,
                    'v': v})
    db.commit()
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    out = capsys.readouterr().out
    assert '3  would repair' in out
    assert '20  already repaired' in out
    entries = json.load(open(m))['entries']
    verses = [e for e in entries if e['key'].startswith('bible_verses')]
    assert sorted(e['key'] for e in verses) == [
        'bible_verses ecclesiasticus 9:15',
        'bible_verses exodus 23:7',
        'bible_verses proverbs 22:14'], 'only the three that remain'
    assert rfw.main(['--approved', m, '--apply']) == 0
    assert verse(db, 'exodus', 23, 7).startswith('A lie')
    assert verse(db, 'ecclesiasticus', 9, 15).startswith('A new')
    assert verse(db, 'proverbs', 22, 14).startswith('A deep')


def test_a_fully_repaired_database_writes_nothing(db, tmp_path, capsys):
    m = str(tmp_path / 'm.json')
    rfw.main(['--write-manifest', m])
    rfw.main(['--approved', m, '--apply'])
    capsys.readouterr()
    m2 = str(tmp_path / 'm2.json')
    assert rfw.main(['--write-manifest', m2]) == 0
    out = capsys.readouterr().out
    assert '0  would repair' in out and '23  already repaired' in out
    assert json.load(open(m2))['entries'] == []


# --------------------------------------------------------------------------
# The spacing-only stale cache rows.
# --------------------------------------------------------------------------

def _stale_rows(db):
    db.execute(sql(
        "insert into scripture_passages (id, category, reference, text) "
        "values (1, 'Wrath', 'Proverbs 29:11', "
        "'Afool uttereth all his spirit: a wiseman deferreth and reserveth "
        "till afterward.')"))
    db.commit()


def test_a_spacing_only_stale_cache_row_is_repaired_by_default(db, tmp_path):
    """Its verse is already clean, so leaving it is leaving Scripture on
    screen that the Bible does not say."""
    _stale_rows(db)
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    keys = {e['key'] for e in json.load(open(m))['entries']}
    assert 'scripture_passages #1' in keys
    assert rfw.main(['--approved', m, '--apply']) == 0
    got = db.execute(sql('select text from scripture_passages where id=1')
                     ).scalar()
    assert got.startswith('A fool uttereth')
    assert 'wiseman' in got, 'genuine 1582 spelling, not touched'


def test_leave_stale_cache_holds_it_back(db, tmp_path):
    _stale_rows(db)
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m, '--leave-stale-cache']) == 0
    keys = {e['key'] for e in json.load(open(m))['entries']}
    assert 'scripture_passages #1' not in keys
    assert rfw.main(['--approved', m, '--apply', '--leave-stale-cache']) == 0
    assert db.execute(sql('select text from scripture_passages where id=1')
                      ).scalar().startswith('Afool')


def test_the_stale_cache_row_is_reported_as_a_lost_space(db, capsys):
    _stale_rows(db)
    assert rfw.main([]) == 0
    out = capsys.readouterr().out
    assert 'kind: a lost space, as the Bible had' in out


# --------------------------------------------------------------------------
# The full-text search vectors.
#
# Production's bible_verses carries tsv (english) and tsv_simple (simple),
# both GENERATED ALWAYS from the text column with GIN indexes. SQLite has
# neither, so the question cannot be settled there: these run against a
# real PostgreSQL when one is reachable, and skip otherwise.
#
#     PGTEST_URL=postgresql+psycopg2://... python3 -m pytest \
#         tests/test_fused_word_repair.py -q -k search_vector
# --------------------------------------------------------------------------

PG = os.environ.get('PGTEST_URL')
needs_pg = pytest.mark.skipif(not PG, reason='set PGTEST_URL to a PostgreSQL '
                                             'database to run this')


@pytest.fixture()
def pg(monkeypatch):
    engine = create_engine(PG)
    s = sessionmaker(bind=engine)()
    s.execute(sql('drop table if exists bible_verses'))
    s.execute(sql('drop table if exists scripture_passages'))
    s.execute(sql('drop table if exists daily_content'))
    # the production DDL for the two generated columns
    s.execute(sql("""
        create table bible_verses (
          book_slug text not null, book_title text, chapter_num int not null,
          verse_num int not null, text text not null,
          tsv tsvector generated always as (to_tsvector('english', text)) stored,
          tsv_simple tsvector generated always as (to_tsvector('simple', text)) stored,
          primary key (book_slug, chapter_num, verse_num))"""))
    s.execute(sql('create index on bible_verses using gin (tsv)'))
    s.execute(sql('create index on bible_verses using gin (tsv_simple)'))
    s.execute(sql('create table scripture_passages (id int primary key, '
                  'category text, reference text, text text, text_es text)'))
    s.execute(sql('create table daily_content (id int primary key, date text, '
                  'first_reading_ref text, first_reading_text text, '
                  'first_reading_text_es text, psalm_ref text, '
                  'psalm_text text, psalm_text_es text, '
                  'second_reading_ref text, second_reading_text text, '
                  'second_reading_text_es text, gospel_ref text, '
                  'gospel_text text, gospel_text_es text)'))
    s.execute(sql('insert into bible_verses (book_slug, chapter_num, '
                  'verse_num, text, book_title) values (:s,:c,:v,:t,:b)'),
              [{'s': a, 'c': b, 'v': c, 't': d, 'b': a.title()}
               for a, b, c, d in VERSES])
    s.commit()
    monkeypatch.setattr(rfw, 'SessionLocal', lambda: s)
    yield s
    s.rollback()
    s.close()


@needs_pg
def test_the_search_vectors_are_generated_columns(pg):
    cols = rfw.search_vectors(pg)
    assert cols == {'tsv': 'ALWAYS', 'tsv_simple': 'ALWAYS'}


@needs_pg
def test_the_vectors_hold_the_fused_word_before_the_repair(pg):
    for col, cfg in (('tsv', 'english'), ('tsv_simple', 'simple')):
        hit = pg.execute(sql(
            f"select {col} @@ plainto_tsquery('{cfg}', 'Alie') from "
            "bible_verses where book_slug='exodus' and chapter_num=23 "
            'and verse_num=7')).scalar()
        assert hit is True, f'{col} should match the damaged word'


@needs_pg
def test_postgres_refreshes_both_vectors_on_the_repair(pg, tmp_path):
    """The question item 2 asked: does a text update refresh them?

    It does. A stored generated column is recomputed on any update that
    touches its base column, so the repair refreshes both and writing them
    would be an error ("column \\"tsv\\" can only be updated to DEFAULT").
    This migration therefore never writes them -- and checks afterwards
    rather than trusting it.
    """
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    assert rfw.main(['--approved', m, '--apply']) == 0

    for slug, ch, v, fused, split, _w, _i in rfw.REPAIRS:
        for col, cfg in (('tsv', 'english'), ('tsv_simple', 'simple')):
            hit = pg.execute(sql(
                f"select {col} @@ plainto_tsquery('{cfg}', :w) from "
                'bible_verses where book_slug=:s and chapter_num=:c and '
                'verse_num=:v'),
                {'w': fused, 's': slug, 'c': ch, 'v': v}).scalar()
            assert hit is False, f'{slug} {ch}:{v} {col} still has {fused!r}'

    # and the repaired words are now searchable the way the app searches
    assert pg.execute(sql(
        "select tsv_simple @@ phraseto_tsquery('simple', 'a lie') from "
        "bible_verses where book_slug='exodus' and chapter_num=23 "
        'and verse_num=7')).scalar() is True
    assert pg.execute(sql(
        "select tsv @@ websearch_to_tsquery('english', 'deep pit') from "
        "bible_verses where book_slug='proverbs' and chapter_num=22 "
        'and verse_num=14')).scalar() is True


@needs_pg
def test_the_migration_never_writes_a_generated_column(pg, tmp_path):
    """Writing one is an error, so an attempt would surface as a failed
    run rather than as silence."""
    log = []
    real = pg.execute

    def spy(stmt, params=None, *a, **k):
        log.append(' '.join(str(stmt).lower().split()))
        return real(stmt, params, *a, **k) if params is not None else real(stmt)

    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    pg.execute = spy
    try:
        assert rfw.main(['--approved', m, '--apply']) == 0
    finally:
        pg.execute = real
    writes = [q for q in log if q.startswith('update ')]
    assert writes
    for q in writes:
        assert 'set tsv' not in q and 'tsv_simple =' not in q


@needs_pg
def test_a_vector_that_did_not_refresh_rolls_the_run_back(pg, tmp_path,
                                                          monkeypatch, capsys):
    """The check is inside the transaction, so a stale vector is a refusal
    and not a committed inconsistency between the text and the search."""
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    monkeypatch.setattr(rfw, 'check_search_vectors',
                        lambda d, r: (False, ['pretend tsv is stale']))
    assert rfw.main(['--approved', m, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'did not refresh' in out
    assert pg.execute(sql("select text from bible_verses where "
                          "book_slug='exodus' and chapter_num=23 and "
                          'verse_num=7')).scalar().startswith('Alie')


@needs_pg
def test_the_whole_repair_works_on_postgres(pg, tmp_path):
    """Everything the SQLite tests cover, once, against the real engine."""
    m = str(tmp_path / 'm.json')
    assert rfw.main(['--write-manifest', m]) == 0
    before = pg.execute(sql('select count(*) from bible_verses')).scalar()
    assert rfw.main(['--approved', m, '--apply']) == 0
    assert pg.execute(sql('select count(*) from bible_verses')).scalar() == before
    assert pg.execute(sql("select text from bible_verses where "
                          "book_slug='luke' and chapter_num=18 and "
                          'verse_num=14')).scalar().startswith('I say to you')
    assert rfw.main([]) == 0            # idempotent
