"""The resolver as the routes actually call it.

These cover the seam rather than the table: the shape handed to the readings
and Seek routes, the fallback when a mapping is not verified, and the two
helpers that turn a citation into somewhere the reader can navigate to.

Run: python -m pytest backend/tests/test_scripture_integration.py -q
"""
import pytest

from services import resolved_segments, reading_segments, _as_ranges


# --------------------------------------------------------------------------
# The adapter.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('verses, expected', [
    ([1, 2, 3], [(1, 3)]),
    ([1, 2, 3, 7, 8], [(1, 3), (7, 8)]),
    ([5], [(5, 5)]),
    ([2, 4, 6], [(2, 2), (4, 4), (6, 6)]),
    # The citation's order is the reading's order. This case used to expect
    # [(1, 3)], on the reasoning that the input order "must not matter" --
    # which is true of a verse list somebody typed carelessly and false of a
    # lectionary citation, where "Psalm 102:16-18, 19-21, 29, 22-23" names
    # verse 29 before 22 because that is the order it is read in.
    ([3, 1, 2], [(3, 3), (1, 2)]),
    ([16, 17, 18, 19, 20, 21, 29, 22, 23], [(16, 21), (29, 29), (22, 23)]),
    # and a verse named twice is served once
    ([2, 3, 3, 4], [(2, 4)]),
    ([5, 9, 5], [(5, 5), (9, 9)]),
])
def test_verse_lists_become_contiguous_ranges(verses, expected):
    assert _as_ranges(verses) == expected


def test_the_shape_is_what_the_routes_already_expect():
    slug, segments = resolved_segments('Matthew 6:24-34', 'daily_readings')
    assert slug == 'matthew'
    assert segments == [(6, [(24, 34)])]
    chapter, ranges = segments[0]
    assert isinstance(chapter, int)
    assert all(isinstance(a, int) and isinstance(b, int) for a, b in ranges)


def test_a_verified_mapping_is_used():
    """Joel 4 is Douay 3, and the resolver is what knows that."""
    slug, segments = resolved_segments('Joel 4:12-13', 'daily_readings')
    assert (slug, segments) == ('joel', [(3, [(12, 13)])])


def test_a_cross_chapter_run_no_longer_overruns():
    slug, segments = resolved_segments('Genesis 1:1—2:2', 'daily_readings')
    assert segments == [(1, [(1, 31)]), (2, [(1, 2)])]
    assert not any(b > 900 for _, ranges in segments for _, b in ranges)


def test_an_unverified_mapping_falls_back_to_the_previous_parser():
    """The resolver must be able to correct a citation but never break one.

    2 Corinthians 13 is a chapter whose verse division our map took from the
    King James, so the resolver will not confirm it. The reader should still
    get the passage it got before.
    """
    new = resolved_segments('2 Corinthians 13:11-13', 'daily_readings')
    old = reading_segments('2 Corinthians 13:11-13')
    assert new == old


def test_a_citation_the_resolver_cannot_parse_falls_back():
    slug, segments = resolved_segments('Tobit 2:9-14', 'daily_readings')
    assert segments, 'an unverified chapter should still reach the old parser'


def test_seek_is_resolved_in_its_own_numbering():
    """Isaiah 9:6 is the child who is born in ordinary English numbering."""
    assert resolved_segments('Isaiah 9:6', 'seek_curated') == ('isaie', [(9, [(6, 6)])])
    assert resolved_segments('Isaiah 9:6', 'daily_readings') == ('isaie', [(9, [(7, 7)])])


def test_the_two_sources_are_numbered_differently_and_both_are_served():
    """The lectionary converts, Seek does not. Both reach the right verse."""
    assert resolved_segments('Psalm 51:3', 'daily_readings') == ('psalms', [(50, [(3, 3)])])
    assert resolved_segments('Psalm 51:1', 'seek_curated') == ('psalms', [(50, [(1, 1)])])


# --------------------------------------------------------------------------
# What the client is told to navigate to.
# --------------------------------------------------------------------------

def test_passage_location_for_a_curated_passage():
    from routers.struggle_routes import passage_location
    assert passage_location('Psalm 23:1-3') == {
        'book_slug': 'psalms', 'chapter': 22,
        'verse_start': 1, 'verse_end': 3,
    }


def test_passage_location_for_a_book_our_edition_names_differently():
    """1 Kings is 3 Kings here, which is why the stored column is no use."""
    loc = passage_location_of('1 Kings 19:11-12')
    assert loc['book_slug'] == '3-kings' and loc['chapter'] == 19


def test_passage_location_never_returns_the_end_of_chapter_sentinel():
    loc = passage_location_of('Galatians 4:22-24, 26-27, 31—5:1')
    assert loc['verse_end'] is None or loc['verse_end'] < 900


def test_passage_location_returns_nulls_rather_than_raising():
    loc = passage_location_of('not a citation at all')
    assert loc['book_slug'] is None


def passage_location_of(ref):
    from routers.struggle_routes import passage_location
    return passage_location(ref)


def test_reading_locations_opens_the_reader_at_the_right_psalm(scripture_db):
    """A psalm citation arrives in modern numbering and the text is Vulgate."""
    from routers.readings_routes import reading_locations

    class Row:
        first_reading_ref = 'Isaiah 55:1-3'
        first_reading_text = ''
        psalm_ref = 'Psalm 51:3-4'
        psalm_text = ''
        second_reading_ref = None
        second_reading_text = None
        gospel_ref = 'Matthew 5:1-12'
        gospel_text = ''

    out = {r['slot']: r for r in reading_locations(scripture_db, Row())}
    assert out['psalm']['book_slug'] == 'psalms'
    assert out['psalm']['chapter'] == 50
    assert out['psalm']['verse'] == 3
    assert out['gospel']['chapter'] == 5
    assert 'second' not in out, 'a missing citation should be left out'


def test_reading_locations_drops_a_citation_it_cannot_resolve(scripture_db):
    from routers.readings_routes import reading_locations

    class Row:
        first_reading_ref = 'Matthew 5:1-12'
        first_reading_text = ''
        psalm_ref = '???'
        psalm_text = ''
        second_reading_ref = None
        second_reading_text = None
        gospel_ref = None
        gospel_text = None

    slots = {r['slot'] for r in reading_locations(scripture_db, Row())}
    assert slots == {'first'}


# --------------------------------------------------------------------------
# Verified and fallback must be tellable apart by the caller.
# --------------------------------------------------------------------------

def test_the_verified_flag_tracks_the_resolver():
    from services import scripture_is_verified
    assert scripture_is_verified('Matthew 5:4', 'daily_readings')
    assert not scripture_is_verified('2 Corinthians 13:11-13', 'daily_readings')
    assert not scripture_is_verified('Psalm 52:14', 'daily_readings')


def test_the_flag_answers_for_the_words_not_just_the_numbers(scripture_db):
    """Stored text that predates the corrected mapping is not verified.

    Both rows below cite Matthew 5:4, whose mapping is confirmed. The first
    carries the verse that mapping points at; the second carries the verse
    the old parser produced. Only the first is verified, because the flag
    is a claim about what the reader is shown.
    """
    from routers.readings_routes import reading_locations

    class Fresh:
        first_reading_ref = 'Matthew 5:4'
        first_reading_text = 'Blessed are they that mourn: for they shall be comforted.'
        psalm_ref = None
        psalm_text = None
        second_reading_ref = None
        second_reading_text = None
        gospel_ref = None
        gospel_text = None

    class Stale(Fresh):
        first_reading_text = 'Blessed are the meek: for they shall possess the land.'

    fresh = {r['slot']: r for r in reading_locations(scripture_db, Fresh())}
    stale = {r['slot']: r for r in reading_locations(scripture_db, Stale())}
    assert fresh['first']['scripture_verified'] is True
    assert stale['first']['scripture_verified'] is False


def test_an_unconfirmed_mapping_is_never_flagged_verified(scripture_db):
    from routers.readings_routes import reading_locations

    class Row:
        first_reading_ref = '2 Corinthians 13:11-13'
        first_reading_text = 'anything at all'
        psalm_ref = None
        psalm_text = None
        second_reading_ref = None
        second_reading_text = None
        gospel_ref = None
        gospel_text = None

    out = {r['slot']: r for r in reading_locations(scripture_db, Row())}
    assert out['first']['scripture_verified'] is False


def test_a_verse_missing_from_our_text_is_not_verified(scripture_db):
    """Our fixture stops at verse 14, so a citation past it cannot be whole."""
    from services import verified_scripture_flags
    flags = verified_scripture_flags(scripture_db, [
        ('short', 'Matthew 5:1-3', 'daily_readings', 'whatever'),
        ('past-the-end', 'Matthew 5:20-30', 'daily_readings', 'whatever'),
    ])
    assert flags['past-the-end'] is False


@pytest.mark.parametrize('ref, expected', [
    # The lectionary cites Mark 9:50 and our chapter ends at 49, which
    # settles that NABRE numbers this chapter the way the Greek does: our
    # 9:1 is the Transfiguration, which the lectionary calls 9:2.
    ('Mark 9:2-10', [(9, list(range(1, 10)))]),
    ('Mark 9:30-37', [(9, list(range(29, 37)))]),
    # Matthew 17 shifts only after verse 14, so the Transfiguration reading
    # is unchanged and the possessed boy is not.
    ('Matthew 17:1-9', [(17, list(range(1, 10)))]),
    ('Matthew 17:14-20', [(17, list(range(14, 20)))]),
    ('Acts 14:5-18', [(14, list(range(5, 18)))]),
])
def test_chapters_the_citations_prove_follow_the_greek(ref, expected):
    from scripture.resolver import resolve
    r = resolve(ref, 'daily_readings')
    assert r.verified, r.notes
    assert [(c, list(v)) for c, v in r.segments] == expected


# --------------------------------------------------------------------------
# A stored passage whose citation points elsewhere. The curated rows were
# seeded over a long period and not all in the same numbering, so this is
# the difference between correcting a reference and discarding scripture.
# --------------------------------------------------------------------------

def test_a_passage_is_located_by_its_words(scripture_db):
    from scripture.locate import locate
    # Matthew 5:5 in our edition, cited by a row that says 5:4
    text = scripture_db.execute(
        __import__('sqlalchemy').text(
            'select text from bible_verses where book_slug="matthew" '
            'and chapter_num=5 and verse_num=5')).scalar()
    assert locate(scripture_db, 'matthew', text) == (5, [5])


def test_a_passage_spanning_several_verses_is_located(scripture_db):
    from sqlalchemy import text as sql
    from scripture.locate import locate
    rows = scripture_db.execute(sql(
        'select text from bible_verses where book_slug="psalms" '
        'and chapter_num=22 and verse_num between 1 and 3 '
        'order by verse_num')).all()
    joined = ' '.join(r[0].strip() for r in rows)
    assert locate(scripture_db, 'psalms', joined) == (22, [1, 2, 3])


def test_text_that_is_not_ours_is_not_located(scripture_db):
    from scripture.locate import locate
    assert locate(scripture_db, 'matthew',
                  'This sentence appears in no edition of the Bible at all.') is None


def test_a_corrected_citation_is_checked_by_resolving_it(scripture_db):
    """citation_for returns only a reference it has resolved back itself.

    Our Matthew 5:5 is "Blessed are they that mourn", which ordinary modern
    numbering calls 5:4, so a row holding that verse under a citation of
    5:5 gets 5:4 proposed. The proposal is confirmed by resolving it, not
    worked out by arithmetic.
    """
    from scripture.locate import citation_for
    from scripture.resolver import resolve
    assert citation_for(resolve, 'Matthew', 'seek_curated', 5, [5]) == 'Matthew 5:5'
    assert resolve('Matthew 5:5', 'seek_curated').segments == [(5, [5])]
    # It answers for the numbering only. Whether we hold the verse is
    # settled before this is called, by locate() finding the text.
    assert citation_for(resolve, 'Matthew', 'seek_curated', 5, [3]) == 'Matthew 5:3'
    # And it crosses the psalm renumbering without being told to: our 22:1
    # is the shepherd psalm, which this numbering calls 23:1.
    assert citation_for(resolve, 'Psalm', 'seek_curated', 22, [1]) == 'Psalm 23:1'
    # Seek citations carry our verse numbers, so outside the Psalter a
    # corrected citation is the location itself.
    assert citation_for(resolve, 'Mark', 'seek_curated', 9, [24]) == 'Mark 9:24'


def test_locate_ignores_punctuation_and_case(scripture_db):
    from sqlalchemy import text as sql
    from scripture.locate import locate
    body = scripture_db.execute(sql(
        'select text from bible_verses where book_slug="matthew" '
        'and chapter_num=5 and verse_num=5')).scalar()
    mangled = body.upper().replace(',', '').replace(':', ' ')
    assert locate(scripture_db, 'matthew', mangled) == (5, [5])


# --------------------------------------------------------------------------
# The markup repair script. A fetch that did not happen must not read as a
# verse that is sound, and must never reach a write.
# --------------------------------------------------------------------------

def test_the_upstream_host_is_the_one_that_answers():
    """No "www.": that host answers 301, and a 301 was read as a failure."""
    import migrations.audit_upstream_text as m
    assert m.API == 'https://thedouayrheims.com/api/chapter'
    assert '//www.' not in m.API


def test_the_upstream_fetch_follows_redirects():
    import inspect
    import migrations.audit_upstream_text as m
    assert 'follow_redirects=True' in inspect.getsource(m.fetch)


def test_a_failed_fetch_is_reported_and_coverage_called_incomplete(
        monkeypatch, capsys):
    """Silence about a chapter it could not read would read as agreement."""
    import migrations.audit_upstream_text as m

    class Session:
        def execute(self, *a, **k):
            rows = [{'book_slug': 'isaie', 'chapter_num': 9, 'verse_num': 6,
                     'text': 'For TO US, and a son is given to us,'}]
            class R:
                def mappings(self_inner):
                    return self_inner
                def all(self_inner):
                    return rows
            return R()

        def close(self):
            pass

    monkeypatch.setattr(m, 'SessionLocal', lambda: Session())
    monkeypatch.setattr(m, 'fetch', lambda *a, **k: (_ for _ in ()).throw(
        RuntimeError("Redirect response '301 Moved Permanently'")))

    assert m.main([]) == 1
    out = capsys.readouterr().out
    assert 'could not be read' in out
    assert '301' in out
    assert 'Coverage is incomplete' in out
    assert 'Coverage complete' not in out


# Verbatim upstream responses for the two verses that were found damaged.
# Every tag the upstream is known to use appears here, which is the point:
# this file has been wrong twice, first dropping the scripture inside <sc>
# and then keeping the annotation marker inside <na>.
ISAIAH_9_6 = (
    'For <na>(c)</na> <sc>A little Child is Born</sc> TO US, <cr>[1]</cr> and a '
    'son is given to us, and his principality is made upon his shoulder: and his '
    'name shall be called, Marvelous, Counseller, God, Strong, Father of the '
    'world to come, the Prince of peace:'
)
MACCABEES_8_23 = (
    'BE IT <sc>Well to The Romans</sc>, and to the nation of the Jews by sea, and '
    'by land for ever: and sword and enemy be far from them.'
)


def test_sc_holds_scripture_and_is_kept():
    from reference_parser import strip_markup
    out = strip_markup(ISAIAH_9_6)
    assert out.startswith('For A little Child is Born TO US, and a son is given to us,')
    assert strip_markup(MACCABEES_8_23) == (
        'BE IT Well to The Romans, and to the nation of the Jews by sea, and by '
        'land for ever: and sword and enemy be far from them.')


def test_na_and_cr_hold_markers_and_are_dropped():
    """The annotation marker and the cross-reference are not scripture."""
    from reference_parser import strip_markup
    out = strip_markup(ISAIAH_9_6)
    assert '(c)' not in out, 'the annotation marker must not stay in the verse'
    assert '[1]' not in out, 'the cross-reference marker must not stay either'
    assert '<' not in out and '>' not in out


def test_no_stray_space_before_punctuation():
    """Dropping a marker must not leave the gap it sat in.

    1 Maccabees 8:23 was stored as "BE IT , and to the nation", which is how
    the damage announced itself in the first place.
    """
    from reference_parser import strip_markup
    assert ' ,' not in strip_markup(MACCABEES_8_23)
    assert ' ,' not in strip_markup('BE IT <na>(a)</na>, and to the nation')
    assert strip_markup('a word <cr>[2]</cr>.') == 'a word.'


def test_neither_mistake_this_file_has_made_can_return():
    from reference_parser import strip_markup
    out = strip_markup(ISAIAH_9_6)
    # the first: every tagged span removed alike, losing the scripture
    assert 'A little Child is Born' in out
    # the second: every tag unwrapped alike, keeping the marker
    assert '(c)' not in out


def test_the_hand_kept_damaged_list_is_retired(capsys):
    """A list of the verses somebody noticed is not the answer.

    It was right while it held two verses that had been read by eye. The
    full audit found 111 candidates, and which of those lost words to
    markup is settled from the cached raw responses, not from a constant.
    """
    import migrations.inspect_markup_damage as m
    assert m.main([]) == 2
    out = capsys.readouterr().out
    assert 'classify_markup_damage.py' in out
    assert 'repair_markup_damage.py' in out


def test_a_seek_passage_disagreeing_with_the_map_is_about_the_map(scripture_db):
    """The lesson from Psalm 72:24, kept as a test.

    Our Matthew 5:4 is "Blessed are the meek". A Seek row citing Matthew 5:4
    and holding those words agrees with our text exactly, and any reading
    that makes it look like a gap in our Bible is wrong about the mapping,
    not about the Bible.
    """
    from sqlalchemy import text as sql
    from scripture.locate import locate
    body = scripture_db.execute(sql(
        'select text from bible_verses where book_slug="matthew" '
        'and chapter_num=5 and verse_num=4')).scalar()
    assert locate(scripture_db, 'matthew', body) == (5, [4])
    assert resolved_segments('Matthew 5:4', 'seek_curated') == ('matthew', [(5, [(4, 4)])])


def test_the_full_audit_reads_the_host_that_answers():
    import inspect
    import migrations.audit_upstream_text as a
    assert a.API == 'https://thedouayrheims.com/api/chapter'
    assert 'follow_redirects=True' in inspect.getsource(a.fetch)


def test_the_full_audit_cannot_write_at_all(capsys):
    """It offered --apply once, and over two books alone that would have
    rewritten 778 verses, 436 of which differ only in spelling."""
    import inspect
    import migrations.audit_upstream_text as a
    assert a.main(['--apply']) == 2
    assert 'does not write' in capsys.readouterr().out
    src = inspect.getsource(a)
    assert 'update bible_verses' not in src
    assert '.commit()' not in src


@pytest.mark.parametrize('ours, theirs, kind', [
    # The same words, differently cased or punctuated. Archaic spelling
    # ("sayd" for "said") is deliberately NOT folded here: it is a real
    # difference between two transcriptions, and folding it would hide the
    # word differences that need the printed edition to settle.
    ('And the Lord said: Go.', 'and the lord said, go', 'normalisation'),
    ('a man & his wife', 'a man and his wife', 'normalisation'),
    ('out of \u00c6gypt', 'out of Aegypt', 'normalisation'),
    # A run of words taken out: the markup casualty.
    ('For TO US, and a son is given',
     'For A little Child is Born TO US, and a son is given', 'missing'),
    ('BE IT, and to the nation',
     'BE IT Well to The Romans, and to the nation', 'missing'),
    # One word against another. Neither side is authoritative.
    ('the ashes of the earth', 'the isles of the earth', 'one word'),
    ('he shall render to me', 'he shall tender to me', 'one word'),
])
def test_the_audit_sorts_differences_by_kind(ours, theirs, kind):
    import migrations.audit_upstream_text as a
    span = a.one_span_missing(ours, theirs)
    pair = a.single_word(ours, theirs)
    if kind == 'normalisation':
        assert a.loose(ours) == a.loose(theirs)
        return
    assert a.loose(ours) != a.loose(theirs)
    if kind == 'missing':
        assert span and not pair
    else:
        assert pair and not span


def test_the_audit_knows_which_tags_have_been_established():
    import migrations.audit_upstream_text as a
    assert a.KNOWN_TAGS == {'sc', 'na', 'cr', 'i', 'alt'}


def test_the_audit_caches_what_it_fetches():
    import inspect
    import migrations.audit_upstream_text as a
    src = inspect.getsource(a.fetch)
    assert 'os.path.exists(path)' in src, 'a second run should cost nothing'
    assert 'cache_only' in src


# --------------------------------------------------------------------------
# Settling the 111 candidates from the raw responses. These are the real
# upstream lines; the point of each case is that the shape of a missing span
# says nothing about whether it is scripture.
# --------------------------------------------------------------------------

RAW = {
    # scripture inside <sc>: the repair
    'isaie-9': {'6': (
        'For <na>(c)</na> <sc>A little Child is Born</sc> TO US, <cr>[1]</cr> '
        'and a son is given to us,')},
    # an annotation letter printed bare, outside any tag: our text is right
    # to lack it. This is the shape the seven real ones have -- a letter
    # inside <na> never reaches the comparison at all, because strip_markup
    # drops it, so a letter that does reach it is one the upstream printed
    # loose in the line.
    'galatians-5': {'25': 'If we live by the Spirit, b by the Spirit let us walk.'},
    # a word in no tag at all: two transcriptions disagree
    'genesis-1': {'9': 'And God said: Let the waters be gathered together into one place'},
}

STORED = {
    ('isaie', 9, 6): 'For TO US, and a son is given to us,',
    ('galatians', 5, 25): 'If we live by the Spirit, by the Spirit let us walk.',
    ('genesis', 1, 9): 'And God said: Let the waters be gathered into one place',
}


@pytest.fixture()
def cached(tmp_path, monkeypatch):
    import json
    import migrations.classify_markup_damage as c
    cache = tmp_path / 'cache'
    cache.mkdir()
    for name, verses in RAW.items():
        (cache / f'{name}.json').write_text(json.dumps(verses))
    monkeypatch.setattr(c, 'CACHE', str(cache))

    class Session:
        def execute(self, *a, **k):
            rows = [{'book_slug': b, 'chapter_num': ch, 'verse_num': v, 'text': txt}
                    for (b, ch, v), txt in STORED.items()]
            class R:
                def mappings(self_inner):
                    return rows
            return R()

        def close(self):
            pass

    monkeypatch.setattr(c, 'SessionLocal', lambda: Session())
    return c, cache


def test_only_the_span_inside_a_scripture_tag_is_repaired(cached, capsys):
    import json
    c, cache = cached
    assert c.main([]) == 0
    out = capsys.readouterr().out
    assert 'markup loss' in out

    repairs = json.loads((cache / 'reviewed-repairs.json').read_text())['repairs']
    assert len(repairs) == 1, 'only the <sc> span is a repair'
    r = repairs[0]
    assert (r['book'], r['chapter'], r['verse']) == ('isaie', 9, 6)
    assert r['missing'] == 'a little child is born'
    assert 'A little Child is Born' in r['replacement']
    assert '(c)' not in r['replacement']
    assert r['expected_current'] == STORED[('isaie', 9, 6)]
    assert '<sc>' in r['evidence'], 'the raw line is the evidence'


def test_an_annotation_letter_is_excluded(cached, capsys):
    c, _ = cached
    c.main([])
    out = capsys.readouterr().out
    assert 'galatians 5:25' in out
    i = out.index('EXCLUDED: ANNOTATION MARKERS')
    j = out.index('EXCLUDED: VERSE DIVISION')
    assert 'galatians 5:25' in out[i:j]


def test_a_word_in_no_tag_is_deferred_not_repaired(cached, capsys):
    c, cache = cached
    c.main([])
    out = capsys.readouterr().out
    i = out.index('DEFERRED TO THE PRINTED EDITION')
    assert 'genesis 1:9' in out[i:]
    unresolved = (cache / 'unresolved-differences.txt').read_text()
    assert 'genesis 1:9' in unresolved
    assert 'gathered into one place' in unresolved, 'exported in full'


def test_exact_and_normalised_matches_are_counted_apart(cached, capsys):
    c, cache = cached
    c.main([])
    report = (cache / 'match-report.txt').read_text()
    assert 'matching exactly' in report
    assert 'matching after normalising' in report


def test_a_neighbouring_verse_is_division_not_missing_text(tmp_path, monkeypatch, capsys):
    """Before calling a long span missing, look at the verse next door."""
    import json
    import migrations.classify_markup_damage as c
    cache = tmp_path / 'cache'
    cache.mkdir()
    (cache / 'psalms-5.json').write_text(json.dumps({
        '13': 'For thou wilt bless the just. But I in the multitude of thy mercy',
    }))
    stored = {('psalms', 5, 13): 'For thou wilt bless the just.',
              ('psalms', 5, 14): 'But I in the multitude of thy mercy'}
    monkeypatch.setattr(c, 'CACHE', str(cache))

    class Session:
        def execute(self, *a, **k):
            rows = [{'book_slug': b, 'chapter_num': ch, 'verse_num': v, 'text': x}
                    for (b, ch, v), x in stored.items()]
            class R:
                def mappings(self_inner):
                    return rows
            return R()

        def close(self):
            pass

    monkeypatch.setattr(c, 'SessionLocal', lambda: Session())
    c.main([])
    out = capsys.readouterr().out
    i = out.index('EXCLUDED: VERSE DIVISION')
    j = out.index('DEFERRED TO THE PRINTED EDITION')
    assert 'psalms 5:13' in out[i:j]
    assert json.loads((cache / 'reviewed-repairs.json').read_text())['repairs'] == []


def _classifier(tmp_path, monkeypatch, raw, stored):
    """The classifier pointed at a cache and a table of exactly these verses."""
    import json
    import migrations.classify_markup_damage as c
    cache = tmp_path / 'cache'
    cache.mkdir(exist_ok=True)
    for name, verses in raw.items():
        (cache / f'{name}.json').write_text(json.dumps(verses))
    monkeypatch.setattr(c, 'CACHE', str(cache))

    class Session:
        def execute(self, *a, **k):
            rows = [{'book_slug': b, 'chapter_num': ch, 'verse_num': v, 'text': x}
                    for (b, ch, v), x in stored.items()]
            class R:
                def mappings(self_inner):
                    return rows
            return R()

        def close(self):
            pass

    monkeypatch.setattr(c, 'SessionLocal', lambda: Session())
    return c, cache


def test_alt_contents_are_never_folded_into_scripture(tmp_path, monkeypatch, capsys):
    import json
    c, cache = _classifier(
        tmp_path, monkeypatch,
        {'job-1': {'1': 'There was a man <alt>or perhaps a prince</alt> '
                        'in the land of Hus'}},
        {('job', 1, 1): 'There was a man in the land of Hus'})
    c.main([])
    out = capsys.readouterr().out
    assert '<alt> USAGE' in out
    assert json.loads((cache / 'reviewed-repairs.json').read_text())['repairs'] == [], \
        'an alternate reading must not be concatenated into the verse'


def test_a_verse_carrying_alt_is_excluded_even_when_sc_lost_words(
        tmp_path, monkeypatch, capsys):
    """The exclusion is the verse, not the span.

    The span-level test was not enough. The replacement is whatever
    strip_markup returns for the whole verse, and strip_markup unwraps
    <alt>, so a verse with an <sc> loss in one place and an <alt> in
    another would have been repaired with the alternate reading folded in
    alongside the recovered scripture.
    """
    import json
    c, cache = _classifier(
        tmp_path, monkeypatch,
        {'1-machabees-8': {'23': 'BE IT <sc>Well to The Romans</sc>, and to the '
                                 'nation <alt>or people</alt> of the Jews'}},
        {('1-machabees', 8, 23): 'BE IT , and to the nation of the Jews'})
    assert c.main([]) == 0
    out = capsys.readouterr().out
    assert 'EXCLUDED: VERSES CARRYING AN ALTERNATE READING' in out
    i = out.index('EXCLUDED: VERSES CARRYING AN ALTERNATE READING')
    assert '1-machabees 8:23' in out[i:]
    repairs = json.loads((cache / 'reviewed-repairs.json').read_text())['repairs']
    assert repairs == [], 'the <sc> loss is real, but the replacement is not safe'
    unresolved = (cache / 'unresolved-differences.txt').read_text()
    assert '1-machabees 8:23' in unresolved, 'kept for the deferred task'


def test_the_classifier_does_not_read_its_own_output(tmp_path, monkeypatch, capsys):
    """Running it twice must be the same as running it once.

    It writes reviewed-repairs.json into the cache directory it reads, and
    it used to take every .json file there for a cached chapter.
    """
    import json
    c, cache = _classifier(tmp_path, monkeypatch, RAW, STORED)
    assert c.main([]) == 0
    first = (cache / 'reviewed-repairs.json').read_text()
    out1 = capsys.readouterr().out

    assert c.main([]) == 0, 'the second run must not trip over its own output'
    second = (cache / 'reviewed-repairs.json').read_text()
    out2 = capsys.readouterr().out
    assert json.loads(first) == json.loads(second)
    assert 'reviewed-repairs.json' in out2
    i = out2.index('COVERAGE')
    j = out2.index('MARKUP LOSS')
    assert 'not cached chapters' in out2[i:j], \
        'and it should say which files it passed over'
    for line in ('markup loss', 'annotation marker'):
        assert line in out1 and line in out2


def test_a_file_that_is_not_a_chapter_is_passed_over(tmp_path, monkeypatch, capsys):
    """A .json in the cache is not automatically a chapter of the Bible."""
    import json
    c, cache = _classifier(tmp_path, monkeypatch, RAW, STORED)
    (cache / 'notes.json').write_text(json.dumps({'anything': 'at all'}))
    (cache / 'isaie-9.json.bak').write_text('{}')
    # right shape of name, wrong shape of contents
    (cache / 'isaie-99.json').write_text(json.dumps({'a': ['not', 'a', 'verse']}))
    assert c.main([]) == 0
    out = capsys.readouterr().out
    for name in ('notes.json', 'isaie-99.json'):
        assert name in out
    repairs = json.loads((cache / 'reviewed-repairs.json').read_text())['repairs']
    assert len(repairs) == 1, 'still only the one real repair'


def test_incomplete_coverage_marks_the_list_and_blocks_the_repair(
        tmp_path, monkeypatch, capsys):
    """A list drawn from part of the Bible is not the list."""
    import json
    import pytest as _pytest
    stored = dict(STORED)
    stored[('tobias', 4, 1)] = 'Therefore when Tobias heard'   # no cache file
    c, cache = _classifier(tmp_path, monkeypatch, RAW, stored)

    assert c.main([]) == 1, 'incomplete coverage is not a success'
    out = capsys.readouterr().out
    assert 'INCOMPLETE' in out
    assert 'tobias 4' in out

    data = json.loads((cache / 'reviewed-repairs.json').read_text())
    assert data['coverage'] == 'incomplete'
    assert data['chapters_missing'] == ['tobias 4']
    assert data['repairs'], 'the findings are still written, just not actionable'

    import migrations.repair_markup_damage as rp
    with _pytest.raises(SystemExit) as e:
        rp.main(['--list', str(cache / 'reviewed-repairs.json'), '--apply'])
    assert 'not the whole list' in str(e.value)


# --------------------------------------------------------------------------
# The repair migration does what the list says and works nothing out.
# --------------------------------------------------------------------------

ENTRY = {
    'book': 'isaie', 'chapter': 9, 'verse': 6, 'missing': 'a little child is born',
    'expected_current': 'For TO US, and a son is given to us,',
    'replacement': 'For A little Child is Born TO US, and a son is given to us,',
    'evidence': 'For <na>(c)</na> <sc>A little Child is Born</sc> TO US,',
}


def _repair_session(monkeypatch, texts):
    """The repair pointed at a table holding exactly these verses.

    The update is the real shape: it carries the expected text in its WHERE
    clause, so the fake matches on it and reports a rowcount the same way
    the database would.
    """
    import migrations.repair_markup_damage as rp
    state = {'texts': dict(texts), 'writes': 0, 'commits': 0, 'rollbacks': 0}

    class Session:
        def execute(self, *a, **k):
            p = a[1]
            key = (p['s'], p['c'], p['v'])
            if 'update' in str(a[0]):
                hit = state['texts'].get(key) == p['old']
                if hit:
                    state['texts'][key] = p['new']
                    state['writes'] += 1
                class U:
                    rowcount = 1 if hit else 0
                return U()
            holder = state
            class R:
                def scalar(self_inner):
                    return holder['texts'].get(key)
            return R()

        def commit(self):
            state['commits'] += 1

        def rollback(self):
            state['rollbacks'] += 1
            state['texts'] = dict(texts)
            state['writes'] = 0

        def close(self):
            pass

    monkeypatch.setattr(rp, 'SessionLocal', lambda: Session())
    return rp, state


def _list_file(tmp_path, *entries, coverage='complete'):
    import json
    p = tmp_path / 'reviewed-repairs.json'
    p.write_text(json.dumps({'coverage': coverage, 'repairs': list(entries)}))
    return str(p)


SECOND = {
    'book': '1-machabees', 'chapter': 8, 'verse': 23, 'missing': 'well to the romans',
    'expected_current': 'BE IT , and to the nation of the Jews',
    'replacement': 'BE IT Well to The Romans, and to the nation of the Jews',
    'evidence': 'BE IT <sc>Well to The Romans</sc>, and to the nation of the Jews',
}


def _at(entry):
    return {(entry['book'], entry['chapter'], entry['verse']):
            entry['expected_current']}


def test_the_repair_applies_only_what_the_list_names(tmp_path, monkeypatch, capsys):
    rp, state = _repair_session(monkeypatch, _at(ENTRY))
    assert rp.main(['--list', _list_file(tmp_path, ENTRY), '--apply']) == 0
    assert state['writes'] == 1 and state['commits'] == 1
    assert state['texts'][('isaie', 9, 6)] == ENTRY['replacement']


def test_the_repair_is_idempotent(tmp_path, monkeypatch, capsys):
    """Once repaired the verse holds the replacement, which is recognised."""
    rp, state = _repair_session(
        monkeypatch, {('isaie', 9, 6): ENTRY['replacement']})
    assert rp.main(['--list', _list_file(tmp_path, ENTRY), '--apply']) == 0
    assert state['writes'] == 0 and state['commits'] == 0
    assert 'already repaired' in capsys.readouterr().out


def test_the_repair_refuses_text_it_was_not_written_against(tmp_path, monkeypatch, capsys):
    rp, state = _repair_session(
        monkeypatch, {('isaie', 9, 6): 'Something else entirely.'})
    assert rp.main(['--list', _list_file(tmp_path, ENTRY), '--apply']) == 1
    assert state['writes'] == 0 and state['commits'] == 0
    out = capsys.readouterr().out
    assert 'OUR TEXT IS NOT WHAT THE LIST EXPECTS' in out
    assert 'NOTHING WAS WRITTEN' in out


def test_one_stale_entry_stops_every_repair_in_the_run(tmp_path, monkeypatch, capsys):
    """Whole or not at all.

    It used to write the entries that still fitted and report the rest,
    which left the Bible in a state nobody had reviewed: half a list, with
    no record of which half.
    """
    rp, state = _repair_session(monkeypatch, {
        ('isaie', 9, 6): ENTRY['expected_current'],        # fits
        ('1-machabees', 8, 23): 'drifted since the list was made',
    })
    assert rp.main(['--list', _list_file(tmp_path, ENTRY, SECOND), '--apply']) == 1
    assert state['writes'] == 0, 'the entry that fitted must not be written either'
    assert state['commits'] == 0
    assert state['texts'][('isaie', 9, 6)] == ENTRY['expected_current']
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'whole or not at all' in out


def test_a_verse_missing_from_our_text_stops_the_run_too(tmp_path, monkeypatch, capsys):
    rp, state = _repair_session(monkeypatch, _at(ENTRY))
    assert rp.main(['--list', _list_file(tmp_path, ENTRY, SECOND), '--apply']) == 1
    assert state['writes'] == 0 and state['commits'] == 0
    out = capsys.readouterr().out
    assert 'NOT IN OUR TEXT' in out
    assert 'NOTHING WAS WRITTEN' in out


def test_the_update_carries_the_expected_text_in_its_where_clause():
    """The row can change between the check and the write."""
    import inspect
    import migrations.repair_markup_damage as rp
    src = inspect.getsource(rp.main)
    i = src.index('update bible_verses')
    stmt = src[i:src.index(')', i)]
    assert 'and text = :old' in stmt, \
        'the check has to be part of the write, not only before it'
    assert 'rowcount != 1' in src
    assert 'rollback' in src


def test_a_row_that_changes_under_the_run_rolls_the_whole_run_back(
        tmp_path, monkeypatch, capsys):
    """The rowcount guard, with something else writing in between."""
    import migrations.repair_markup_damage as rp
    start = {('isaie', 9, 6): ENTRY['expected_current'],
             ('1-machabees', 8, 23): SECOND['expected_current']}
    state = {'texts': dict(start), 'writes': 0, 'commits': 0, 'rollbacks': 0}

    class Session:
        def execute(self, *a, **k):
            p = a[1]
            key = (p['s'], p['c'], p['v'])
            if 'update' not in str(a[0]):
                class R:
                    def scalar(self_inner):
                        return state['texts'].get(key)
                return R()
            # Both verses passed the check. Something else edits the second
            # one while the first is being written.
            if key == ('isaie', 9, 6):
                state['texts'][('1-machabees', 8, 23)] = 'edited elsewhere'
            hit = state['texts'].get(key) == p['old']
            if hit:
                state['texts'][key] = p['new']
                state['writes'] += 1
            class U:
                rowcount = 1 if hit else 0
            return U()

        def commit(self):
            state['commits'] += 1

        def rollback(self):
            state['rollbacks'] += 1
            state['texts'] = dict(start)

        def close(self):
            pass

    monkeypatch.setattr(rp, 'SessionLocal', lambda: Session())
    assert rp.main(['--list', _list_file(tmp_path, ENTRY, SECOND), '--apply']) == 1
    assert state['commits'] == 0 and state['rollbacks'] == 1
    assert state['texts'] == start
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'matched 0 row(s)' in out


def test_the_repair_rejects_an_entry_without_evidence(tmp_path, monkeypatch):
    import pytest as _pytest
    rp, _ = _repair_session(monkeypatch, _at(ENTRY))
    bad = dict(ENTRY)
    bad['evidence'] = ''
    with _pytest.raises(SystemExit):
        rp.main(['--list', _list_file(tmp_path, bad)])


def test_the_repair_rejects_a_list_with_no_coverage_marking(tmp_path, monkeypatch):
    """An older list, or a hand-written one, says nothing about coverage."""
    import json
    import pytest as _pytest
    rp, _ = _repair_session(monkeypatch, _at(ENTRY))
    p = tmp_path / 'reviewed-repairs.json'
    p.write_text(json.dumps({'repairs': [ENTRY]}))
    with _pytest.raises(SystemExit) as e:
        rp.main(['--list', str(p), '--apply'])
    assert 'coverage' in str(e.value)


def test_the_repair_uses_no_similarity_score():
    """It applies a reviewed list. It does not work out what to overwrite."""
    import ast
    import inspect
    import migrations.repair_markup_damage as rp
    tree = ast.parse(inspect.getsource(rp))
    tree.body = [n for n in tree.body if not (
        isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    code = ast.dump(tree)
    for word in ('similar', 'overlap', 'locate', 'affinity', 'difflib',
                 'SequenceMatcher', 'ratio'):
        assert word.lower() not in code.lower(), \
            f'{word} has no business in the repair step'


def test_an_annotation_marker_inside_a_tag_never_reaches_the_comparison():
    """Why a letter in <na> cannot be mistaken for missing scripture.

    strip_markup drops <na> and <cr> with their contents, so the upstream
    text the classifier compares against never carries an annotation marker
    in the first place. The classifier's apparatus-tag branch is therefore a
    guard on that property rather than a live path, and this is the property.
    """
    from reference_parser import strip_markup
    raw = ('For <na>(c)</na> <sc>A little Child is Born</sc> TO US, '
           '<cr>[1]</cr> and a son is given to us,')
    out = strip_markup(raw)
    assert '(c)' not in out and '[1]' not in out
    assert out == 'For A little Child is Born TO US, and a son is given to us,'


def test_the_cache_is_not_committed():
    import os
    here = os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    with open(os.path.join(here, '.gitignore')) as fh:
        assert 'backend/.upstream-cache/' in fh.read()


def test_the_damaged_set_is_the_reviewed_list_not_a_constant(tmp_path, monkeypatch):
    """A verse stops being damaged when the repair has actually landed.

    The guard exists so a curated passage is never rebuilt out of a verse
    that is missing words. Which verses those are was a hand-kept constant,
    which meant it stayed true only until the repair ran. It now reads the
    reviewed list and asks the table, by exact comparison against the
    replacement the list names.
    """
    import json
    import migrations.rebuild_scripture_text as rb

    entry = {
        'book': 'isaie', 'chapter': 9, 'verse': 6,
        'missing': 'a little child is born',
        'expected_current': 'For TO US,',
        'replacement': 'For A little Child is Born TO US,',
        'evidence': 'For <na>(c)</na> <sc>A little Child is Born</sc> TO US,',
    }
    p = tmp_path / 'reviewed-repairs.json'
    p.write_text(json.dumps({'repairs': [entry]}))
    monkeypatch.setattr(rb, 'REVIEWED_LIST', str(p))

    class Session:
        def __init__(self, text):
            self.text = text

        def execute(self, *a, **k):
            holder = self
            class R:
                def scalar(self_inner):
                    return holder.text
            return R()

    before = rb.damaged_verses(Session(entry['expected_current']))
    assert before == {('isaie', 9, 6)}, 'still missing words, so still guarded'

    after = rb.damaged_verses(Session(entry['replacement']))
    assert after == set(), 'repaired, so nothing to guard against'


def test_without_a_reviewed_list_the_guard_still_asks_the_table(monkeypatch):
    """The fallback was a constant too, and constants go stale.

    With no list it named the same two verses whatever the table held, so a
    verse stayed guarded after the repair had put its words back and the
    row resting on it stayed in manual review for good. It now checks the
    verses it names for the words they lost.
    """
    import migrations.rebuild_scripture_text as rb
    monkeypatch.setattr(rb, 'REVIEWED_LIST', '/nonexistent/reviewed-repairs.json')
    assert set(rb.CONFIRMED_DAMAGED) == {('isaie', 9, 6), ('1-machabees', 8, 23)}

    class Session:
        def __init__(self, texts):
            self.texts = texts

        def execute(self, *a, **k):
            p = a[1]
            holder = self
            class R:
                def scalar(self_inner):
                    return holder.texts.get((p['s'], p['c'], p['v']))
            return R()

    missing = Session({
        ('isaie', 9, 6): 'For TO US, and a son is given to us,',
        ('1-machabees', 8, 23): 'BE IT , and to the nation of the Jews',
    })
    assert rb.damaged_verses(missing) == {('isaie', 9, 6), ('1-machabees', 8, 23)}

    whole = Session({
        ('isaie', 9, 6): 'For A little Child is Born TO US, and a son is given to us,',
        ('1-machabees', 8, 23): 'BE IT Well to The Romans, and to the nation of the Jews',
    })
    assert rb.damaged_verses(whole) == set(), 'repaired, so nothing to guard'


def test_an_exact_match_outranks_the_damage_guard():
    """Row 381 after the repair: nothing left for the guard to protect.

    The guard answered first, so a row whose stored words already agreed
    with its verse was still sent to manual review because the verse had
    once been damaged. Found by projecting the repair onto the production
    export: stored and cited text identical, still flagged.
    """
    from scripture import classify as cls
    text = ('For A little Child is Born TO US, and a son is given to us, and '
            'his principality is made upon his shoulder:')
    verdict, why = cls.verdict({}, 'Peace', text, text, 'n/a', damaged=True)
    assert verdict == 'preserve unchanged'
    assert 'already holds' in why

    # and while the words really are gone, it still holds the row back
    verdict, _ = cls.verdict({}, 'Peace', text, 'For TO US, and a son is given '
                             'to us, and his principality is made upon his '
                             'shoulder:', 'n/a', damaged=True)
    assert verdict == 'manual review'


# --------------------------------------------------------------------------
# A cached reading is wrong when it holds the wrong verses, not when its
# spelling differs from ours. Asking the second question produced 106
# proposed changes across 66 dates and most of them were our own two
# transcriptions of the 1582/1610 disagreeing.
# --------------------------------------------------------------------------

def test_a_reading_whose_spelling_differs_is_left_alone():
    """quire against choir is not a reason to rewrite a reading."""
    from scripture import readings as rd
    verses = [((149, 1), 'Sing ye to our Lord a new song: his praise in the '
                         'church of the saints.'),
              ((149, 3), 'Let them praise his name in choir: let them sing to '
                         'him in timbrel and psalter.')]
    cached = ('Sing ye to our Lord a new song: his praise in the church of '
              'the saints. Let them praise his name in quire: let them sing '
              'to him in timbrel and psalter.')
    call, why = rd.verdict(cached, verses)
    assert call == 'leave'
    assert 'quire/choir' in why


def test_ligatures_and_ampersands_are_not_a_reason_either():
    from scripture import readings as rd
    verses = [((17, 7), 'they returned into Egypt, & out of the hand of '
                        'Pharao the king of Egypt, they worshipped.')]
    cached = ('they returned into \u00c6gypt, and out of the hand of Pharao '
              'the king of \u00c6gypt, they worshipped.')
    call, _why = rd.verdict(cached, verses)
    assert call == 'leave', 'two spellings of the same word'


def test_a_verse_said_twice_is_a_reason_to_rewrite():
    """"Psalm 48:2-3Ab, 3cd-4" names verse 3 once; the cache said it twice."""
    from scripture import readings as rd
    v2 = 'Great is our Lord, and to be praised exceedingly in the city of our God.'
    v3 = ('Mount Sion is founded with the exultation of the whole earth, the '
          'sides of the North, the city of the great King.')
    v4 = 'God shall be known in the houses thereof, when he shall receive it.'
    verses = [((47, 2), v2), ((47, 3), v3), ((47, 4), v4)]
    call, why = rd.verdict(f'{v2} {v3} {v3} {v4}', verses)
    assert call == 'rewrite'
    assert '47:3' in why


def test_a_missing_verse_is_a_reason_to_rewrite():
    from scripture import readings as rd
    a = 'And Isaie the son of Amos sent to Ezechias, saying: Thus saith our Lord.'
    b = 'This is the word that our Lord hath spoken of him: The virgin daughter.'
    call, why = rd.verdict(a, [((19, 20), a), ((19, 21), b)])
    assert call == 'rewrite'
    assert '19:21' in why


def test_a_reading_is_not_rewritten_to_serve_a_verse_it_does_not_name():
    """The dangerous direction: our text adding a verse the citation omits."""
    from scripture import readings as rd
    named = 'Mercy and truth have met each other: justice and peace have kissed.'
    other = 'Truth is risen out of the earth: and justice hath looked down from heaven.'
    verses = [((84, 11), named)]
    pool = [((84, 11), rd.words(named)), ((84, 12), rd.words(other))]
    call, why = rd.verdict(named + ' ' + other, verses, pool)
    assert call == 'rewrite', 'the cache holds a verse the citation does not name'
    assert '84:12' in why

    # and the reverse: our fresh text would add it
    call, why = rd.verdict(named, [((84, 11), named), ((84, 12), other)],
                           [(w, rd.words(t)) for w, t in
                            [((84, 11), named)]])
    assert call == 'rewrite'


def test_an_unexplained_long_run_is_held_back():
    """If a long run is no verse of these chapters, nobody knows what it is."""
    from scripture import readings as rd
    v = 'Let them praise his name in choir: let them sing to him in timbrel.'
    cached = v + ' and here are a dozen words belonging to nothing at all in view'
    call, why = rd.verdict(cached, [((149, 3), v)], [((149, 3), rd.words(v))])
    assert call == 'leave'
    assert 'held back' in why


def test_a_fused_word_holds_the_reading_back():
    """Our Bible lost the space in "I say"; the cached reading has it."""
    from scripture import readings as rd
    ours = 'Isay to you, in that night there shall be two in one bed.'
    cached = 'I say to you, in that night there shall be two in one bed.'
    call, why = rd.verdict(cached, [((17, 34), ours)])
    assert call == 'leave'
    assert 'Isay' in why
    assert rd.fused_words_in(ours) == ['Isay']
    assert rd.fused_words_in('And Herod the king, and Ithamar, and Osee') == [], \
        'proper names are not fused words'


# --------------------------------------------------------------------------
# Psalm 119 heads each octave with a Hebrew letter and a gloss. That belongs
# in the reader and not at the start of a Mass reading.
# --------------------------------------------------------------------------

def test_the_hebrew_letter_heading_comes_off_a_reading():
    from scripture import readings as rd
    assert rd.strip_heading('Gimel. Fullness. Render to thy servant, quicken me.') \
        == 'Render to thy servant, quicken me.'
    assert rd.strip_heading('Alleluia. Aleph. Doctrine. Blessed are the immaculate.') \
        == 'Alleluia. Blessed are the immaculate.'
    assert rd.strip_heading('Beth. House. Wherein doth a young man correct his way?') \
        == 'Wherein doth a young man correct his way?'


def test_the_heading_is_left_in_the_bible_text_itself():
    """Stripping it is a reading-time thing. The verse keeps its heading."""
    from scripture import readings as rd
    verse = 'Gimel. Fullness. Render to thy servant, quicken me.'
    assert rd.strip_heading(verse) != verse
    # nothing in the module writes, and the reader path does not call it
    import inspect
    src = inspect.getsource(rd)
    assert 'update' not in src.lower() and 'commit' not in src.lower()


def test_a_sentence_that_merely_starts_with_a_letter_name_is_not_a_heading():
    from scripture import readings as rd
    for keep in ('He that hath ears to hear, let him hear.',
                 'Sin. Tooth and claw are not scripture headings here',
                 'Mem. lower case gloss stays'):
        assert rd.strip_heading(keep) == keep


# --------------------------------------------------------------------------
# The two halves apply independently, and Seek writes only from a list.
# --------------------------------------------------------------------------

def test_seek_only_and_readings_only_are_opposites():
    import pytest as _pytest
    import migrations.rebuild_scripture_text as rb
    assert rb._cli(['--seek-only'])['do_readings'] is False
    assert rb._cli(['--seek-only'])['do_seek'] is True
    assert rb._cli(['--readings-only'])['do_seek'] is False
    with _pytest.raises(SystemExit):
        rb._cli(['--seek-only', '--readings-only'])


def test_the_approved_list_needs_an_id_and_the_expected_text(tmp_path):
    import json
    import pytest as _pytest
    import migrations.rebuild_scripture_text as rb
    good = tmp_path / 'ok.json'
    good.write_text(json.dumps({'rows': [{'id': 313, 'expected_current': 'x'}]}))
    assert rb.load_approved(str(good)) == {313: 'x'}
    for bad in ({'rows': [{'id': 313}]},
                {'rows': [{'expected_current': 'x'}]},
                {'rows': [{'id': 313, 'expected_current': '  '}]}):
        p = tmp_path / 'bad.json'
        p.write_text(json.dumps(bad))
        with _pytest.raises(SystemExit):
            rb.load_approved(str(p))


def test_the_shipped_approved_list_covers_exactly_the_sixteen():
    """The list is the 16 edition normalisations and nothing else."""
    import migrations.rebuild_scripture_text as rb
    approved = rb.load_approved(rb.APPROVED_SEEK)
    assert set(approved) == set(range(313, 328)) | {1437}
    assert all(v.strip() for v in approved.values())


# --------------------------------------------------------------------------
# A single letter is normally an annotation marker. I and O are words.
# --------------------------------------------------------------------------

def test_a_lone_i_or_o_is_deferred_rather_than_discarded(tmp_path, monkeypatch, capsys):
    """"I say to you" and "O Lord" are scripture, letter or not."""
    import json
    c, cache = _classifier(
        tmp_path, monkeypatch,
        {'luke-10': {'12': 'And I say to you, it shall be more tolerable'},
         'psalms-3': {'4': 'But thou O Lord art my protector, my glory'},
         'galatians-5': {'25': 'If we live by the Spirit, b by the Spirit let us walk.'}},
        {('luke', 10, 12): 'And say to you, it shall be more tolerable',
         ('psalms', 3, 4): 'But thou Lord art my protector, my glory',
         ('galatians', 5, 25): 'If we live by the Spirit, by the Spirit let us walk.'})
    c.main([])
    out = capsys.readouterr().out
    i = out.index('A LONE "I" OR "O"')
    j = out.index('DEFERRED TO THE PRINTED EDITION')
    assert 'luke 10:12' in out[i:j]
    assert 'psalms 3:4' in out[i:j]
    k = out.index('EXCLUDED: ANNOTATION MARKERS')
    assert 'galatians 5:25' in out[k:out.index('EXCLUDED: VERSE DIVISION')]
    assert json.loads((cache / 'reviewed-repairs.json').read_text())['repairs'] == [], \
        'deferred is not repaired either'
    assert 'luke 10:12' in (cache / 'unresolved-differences.txt').read_text()


def test_a_short_span_in_a_neighbour_is_not_verse_division(tmp_path, monkeypatch, capsys):
    """"and our Lord" turning up next door is common wording, not structure."""
    import json
    c, cache = _classifier(
        tmp_path, monkeypatch,
        {'ruth-1': {'2': 'And he took a wife of the women of Moab and our Lord blessed'}},
        {('ruth', 1, 1): 'In the days of one judge and our Lord was with him',
         ('ruth', 1, 2): 'And he took a wife of the women of Moab blessed'})
    c.main([])
    out = capsys.readouterr().out
    i = out.index('EXCLUDED: VERSE DIVISION')
    j = out.index('EXCLUDED: VERSES CARRYING AN ALTERNATE READING')
    assert 'ruth 1:2' not in out[i:j], 'a short span proves nothing'
    assert 'ruth 1:2' in out[out.index('DEFERRED TO THE PRINTED EDITION'):]
    assert json.loads((cache / 'reviewed-repairs.json').read_text())['repairs'] == []


def test_a_long_span_in_a_neighbour_still_is_verse_division(tmp_path, monkeypatch, capsys):
    c, _cache = _classifier(
        tmp_path, monkeypatch,
        {'psalms-5': {'13': 'For thou wilt bless the just. But I in the '
                            'multitude of thy mercy will enter into thy house'}},
        {('psalms', 5, 13): 'For thou wilt bless the just.',
         ('psalms', 5, 14): 'But I in the multitude of thy mercy will enter '
                            'into thy house'})
    c.main([])
    out = capsys.readouterr().out
    i = out.index('EXCLUDED: VERSE DIVISION')
    j = out.index('EXCLUDED: VERSES CARRYING AN ALTERNATE READING')
    assert 'psalms 5:13' in out[i:j]


def test_the_reading_path_strips_the_heading_and_the_reader_does_not():
    """english() takes it off for a reading. Nothing takes it off the verse."""
    import inspect
    import migrations.rebuild_scripture_text as rb
    src = inspect.getsource(rb.english)
    assert "source == 'daily_readings'" in src
    assert 'strip_heading' in src
    i = src.index('strip_heading')
    assert src.rindex("source == 'daily_readings'", 0, i) > 0, \
        'the strip has to be inside the readings branch'


def _seek_db(monkeypatch, rows, verses):
    """A table of curated rows and a Bible, for the apply gate."""
    import migrations.rebuild_scripture_text as rb
    state = {'writes': []}

    class Session:
        def execute(self, *a, **k):
            q = str(a[0])
            p = a[1] if len(a) > 1 else {}
            if 'update scripture_passages' in q:
                state['writes'].append(p['id'])
                class U:
                    rowcount = 1
                return U()
            if 'from scripture_passages' in q:
                class R:
                    def mappings(self_inner):
                        return self_inner
                    def all(self_inner):
                        return rows
                return R()
            holder = verses
            class V:
                def scalar(self_inner):
                    return holder.get((p.get('s'), p.get('c'), p.get('v')))
                def mappings(self_inner):
                    return self_inner
                def all(self_inner):
                    return [{'verse_num': v, 'text': t}
                            for (s, c, v), t in holder.items()
                            if s == p.get('s') and c == p.get('c')]
            return V()

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(rb, 'SessionLocal', lambda: Session())
    return rb, state


def test_nothing_is_rewritten_without_an_approved_list(capsys, monkeypatch):
    """The classification is a recommendation, not permission to write."""
    import migrations.rebuild_scripture_text as rb
    report = {k: [] for k in (
        'seek_changed', 'seek_skipped', 'seek_citation', 'seek_manual',
        'seek_blocked', 'seek_written')}
    report['seek_unchanged'] = 0
    rows = [{'id': 313, 'category': 'Discernment', 'reference': 'James 1:5',
             'text': 'But if any of you want wisdom, let him ask of God.'}]
    verses = {('james', 1, 5): 'But if any of you lack wisdom, let him ask of God.'}
    rb_mod, state = _seek_db(monkeypatch, rows, verses)
    db = rb_mod.SessionLocal()
    rb_mod.seek_passages(db, True, report, approved=None)
    assert state['writes'] == [], 'no list, no write'
    assert report['seek_blocked'], 'and it must say so'
    assert 'no approved list' in report['seek_blocked'][0][2]

    # on the list, with the right expected text: written
    report2 = {k: [] for k in report if isinstance(report[k], list)}
    report2['seek_unchanged'] = 0
    rb_mod.seek_passages(db, True, report2,
                         approved={313: rows[0]['text']})
    assert state['writes'] == [313]

    # on the list, but the stored text has moved since: not written
    state['writes'].clear()
    report3 = {k: [] for k in report if isinstance(report[k], list)}
    report3['seek_unchanged'] = 0
    rb_mod.seek_passages(db, True, report3, approved={313: 'something else'})
    assert state['writes'] == []
    assert 'not what the approved list expects' in report3['seek_blocked'][0][2]

    # a row the list does not mention: not written
    state['writes'].clear()
    report4 = {k: [] for k in report if isinstance(report[k], list)}
    report4['seek_unchanged'] = 0
    rb_mod.seek_passages(db, True, report4, approved={999: 'x'})
    assert state['writes'] == []
    assert 'not on the approved list' in report4['seek_blocked'][0][2]


# --------------------------------------------------------------------------
# "Isay to you" is "I say", with the space gone. Confirmed from the upstream
# or not repaired, and never confused with a proper name.
# --------------------------------------------------------------------------

def test_a_fused_word_is_repaired_only_when_the_upstream_has_the_space(
        tmp_path, monkeypatch, capsys):
    import json
    import migrations.classify_fused_words as fw
    cache = tmp_path / 'cache'
    cache.mkdir()
    (cache / 'luke-10.json').write_text(json.dumps({
        '12': 'I say to you, it shall be more tolerable for Tyre and Sidon'}))
    (cache / 'acts-4.json').write_text(json.dumps({
        '27': 'For there assembled together in this city against thy holy '
              'child Jesus, whom thou hast anointed, Herod and Pontius Pilate'}))
    stored = {
        ('luke', 10, 12): 'Isay to you, it shall be more tolerable for Tyre and Sidon',
        ('acts', 4, 27): 'For there assembled together in this city against thy '
                         'holy child Jesus, whom thou hast anointed, Herod and '
                         'Pontius Pilate',
    }
    monkeypatch.setattr(fw, 'CACHE', str(cache))

    class Session:
        def execute(self, *a, **k):
            rows = [{'book_slug': b, 'chapter_num': c, 'verse_num': v, 'text': t}
                    for (b, c, v), t in stored.items()]
            class R:
                def mappings(self_inner):
                    return self_inner
                def all(self_inner):
                    return rows
            return R()

        def close(self):
            pass

    monkeypatch.setattr(fw, 'SessionLocal', lambda: Session())
    assert fw.main([]) == 0
    out = capsys.readouterr().out
    assert 'luke 10:12' in out
    assert 'Herod' not in out.split('CONFIRMED: THE REPAIR LIST')[1].split('NOT CONFIRMED')[0]

    data = json.loads((cache / 'fused-word-repairs.json').read_text())
    assert data['coverage'] == 'complete'
    assert len(data['repairs']) == 1
    r = data['repairs'][0]
    assert (r['book'], r['chapter'], r['verse']) == ('luke', 10, 12)
    assert r['replacement'].startswith('I say to you')
    assert r['expected_current'].startswith('Isay to you')
    assert r['evidence']


def test_the_fused_word_list_is_what_the_repair_migration_already_reads():
    """One format, one atomic apply, one set of safeguards."""
    import migrations.repair_markup_damage as rp
    import migrations.classify_fused_words as fw
    import inspect
    src = inspect.getsource(fw)
    for field in rp.REQUIRED:
        assert field in src, f'{field} has to be in every entry'
    assert "'coverage'" in src


def test_the_skipped_reading_review_changes_nothing():
    import inspect
    import migrations.review_skipped_readings as rs
    src = inspect.getsource(rs)
    for word in ('update ', 'insert ', 'delete ', 'commit'):
        assert word not in src.lower(), f'{word!r} has no business in a review'


# --------------------------------------------------------------------------
# fix8: finishing the readings. A defect in the cached text is not a
# spelling difference, and the cache is the only place a repaired defect
# still survives.
# --------------------------------------------------------------------------

def test_a_fused_word_in_the_cache_is_rewritten_not_held_back():
    """The direction matters and it has flipped.

    Before the Bible was repaired, our text had "Isay" and the cache had
    "I say", so rewriting would have spread the defect and the reading was
    held back. The repairs landed, so now the cache is the only place it
    survives and holding back preserves it.
    """
    from scripture import readings as rd
    ours = 'I say to you, in that night there shall be two in one bed.'
    cached = 'Isay to you, in that night there shall be two in one bed.'
    call, why = rd.verdict(cached, [((17, 34), ours)])
    assert call == 'repair', 'only the defect, not the whole passage'
    assert 'Isay' in why and 'lost space' in why
    assert rd.repair_cached(cached) == ours

    for word in ('Afire', 'Ispake'):
        defects = rd.cached_defects(f'And {word} went before him')
        assert defects and word in defects[0]


def test_a_heading_in_an_existing_cached_reading_is_rewritten():
    """Not only newly generated readings. The cached ones carry it too."""
    from scripture import readings as rd
    ours = 'Render to thy servant, quicken me: and I shall keep thy words.'
    cached = ('Gimel. Fullness. Render to thy servant, quicken me: and I '
              'shall keep thy words.')
    call, why = rd.verdict(cached, [((118, 17), ours)])
    assert call == 'repair'
    assert 'Gimel' in why and 'heading' in why
    assert rd.repair_cached(cached) == ours

    # mid-passage, which is where it actually sits once verses are joined
    joined = ('Blessed are the immaculate in the way. Gimel. Fullness. '
              'Render to thy servant, quicken me.')
    assert rd.cached_defects(joined)
    assert 'Gimel' in rd.cached_defects(joined)[0]


def test_an_ordinary_spelling_difference_is_still_not_a_defect():
    """The two must not be confused in either direction."""
    from scripture import readings as rd
    assert rd.cached_defects('Let them praise his name in quire') == []
    assert rd.cached_defects('they returned into Ægypt') == []
    assert rd.cached_defects('And Herod the king was troubled') == []


def test_the_report_separates_spelling_from_words_that_are_only_on_one_side():
    from scripture import readings as rd
    swap = rd.describe_wording(['in', 'quire', 'today'], ['in', 'choir', 'today'])
    assert 'word substitutions, undetermined: quire/choir' in swap
    assert 'harmless' not in swap and 'spelling variant' not in swap

    gone = rd.describe_wording(['come', 'to', 'me', 'now'], ['come', 'now'])
    assert 'words only in the cache: to, me' in gone


# --------------------------------------------------------------------------
# November 1. The Vulgate puts the meek before those who mourn, the
# lectionary the other way round, and both have to be right in their own
# place.
# --------------------------------------------------------------------------

def test_the_beatitudes_keep_douay_numbering_and_lectionary_order():
    from scripture.resolver import resolve
    from services import resolved_segments

    # the reader: our own numbering, nothing moved
    native = resolve('Matthew 5:1-12', 'bible_reader')
    assert native.segments == [(5, list(range(1, 13)))]

    # the reading: 5:4 is "they that mourn" there and 5:5 here, so the two
    # are transposed and served in the order the lectionary reads them
    lect = resolve('Matthew 5:1-12a', 'daily_readings')
    assert lect.verified
    assert lect.segments == [(5, [1, 2, 3, 5, 4, 6, 7, 8, 9, 10, 11, 12])]
    _slug, segments = resolved_segments('Matthew 5:1-12a', 'daily_readings')
    assert segments == [(5, [(1, 3), (5, 5), (4, 4), (6, 12)])], \
        'the transposition has to survive into the ranges, not be sorted away'


# --------------------------------------------------------------------------
# Two of the eleven, checked against the USCCB page for one day each.
# --------------------------------------------------------------------------

def test_only_citations_checked_verse_by_verse_are_approved():
    """A chapter-wide rule claims more than was looked at.

    The first attempt keyed this by chapter, which approved the whole of
    Wisdom 6 and the whole of Micah 5 on the strength of one phrase each.
    It is keyed by citation now, and the note on each records the per-verse
    anchors that were actually checked.
    """
    from scripture.mapping import CHECKED_AGAINST_THE_LECTIONARY as checked
    from scripture.resolver import resolve

    assert not hasattr(__import__('scripture.mapping', fromlist=['x']),
                       'LECTIONARY_SHIFT'), 'the chapter-wide table is gone'
    for key in checked:
        ref = key.split('|', 1)[1]
        assert ':' in ref, f'{key} has to name one citation, not a chapter'

    wisdom = resolve('Wisdom 6:12-16', 'daily_readings')
    assert wisdom.verified and wisdom.segments == [(6, [13, 14, 15, 16, 17])]
    # the neighbouring citation in the same chapter is NOT approved by it
    assert not resolve('Wisdom 6:17-20', 'daily_readings').verified

    psalm = resolve('Psalm 10:1-2, 3-4, 7-8, 14', 'daily_readings')
    assert psalm.verified
    assert psalm.segments == [(9, [22, 23, 24, 25, 28, 29, 35])], \
        'nonconsecutive selection preserved, verse 14 is our 9:35'

    # Micah is resolved now, from the chapter texts rather than the
    # readings page, and to the verses those anchored
    assert resolve('Micah 5:1-4a', 'daily_readings').segments == [(5, [2, 3, 4, 5])]

    # a citation in the same book and chapter that was not checked
    for ref in ('Micah 5:5-9', 'Job 42:7-11', 'Wisdom 6:17-20'):
        assert not resolve(ref, 'daily_readings').verified, \
            f'{ref} was not checked, so it must not inherit the approval'


# --------------------------------------------------------------------------
# The readings manifest.
# --------------------------------------------------------------------------

def test_the_readings_manifest_needs_every_field(tmp_path):
    import json
    import pytest as _pytest
    import migrations.rebuild_scripture_text as rb
    entry = {'date': '2026-08-04', 'field': 'psalm_text',
             'reference': 'Psalm 102:16-18, 19-21, 29, 22-23',
             'expected_current': 'old', 'replacement': 'new'}
    p = tmp_path / 'm.json'
    p.write_text(json.dumps({'readings': [entry]}))
    assert rb.load_approved_readings(str(p)) == {
        ('2026-08-04', 'psalm_text'): ('old', 'new', entry['reference'])}

    for drop in rb.READING_REQUIRED:
        bad = dict(entry)
        bad[drop] = ''
        p.write_text(json.dumps({'readings': [bad]}))
        with _pytest.raises(SystemExit):
            rb.load_approved_readings(str(p))

    same = dict(entry, replacement='old')
    p.write_text(json.dumps({'readings': [same]}))
    with _pytest.raises(SystemExit):
        rb.load_approved_readings(str(p))


def test_writing_the_manifest_is_read_only():
    import pytest as _pytest
    import migrations.rebuild_scripture_text as rb
    assert rb._cli(['--write-manifest', '/tmp/x.json'])['manifest'] == '/tmp/x.json'
    with _pytest.raises(SystemExit):
        rb._cli(['--write-manifest', '/tmp/x.json', '--apply'])


def test_the_readings_update_carries_the_expected_text():
    import inspect
    import migrations.rebuild_scripture_text as rb
    src = inspect.getsource(rb.cached_readings)
    i = src.index('update daily_content')
    stmt = src[i:src.index('"""', i) if '"""' in src[i:i + 400] else i + 300]
    assert '= :before' in stmt, 'the check has to be part of the write'
    assert 'rowcount != 1' in src


# --------------------------------------------------------------------------
# fix8 again, after review. Each of these is a failure that was reported,
# not a restatement of something that already passed.
# --------------------------------------------------------------------------

def test_a_defect_authorises_only_the_defect_being_corrected():
    """The replacement is the cached text with one thing changed.

    This is the fault the review found. A confirmed lost space or heading
    was being used as licence to replace the whole reading with our own
    text, which would have carried in every undetermined wording difference
    alongside it under cover of a repair that was agreed.
    """
    from scripture import readings as rd
    ours = ('I say to you, let them praise his name in choir: for they shall '
            'possess the land.')
    cached = ('Isay to you, let them praise his name in quire: for they shall '
              'possess the land.')
    call, _why = rd.verdict(cached, [((1, 1), ours)])
    assert call == 'repair'
    fixed = rd.repair_cached(cached)
    assert fixed.startswith('I say to you')
    assert 'quire' in fixed, 'the unverified word must survive the repair'
    assert 'choir' not in fixed, 'and our wording must not be imported'


def test_july_18_is_corrected_rather_than_held_back():
    """Reported: the documentation claimed this and the code did not do it.

    The cached psalm is modern Psalm 9; the citation names modern Psalm 10,
    which our edition joins to 9. The differing runs come out as verse
    fragments, so the verse-anchored rule could not name it and held it
    back. The selection is now checked verse by verse against the USCCB
    page, which is what permits the rewrite.
    """
    from scripture import readings as rd
    from scripture.mapping import CHECKED_AGAINST_THE_LECTIONARY as checked
    from scripture.resolver import resolve

    ref = 'Psalm 10:1-2, 3-4, 7-8, 14'
    assert f'nabre|{ref}' in checked
    assert resolve(ref, 'daily_readings').segments == [
        (9, [22, 23, 24, 25, 28, 29, 35])]

    named = [((9, 22), 'Why Lord hast thou departed far off, despisest in '
                       'opportunities, in tribulation?'),
             ((9, 23), 'Whilst the impious is proud, the poor is set on fire: '
                       'they are caught in the counsels which they devise.')]
    # our psalm 9 also holds modern psalm 9, which is what was cached
    pool = [(w, rd.words(x)) for w, x in named] + [
        ((9, 2), rd.words('I will confess to thee o Lord with all my heart: '
                          'I will tell all thy marvelous things.'))]
    # the production cached text: modern psalm 9, run together, so the
    # differing runs come out as fragments of verses rather than verses
    cached = ('Unto the end, for the secrets of the son, the Psalm of David. '
              'I will confess to thee, o Lord, with all my heart: I will tell '
              'all thy marvelous things. I will be glad and rejoice in thee: '
              'I will sing to thy name, o most High.')
    held, why = rd.verdict(cached, named, [], selection_verified=False)
    assert held == 'leave', 'without the check it is rightly held back'
    assert 'held back' in why
    call, why = rd.verdict(cached, named, pool, selection_verified=True)
    assert call == 'rewrite'
    assert '9:2' in why, 'and it names the verse that gives it away'


def test_november_1_corrects_an_existing_cached_gospel():
    """Reported: future generation was right, the cached row was not."""
    from scripture import readings as rd
    poor = 'Blessed are the poor in spirit: for theirs is the Kingdom of Heaven.'
    meek = 'Blessed are the meek: for they shall possess the land.'
    mourn = 'Blessed are they that mourn: for they shall be comforted.'
    # the lectionary order: poor, mourn, meek -- our 5:3, 5:5, 5:4
    ours = [((5, 3), poor), ((5, 5), mourn), ((5, 4), meek)]
    cached = f'{poor} {meek} {mourn}'          # our own printed order
    call, _why = rd.verdict(cached, ours, [], selection_verified=True)
    assert call == 'rewrite', 'the cached gospel is in the wrong order'


def test_the_manifest_validates_the_reference_and_rejects_duplicates(tmp_path):
    """Reported: the reference was required and then discarded."""
    import json
    import pytest as _pytest
    import migrations.rebuild_scripture_text as rb
    base = {'date': '2026-08-04', 'field': 'psalm_text',
            'reference': 'Psalm 102:16-18, 19-21, 29, 22-23',
            'expected_current': 'old', 'replacement': 'new'}
    p = tmp_path / 'm.json'

    p.write_text(json.dumps({'readings': [base]}))
    loaded = rb.load_approved_readings(str(p))
    assert loaded[('2026-08-04', 'psalm_text')][2] == base['reference'], \
        'the reference has to be kept, not just required'

    p.write_text(json.dumps({'readings': [base, dict(base, replacement='other')]}))
    with _pytest.raises(SystemExit) as e:
        rb.load_approved_readings(str(p))
    assert 'twice' in str(e.value)

    p.write_text(json.dumps({'readings': [dict(base, field='psalm_txt')]}))
    with _pytest.raises(SystemExit):
        rb.load_approved_readings(str(p))

    p.write_text(json.dumps({'readings': [dict(base, date='4 Aug 2026')]}))
    with _pytest.raises(SystemExit):
        rb.load_approved_readings(str(p))


def test_the_reference_is_part_of_the_guarded_update():
    import inspect
    import migrations.rebuild_scripture_text as rb
    src = inspect.getsource(rb.cached_readings)
    i = src.index('update daily_content')
    stmt = src[i:i + 400]
    assert '= :before' in stmt
    assert '= :ref' in stmt, 'the citation has to be checked in the write too'
    assert 'and this row now cites' in src, \
        'and a changed citation has to be reported'


def test_the_report_counts_proposals_writes_and_holds_apart():
    """Reported: 32 proposed across 30 dates printed as zero rewritten."""
    import inspect
    import migrations.rebuild_scripture_text as rb
    src = inspect.getsource(rb.main)
    for label in ('readings proposed', 'of which rewritten', 'of which repaired',
                  'readings written', 'readings not cleared', 'readings held back'):
        assert label in src, f'{label!r} has to be reported separately'
    assert "nothing is written without --apply" in src


def test_the_whole_verse_policy_and_its_disclosure_stand():
    """A letter suffix says where the lectionary stops. We serve the verse."""
    from reference_parser import _parse_verse_list
    assert _parse_verse_list('1-12a') == [(1, 12)], 'the suffix is dropped'
    assert _parse_verse_list('30e, 31-32') == [(30, 30), (31, 32)]

    import inspect
    import migrations.rebuild_scripture_text as rb
    src = inspect.getsource(rb.main)
    assert 'served as whole verses' in src
    assert 'never as the text' in src, 'and what USCCB was used for'


def test_the_citation_key_settles_only_the_dash_and_the_case():
    """The lectionary prints a cross-chapter span with an em dash.

    A table keyed on a hyphen then fails to match the very citation it was
    written for, silently, and the reading stays unserved.
    """
    from scripture.mapping import citation_key
    from scripture.resolver import resolve

    assert citation_key('Sirach 27:30—28:7') == citation_key('Sirach 27:30-28:7')
    assert citation_key('Revelation 11:19A; 12:1-6A, 10AB') == \
        citation_key('Revelation 11:19a; 12:1-6a, 10ab')
    # and nothing else is settled: a different passage stays different
    assert citation_key('Sirach 27:30-28:7') != citation_key('Sirach 27:30-28:8')
    assert citation_key('John 11:19-27') != citation_key('Luke 11:19-27')

    for form in ('Sirach 27:30—28:7', 'Sirach 27:30-28:7'):
        r = resolve(form, 'daily_readings')
        assert r.verified, form
        assert r.segments == [(27, [33]), (28, [1, 2, 3, 4, 5, 6, 7, 8])]


def test_the_eight_checked_citations_resolve_to_the_anchored_verses():
    """One assertion per page actually read, with the mapping it established."""
    from scripture.resolver import resolve
    expected = {
        'Hosea 2:16, 17c-18, 21-22': [(2, [14, 15, 16, 19, 20])],
        'Hosea 14:2-10': [(14, [2, 3, 4, 5, 6, 7, 8, 9, 10])],
        'John 11:19-27': [(11, [19, 20, 21, 22, 23, 24, 25, 26, 27])],
        'Revelation 11:19A; 12:1-6A, 10AB': [(11, [19]),
                                             (12, [1, 2, 3, 4, 5, 6, 10])],
        'Sirach 27:30—28:7': [(27, [33]), (28, [1, 2, 3, 4, 5, 6, 7, 8])],
        'Job 38:1, 12-21; 40:3-5': [(38, [1, 12, 13, 14, 15, 16, 17, 18, 19,
                                          20, 21]), (39, [33, 34, 35])],
        'Sirach 50:22-24': [(50, [24, 25, 26])],
        'Genesis 49:2, 8-10': [(49, [2, 8, 9, 10])],
    }
    for ref, segments in expected.items():
        r = resolve(ref, 'daily_readings')
        assert r.verified, f'{ref} should be verified'
        assert r.segments == segments, ref
        assert 'Only this' in ' '.join(r.notes), \
            f'{ref} must say it claims only this selection'


def test_a_cross_chapter_reading_keeps_both_segments():
    """Job 40:3-5 lands in our chapter 39, so the reading spans two."""
    from scripture.resolver import resolve
    r = resolve('Job 38:1, 12-21; 40:3-5', 'daily_readings')
    assert [c for c, _v in r.segments] == [38, 39]
    assert r.segments[1] == (39, [33, 34, 35])
    # and the gap inside the first segment survives: verse 1, then 12 on
    assert r.segments[0][1][:2] == [1, 12]


def test_a_verified_selection_does_not_license_importing_wording():
    """A verified verse number says nothing about two transcriptions.

    The override existed so July 18 could be corrected. Left broad it would
    have taken any unexplained run in a verified reading as proof of a wrong
    passage, which is how the quire-and-choir pile gets into the readings
    through the one door that was opened for something else.
    """
    from scripture import readings as rd
    verse = ('Why Lord hast thou departed far off, despisest in '
             'opportunities, in tribulation?')
    named = [((9, 22), verse)]
    pool = [((9, 22), rd.words(verse))]
    # the right verse, spelled differently, plus a long run of nothing
    cached = ('Why Lord hast thou departed far off, despiseth in '
              'opportunities, in tribulation? and here are a dozen more words '
              'belonging to nothing in view at all')
    call, why = rd.verdict(cached, named, pool, selection_verified=True)
    assert call == 'leave', 'the verse it names is cached; only wording differs'
    assert 'wording' in why

    # and with nothing to show the cache is another passage, a verse that
    # cannot be found is still not enough
    call, why = rd.verdict('something else entirely, at length, for a while',
                           named, pool, selection_verified=True)
    assert call == 'leave'
    assert 'not settled' in why


def test_all_eleven_citations_now_resolve():
    """The ten plus Wisdom, each to the verses its page anchored."""
    from scripture.resolver import resolve
    expected = {
        'Hosea 2:16, 17c-18, 21-22': [(2, [14, 15, 16, 19, 20])],
        'Hosea 14:2-10': [(14, [2, 3, 4, 5, 6, 7, 8, 9, 10])],
        'John 11:19-27': [(11, [19, 20, 21, 22, 23, 24, 25, 26, 27])],
        'Revelation 11:19A; 12:1-6A, 10AB': [(11, [19]),
                                             (12, [1, 2, 3, 4, 5, 6, 10])],
        'Micah 5:1-4a': [(5, [2, 3, 4, 5])],
        'Sirach 27:30—28:7': [(27, [33]), (28, [1, 2, 3, 4, 5, 6, 7, 8])],
        'Job 38:1, 12-21; 40:3-5': [(38, [1, 12, 13, 14, 15, 16, 17, 18, 19,
                                          20, 21]), (39, [33, 34, 35])],
        'Job 42:1-3, 5-6, 12-17': [(42, [1, 2, 3, 5, 6, 12, 13, 14, 15, 16])],
        'Wisdom 6:12-16': [(6, [13, 14, 15, 16, 17])],
        'Sirach 50:22-24': [(50, [24, 25, 26])],
        'Genesis 49:2, 8-10': [(49, [2, 8, 9, 10])],
    }
    for ref, segments in expected.items():
        r = resolve(ref, 'daily_readings')
        assert r.verified, f'{ref} should be verified'
        assert r.segments == segments, ref


def test_job_42_serves_the_combined_last_verse_once():
    """NABRE 42:16 and 42:17 are one verse in ours, so 12-17 ends at 16."""
    from scripture.resolver import resolve
    verses = resolve('Job 42:1-3, 5-6, 12-17', 'daily_readings').segments[0][1]
    assert verses.count(16) == 1
    assert 17 not in verses, 'our chapter has sixteen verses'
    assert 4 not in verses and 7 not in verses, 'the gaps stand'


def test_a_newly_resolved_citation_meets_a_nonempty_cache_without_rewriting():
    """John 11:19-27 is a Gospel, and its cached text is not empty.

    Every one of the eleven was unserved before, so a reconstruction that
    seeds them empty only proves the citation parses. What matters is what
    happens when the cached text is there and holds the right verses: the
    reading must be left alone, not replaced because the citation has just
    become resolvable.
    """
    from scripture import readings as rd
    from scripture.resolver import resolve

    r = resolve('John 11:19-27', 'daily_readings')
    assert r.verified and r.segments == [(11, list(range(19, 28)))]

    named = [((11, 19), 'And many of the Jews were come to Martha and Mary, '
                        'to comfort them concerning their brother.'),
             ((11, 20), 'Martha therefore when she heard that Jesus was come, '
                        'went to meet him; but Mary sat at home.')]
    pool = [(w, rd.words(x)) for w, x in named]
    # the cached gospel: these verses, with one word spelled otherwise
    cached = ('And many of the Jews were come to Martha and Marie, to comfort '
              'them concerning their brother. Martha therefore when she heard '
              'that Jesus was come, went to meet him; but Mary sat at home.')
    call, why = rd.verdict(cached, named, pool, selection_verified=True)
    assert call == 'leave', 'the right verses are cached; only wording differs'
    assert 'Marie/Mary' in why or 'word substitutions' in why


def test_the_gospel_slot_is_reachable_for_a_newly_resolved_citation():
    """A reading is looked for in every slot, not only the first reading."""
    import migrations.rebuild_scripture_text as rb
    slots = dict(rb.READING_SLOTS)
    assert 'gospel_ref' in slots and slots['gospel_ref'] == 'gospel_text'
    assert rb.READING_FIELDS >= {'gospel_text', 'first_reading_text',
                                 'psalm_text', 'second_reading_text'}


def test_matthew_5_cached_english_reading_serves_only_light_passage(scripture_db):
    from types import SimpleNamespace
    from routers.readings_routes import english_reading_fields, reading_locations

    day = SimpleNamespace(first_reading_ref=None, first_reading_text=None,
                          psalm_ref=None, psalm_text=None,
                          second_reading_ref=None, second_reading_text=None,
                          gospel_ref='Matthew 5:14-16',
                          gospel_text='But if the salt leese his virtue, stale text.')
    texts = english_reading_fields(scripture_db, day)
    assert texts[:3] == (None, None, None)
    assert texts[3].startswith('You are the light of the world.')
    assert texts[3].endswith('glorify your Father which is in Heaven.')
    assert 'salt' not in texts[3]
    [location] = reading_locations(scripture_db, day, texts)
    assert location['verse'] == 15
    assert location['scripture_verified']
    assert 'stale' in day.gospel_text


def test_guadalupe_cached_psalm_uses_verified_shared_addresses(scripture_db):
    from types import SimpleNamespace
    from sqlalchemy import text as sql
    from routers.readings_routes import english_reading_fields, reading_locations

    # Synthetic marker text verifies exactly which stored addresses are read,
    # independently of transcription spelling. Roll back the test rows.
    try:
        for verse in (18, 19, 23, 24, 25):
            scripture_db.execute(sql('insert into bible_verses values (:s, :t, 13, :v, :x)'),
                dict(s='judith', t='Judith', v=verse, x=f'Fixture verse {verse}.'))
        day = SimpleNamespace(first_reading_ref=None, first_reading_text=None,
                              psalm_ref='Judith 13:18bcde, 19', psalm_text='Fixture verse 18. Fixture verse 19.',
                              second_reading_ref=None, second_reading_text=None,
                              gospel_ref=None, gospel_text=None)
        texts = english_reading_fields(scripture_db, day)
        assert texts[1] == 'Fixture verse 23. Fixture verse 24. Fixture verse 25.'
        assert day.psalm_text == 'Fixture verse 18. Fixture verse 19.'
        [location] = reading_locations(scripture_db, day, texts)
        assert (location['book_slug'], location['chapter'], location['verse'], location['verse_end']) == ('judith', 13, 23, 25)
        assert location['scripture_verified']
        scripture_db.execute(sql("delete from bible_verses where book_slug='judith' and chapter_num=13 and verse_num=25"))
        assert english_reading_fields(scripture_db, day)[1] == 'This Scripture passage could not be loaded.'
    finally:
        scripture_db.rollback()
