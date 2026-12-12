"""The Spanish edition: its dataset, its numbering, and how it meets ours.

The English tests are in test_scripture_integration.py and are untouched.
Everything here is about the Torres Amat 1883-1884 text and the mapping
layer that translates between its numbering and Commune's shared addresses.
"""
import gzip
import json
import os

import pytest

from scripture import spanish as sp

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET = os.path.join(HERE, 'data', 'torres-amat-1884-es.json.gz')


def _edition_row(dataset=None, checksum=None, seek=1, readings=1):
    """One bible_editions_es row, as spanish_edition_state reads it."""
    return {'dataset': sp.DATASET if dataset is None else dataset,
            'checksum': sp.DATASET_CHECKSUM if checksum is None else checksum,
            'seek_migrated': seek, 'readings_migrated': readings}


@pytest.fixture(scope='module')
def dataset():
    with gzip.open(DATASET, 'rt', encoding='utf-8') as fh:
        return json.load(fh)


@pytest.fixture(scope='module')
def rows(dataset):
    return dataset['rows']


@pytest.fixture(scope='module')
def by_chapter(rows):
    out = {}
    for r in rows:
        out.setdefault((r['book_slug'], r['chapter']), {})[r['verse']] = r['text']
    return out


# --------------------------------------------------------------------------
# The dataset itself.
# --------------------------------------------------------------------------

def test_the_dataset_is_the_whole_canon_and_nothing_else(rows):
    books = {r['book_slug'] for r in rows}
    chapters = {(r['book_slug'], r['chapter']) for r in rows}
    assert len(books) == 73
    assert len(chapters) == 1334
    assert len(rows) == 35807
    # the Vulgate scheme carries these and a Catholic Bible does not use them
    for extra in ('prayer-of-manasses', '3-esdras', '4-esdras',
                  'additional-psalm', 'psalm-151', 'laodiceans'):
        assert extra not in books


def test_no_row_is_empty(rows):
    """Empty structural slots are excluded, not imported blank."""
    assert [r for r in rows if not r['text'].strip()] == []


def test_the_dataset_records_its_own_provenance(dataset):
    src = dataset['source']
    assert src['publisher'] == 'Montaner y Simón, Barcelona'
    assert src['years'] == '1883-1884'
    assert src['transcription_licence'] == 'CC0-1.0'
    assert src['text_licence'] == 'Public domain'
    assert 'SpaTorresAmat1884' in src['module']
    assert 'Versification=Vulg' in src['module']
    assert 'Torres Amat' in src['translator']
    assert 'edition-native' in dataset['numbering'], \
        'the dataset has to say its numbers are the edition\'s, not ours'


RECOVERED = (
    [('job', c) for c in (4, 5, 7, 8, 14, 17, 18, 20, 23, 24, 25, 26, 27, 28, 29)]
    + [('psalms', c) for c in (69, 114, 115, 116, 126, 127, 133, 150)]
    + [('isaie', 12), ('hebrews', 5), ('1-john', 1)]
)


@pytest.mark.parametrize('slug,chapter', RECOVERED)
def test_every_chapter_missing_from_the_old_set_is_here(slug, chapter, by_chapter):
    """The 26 our previous Spanish Bible did not have at all."""
    got = by_chapter.get((slug, chapter))
    assert got, f'{slug} {chapter} is still missing'
    assert all(t.strip() for t in got.values())
    # no minimum verse count: Psalm 116 is the two-verse "Laudate Dominum
    # omnes gentes", and a floor would have failed on a chapter that is
    # genuinely that short
    assert max(got) == len(got), f'{slug} {chapter} has a gap in its verses'


def test_there_are_exactly_twenty_six_of_them():
    assert len(RECOVERED) == 26


def test_the_esther_additions_are_present_and_numbered(by_chapter):
    """Our Esther runs to 16 chapters; the Greek additions are 11 to 16."""
    for ch in range(11, 17):
        got = by_chapter.get(('esther', ch))
        assert got, f'Esther {ch} is missing'
        assert all(t.strip() for t in got.values())
    assert max(by_chapter[('esther', 16)]) == 24
    # and they are chapters of their own, not packed into the end of 10
    assert max(by_chapter[('esther', 10)]) <= 13


def test_the_daniel_additions_are_present_and_numbered(by_chapter):
    """Susanna is chapter 13, Bel and the Dragon 14, and the Song of the
    Three is inside chapter 3, which the Vulgate runs to 100 verses."""
    assert len(by_chapter[('daniel', 3)]) >= 90
    susanna = by_chapter.get(('daniel', 13))
    bel = by_chapter.get(('daniel', 14))
    assert susanna and bel
    # The edition spells it Susanna, in Babylonia, daughter of Helcias.
    # A test written against modern Spanish spelling fails here, which is
    # the point: nothing is normalised on the way in.
    joined = ' '.join(susanna.values())
    assert 'Susanna' in joined and 'Babylonia' in joined
    assert len(susanna) == 65 and len(bel) == 42
    assert max(by_chapter[('daniel', 12)]) <= 13, \
        'and not packed into the end of chapter 12'


@pytest.mark.parametrize('slug,chapter,verses', [
    ('job', 42, 16), ('1-machabees', 1, 67), ('1-machabees', 2, 70),
    ('2-machabees', 14, 46), ('2-john', 1, 13), ('3-john', 1, 14),
])
def test_the_books_that_were_mutilated_are_whole(slug, chapter, verses, by_chapter):
    """1 Maccabees 1 had 30 rows in the old set, with 37 verses packed into
    one of them. Each of these is now one row per verse."""
    got = by_chapter[(slug, chapter)]
    assert max(got) == verses
    assert len(got) == verses


def test_no_row_carries_another_verse_as_inline_text(rows):
    """The old set packed 1,305 verses into 94 rows as literal digits."""
    import re
    inline = re.compile(r'(?:^|\s)(\d{1,3})\.\s+[a-zA-ZáéíóúñÁÉÍÓÚÑ¡¿]')
    bad = [(r['book_slug'], r['chapter'], r['verse'])
           for r in rows
           if [n for n in inline.findall(r['text']) if int(n) > r['verse']]]
    assert bad == [], f'{len(bad)} packed row(s), e.g. {bad[:3]}'


def test_the_wording_is_not_modernised(by_chapter):
    """The edition's own spelling and accents, kept as printed."""
    gen = by_chapter[('genesis', 1)][1]
    assert gen == 'En el principio crió Dios el cielo y la tierra.'
    assert 'crió' in gen and 'creó' not in gen
    joined = ' '.join(by_chapter[('john', 6)].values())
    assert 'Jesus' in joined, 'unaccented Jesus as the edition prints it'


# --------------------------------------------------------------------------
# The mapping layer.
# --------------------------------------------------------------------------

def test_the_mapping_tables_do_not_contradict_themselves():
    assert sp.self_check() == []


def test_the_known_chapter_mappings():
    assert set(sp.CHAPTERS) == {
        ('1-thessalonians', 4), ('2-thessalonians', 2),
        ('ecclesiasticus', 29), ('isaie', 45), ('john', 6), ('psalms', 15),
        ('matthew', 5)}
    for key, entry in sp.CHAPTERS.items():
        assert entry['note'], f'{key} has no note saying what was read'


def test_an_unlisted_chapter_uses_identity_numbering():
    r = sp.to_edition('genesis', 1, [1, 2, 3])
    assert r.pairs == [(1, 1), (1, 2), (1, 3)]
    assert not r.absent and not r.notes
    assert sp.to_shared('genesis', 1, 2) == [2]


@pytest.mark.parametrize('slug,chapter,shared,native', [
    # splits: one of ours is two of theirs
    ('isaie', 45, 23, [(45, 23), (45, 24)]),
    ('john', 6, 51, [(6, 51), (6, 52)]),
    ('psalms', 15, 10, [(15, 10), (15, 11)]),
    # the verses after a split run one ahead
    ('isaie', 45, 25, [(45, 26)]),
    ('john', 6, 71, [(6, 72)]),
    # merges: two of ours are one of theirs
    ('1-thessalonians', 4, 11, [(4, 11)]),
    ('1-thessalonians', 4, 12, [(4, 11)]),
    ('2-thessalonians', 2, 10, [(2, 10)]),
    ('2-thessalonians', 2, 11, [(2, 10)]),
    # and the verses after a merge run one behind
    ('1-thessalonians', 4, 18, [(4, 17)]),
    ('2-thessalonians', 2, 17, [(2, 16)]),
    # Sirach realigns after the absent pair
    ('ecclesiasticus', 29, 18, [(29, 16)]),
    ('ecclesiasticus', 29, 19, [(29, 19)]),
    ('ecclesiasticus', 29, 35, [(29, 35)]),
])
def test_each_identified_numbering_difference(slug, chapter, shared, native):
    assert sp.to_edition(slug, chapter, [shared]).pairs == native


def test_a_range_spanning_a_merge_serves_the_row_once():
    """Our 4:11 and 4:12 are one row. A range over both must not repeat it
    and must not drop it."""
    r = sp.to_edition('1-thessalonians', 4, list(range(11, 19)))
    assert r.pairs == [(4, v) for v in range(11, 18)]
    assert len(r.pairs) == 7, 'eight shared verses, seven rows'
    assert r.pairs.count((4, 11)) == 1

    r = sp.to_edition('2-thessalonians', 2, list(range(10, 18)))
    assert r.pairs == [(2, v) for v in range(10, 17)]
    assert r.pairs.count((2, 10)) == 1


def test_a_range_spanning_a_split_keeps_both_halves_in_order():
    r = sp.to_edition('john', 6, [50, 51, 52])
    assert r.pairs == [(6, 50), (6, 51), (6, 52), (6, 53)]
    r = sp.to_edition('psalms', 15, [9, 10])
    assert r.pairs == [(15, 9), (15, 10), (15, 11)]


def test_the_order_asked_for_is_the_order_returned():
    """A citation may name its verses out of order on purpose."""
    r = sp.to_edition('john', 6, [53, 51, 52])
    assert r.pairs == [(6, 54), (6, 51), (6, 52), (6, 53)]


def test_the_two_verses_this_edition_lacks_are_reported_not_substituted():
    r = sp.to_edition('ecclesiasticus', 29, [16, 17])
    assert r.pairs == []
    assert r.absent == [(29, 16), (29, 17)]
    assert r.unavailable is True
    assert r.partial is False
    assert r.notice('es') == ('Este pasaje no está incluido en esta edición '
                              'de la Biblia.')
    assert r.notice('en')


def test_a_partly_available_range_is_distinguished_from_an_absent_one():
    r = sp.to_edition('ecclesiasticus', 29, [15, 16, 17, 18, 19])
    assert r.partial is True
    assert r.unavailable is False
    assert r.pairs == [(29, 15), (29, 16), (29, 19)]
    assert r.absent == [(29, 16), (29, 17)]
    assert r.notice('es')

    whole = sp.to_edition('ecclesiasticus', 29, [19, 20])
    assert whole.partial is False and whole.unavailable is False
    assert whole.notice('es') == ''


@pytest.mark.parametrize('slug,chapter,native,shared', [
    ('1-thessalonians', 4, 11, [11, 12]),
    ('2-thessalonians', 2, 10, [10, 11]),
    ('isaie', 45, 23, [23]),
    ('isaie', 45, 24, [23]),
    ('john', 6, 51, [51]),
    ('john', 6, 52, [51]),
    ('psalms', 15, 10, [10]),
    ('psalms', 15, 11, [10]),
    ('ecclesiasticus', 29, 16, [18]),
])
def test_the_reverse_direction(slug, chapter, native, shared):
    """Language switching and reading a saved verse back both go this way."""
    assert sp.to_shared(slug, chapter, native) == shared


def test_a_round_trip_through_both_directions_lands_where_it_started():
    for (slug, chapter), entry in sp.CHAPTERS.items():
        for shared, target in entry['map'].items():
            if target is sp.ABSENT:
                continue
            for _c, nv in sp.to_edition(slug, chapter, [shared]).pairs:
                assert shared in sp.to_shared(slug, chapter, nv), \
                    f'{slug} {chapter}: {shared} -> {nv} does not come back'


def test_psalm_numbers_are_never_shifted():
    """The English layer converts a modern psalm number to ours. This
    edition is already in our numbering, so applying that here would move
    every psalm from 10 onwards."""
    for ch in (3, 9, 10, 22, 23, 50, 113, 114, 117, 150):
        r = sp.to_edition('psalms', ch, [1, 2])
        assert r.pairs == [(ch, 1), (ch, 2)], f'psalm {ch} was moved'
    # 15 is the one psalm that differs, and it differs by a split, not a shift
    assert sp.to_edition('psalms', 15, [1]).pairs == [(15, 1)]
    assert sp.to_edition('psalms', 15, [10]).pairs == [(15, 10), (15, 11)]


def test_navigation_counts_in_shared_verses():
    """The reader's verse list is shared addresses, so a split chapter must
    not offer a verse 11 of Psalm 15 and a merged one must still offer its
    last verse."""
    assert sp.shared_chapter_length('psalms', 15, 11) == 10
    assert sp.shared_chapter_length('john', 6, 72) == 71
    assert sp.shared_chapter_length('isaie', 45, 26) == 25
    assert sp.shared_chapter_length('1-thessalonians', 4, 17) == 18
    assert sp.shared_chapter_length('2-thessalonians', 2, 16) == 17
    assert sp.shared_chapter_length('psalms', 23, 10) == 10


def test_the_edition_records_its_source():
    for key in ('translator', 'publisher', 'years', 'transcription',
                'transcription_licence', 'text_licence', 'module', 'scans'):
        assert sp.EDITION[key]
    assert 'Montaner y Simón' in sp.EDITION['publisher']
    assert sp.EDITION['transcription_licence'] == 'CC0-1.0'


def test_this_layer_borrows_nothing_from_the_english_one():
    import inspect
    src = inspect.getsource(sp)
    for leak in ('seek_psalm', 'NABRE', 'nabre', 'PSALM_TABLES',
                 'to_douay', 'psalm_table'):
        assert leak not in src, f'{leak} has no business in the Spanish layer'


# --------------------------------------------------------------------------
# The dataset and the mapping have to agree with each other.
# --------------------------------------------------------------------------

def test_every_native_verse_the_mapping_names_exists_in_the_dataset(by_chapter):
    for (slug, chapter), entry in sp.CHAPTERS.items():
        have = by_chapter[(slug, chapter)]
        for shared, target in entry['map'].items():
            if target is sp.ABSENT:
                continue
            for nv in target:
                assert nv in have and have[nv].strip(), \
                    f'{slug} {chapter}: native {nv} is not in the dataset'


def test_the_split_halves_read_as_the_two_halves_they_are(by_chapter):
    """Not just that both rows exist, but that they are the right rows."""
    isa = by_chapter[('isaie', 45)]
    assert isa[23].startswith('Jurado he por mí mismo')
    assert isa[24].startswith('Es á saber')
    joh = by_chapter[('john', 6)]
    assert joh[51] == 'Yo soy el pan vivo, que he descendido del cielo.'
    assert joh[52].startswith('Quien comiere de este pan')
    psa = by_chapter[('psalms', 15)]
    # "corrupcion", unaccented, as the edition prints it
    assert psa[10].endswith('experimente la corrupcion.')
    assert psa[11].startswith('Hicísteme conocer las sendas de la vida')


def test_the_merged_rows_carry_both_of_our_verses(by_chapter):
    one = by_chapter[('1-thessalonians', 4)][11]
    assert 'conforme os tenemos ordenado' in one          # our 4:11
    assert 'no codicieis cosa alguna de nadie' in one     # our 4:12
    two = by_chapter[('2-thessalonians', 2)][10]
    assert 'por no haber recibido y amado la verdad' in two   # our 2:10
    assert 'el artificio del error' in two                    # our 2:11


def test_sirach_29_really_does_lack_those_two_verses(by_chapter):
    """Before reporting a passage unavailable, be sure it is unavailable."""
    chapter = by_chapter[('ecclesiasticus', 29)]
    joined = ' '.join(chapter.values()).lower()
    # our 29:16 is the purse and the apple of the eye, 29:17 the reward
    # rendered upon their heads. Neither is anywhere in their chapter.
    for absent_words in ('bolsa', 'pupila', 'niña del ojo', 'recompensa sobre'):
        assert absent_words not in joined
    assert chapter[16].startswith('Peleará contra tu enemigo')   # our 29:18
    assert 17 not in chapter and 18 not in chapter, \
        'their 29:17 and 29:18 are empty slots and must not be imported'


# --------------------------------------------------------------------------
# The migration: validate, roll back whole, and survive a second run.
# --------------------------------------------------------------------------

_NO_EDITION_TABLE = object()
_NO_EDITION_ROW = object()


class _Keys:
    """A result that only has to answer .keys(), like a zero-row select."""

    def __init__(self, cols):
        self._cols = cols

    def keys(self):
        return self._cols


class FakeDB:
    """Enough of a session for the importer and the read paths.

    `verses_es` is keyed (slug, chapter, verse). The English tables are
    read-only here, which is itself the point: nothing in this file writes
    to them.
    """

    def __init__(self, en_chapters=None, verses_es=None, fail_on_insert=False,
                 edition=sp.DATASET, checksum=sp.DATASET_CHECKSUM,
                 migrated=None, marker_columns=None):
        self.en = en_chapters or {}
        self.verses_es = dict(verses_es or {})
        self._snapshot = dict(self.verses_es)
        self.fail_on_insert = fail_on_insert
        self.commits = 0
        self.rollbacks = 0
        self.english_writes = 0
        # What bible_editions_es reports. The default is the dataset this
        # resolver maps, with the approved checksum and both surfaces'
        # replacement migrations recorded as done, so the ordinary tests
        # exercise the serving path. The deployment tests override them.
        self.edition = edition
        self.checksum = checksum
        self.migrated = dict(seek=1, readings=1) if migrated is None \
            else dict(migrated)
        self.edition_rows = []
        # Which of the two flag columns bible_editions_es already has, so
        # the importer's column check can be exercised both ways.
        self.marker_columns = ('seek', 'readings') if marker_columns is None \
            else tuple(marker_columns)
        # Every statement, with COMMIT and ROLLBACK in place, so a test can
        # see which transaction a statement landed in.
        self.log = []

    def execute(self, stmt, params=None):
        q = ' '.join(str(stmt).lower().split())
        self.log.append(q[:48])
        if 'select * from bible_editions_es where 1 = 0' in q:
            # How the importer reads the marker table's columns: a
            # statement that succeeds, rather than one meant to fail.
            cols = ['dataset', 'verses', 'checksum', 'applied_at']
            cols += [f'{s}_migrated' for s in self.marker_columns]
            return _Keys(cols)
        if 'from bible_editions_es' in q:
            if self.edition is _NO_EDITION_TABLE:
                raise RuntimeError('no such table: bible_editions_es')
            if self.edition is _NO_EDITION_ROW:
                return _R(None, [])
            return _R(None, [{
                'dataset': self.edition,
                'checksum': self.checksum,
                'seek_migrated': self.migrated.get('seek', 0),
                'readings_migrated': self.migrated.get('readings', 0),
            }])
        if 'into bible_editions_es' in q:
            self.edition_rows.append(dict(params or {}))
            self.edition = (params or {}).get('d')
            self.checksum = (params or {}).get('k')
            self.migrated = dict(seek=0, readings=0)
            return _R(None)
        if q.startswith('update bible_editions_es'):
            for s in ('seek', 'readings'):
                if f'{s}_migrated' in q:
                    self.migrated[s] = 1
            return _R(None)
        if q.startswith('alter table bible_editions_es'):
            return _R(None)
        if q.startswith('delete from bible_editions_es'):
            self.edition_rows.clear()
            return _R(None)
        if 'bible_verses' in q and 'bible_verses_es' not in q and (
                'update' in q or 'delete' in q or 'insert' in q):
            self.english_writes += 1
            raise AssertionError('the English Bible must not be written')
        if q.startswith('delete from bible_verses_es'):
            self.verses_es.clear()
            return _R(None)
        if q.startswith('insert into bible_verses_es'):
            if self.fail_on_insert:
                raise RuntimeError('simulated failure part way through')
            for p in (params or []):
                self.verses_es[(p['s'], p['c'], p['v'])] = p['t']
            return _R(None)
        if 'count(*) from bible_verses_es' in q:
            return _R(len(self.verses_es))
        if 'count(distinct book_slug) from bible_verses_es' in q:
            return _R(len({k[0] for k in self.verses_es}))
        if 'book_slug, chapter_num from bible_verses_es' in q:
            return _R(len({(k[0], k[1]) for k in self.verses_es}))
        if 'select text from bible_verses_es' in q:
            p = params or {}
            return _R(self.verses_es.get((p.get('s'), p.get('c'), p.get('v'))))
        if 'verse_num, text from bible_verses_es' in q:
            # What the Bible reader asks for: a whole chapter at once. There
            # was no handler for this, so it came back empty and the reader
            # tests were passing against an unserved chapter rather than a
            # served one.
            p = params or {}
            return _R(None, [
                {'verse_num': v, 'text': txt}
                for (s, c, v), txt in sorted(self.verses_es.items(),
                                             key=lambda kv: kv[0][2])
                if s == p.get('book') and c == p.get('chapter') and v > 0])
        if 'distinct book_slug from bible_verses' in q:
            return _R(None, [(s,) for s in {k[0] for k in self.en}])
        if 'book_slug, chapter_num from bible_verses' in q:
            return _R(None, sorted(self.en))
        if 'from saved_verses' in q:
            return _R(2)
        if 'from reading_progress' in q:
            return _R(1)
        return _R(None, [])

    def commit(self):
        self.commits += 1
        self.log.append('COMMIT')
        self._snapshot = dict(self.verses_es)

    def rollback(self):
        self.rollbacks += 1
        self.log.append('ROLLBACK')
        self.verses_es = dict(self._snapshot)

    def close(self):
        pass


class _R:
    def __init__(self, scalar, rows=None):
        self._scalar = scalar
        self._rows = rows if rows is not None else []

    def scalar(self):
        return self._scalar

    def all(self):
        return self._rows

    def mappings(self):
        return self

    def first(self):
        return self._rows[0] if self._rows else None

    def __iter__(self):
        return iter(self._rows)


@pytest.fixture()
def importer(monkeypatch, rows):
    import migrations.import_spanish_bible as imp
    en = {(r['book_slug'], r['chapter']) for r in rows}
    db = FakeDB(en_chapters={k: None for k in en},
                verses_es={('genesis', 1, 1): 'vieja'})
    monkeypatch.setattr(imp, 'SessionLocal', lambda: db)
    return imp, db


def test_the_migration_is_a_dry_run_by_default(importer, capsys):
    imp, db = importer
    assert imp.main([]) == 0
    assert db.commits == 0
    assert db.verses_es == {('genesis', 1, 1): 'vieja'}, 'nothing written'
    out = capsys.readouterr().out
    assert 'Nothing was written' in out
    assert 'every check passed' in out
    assert '35807 verse(s) would replace' in out


def test_the_migration_writes_only_with_apply_and_is_idempotent(importer, capsys):
    imp, db = importer
    assert imp.main(['--apply']) == 0
    # Two commits, deliberately: the tables are created and any missing
    # marker column added in their own committed step, then the data moves
    # in one transaction of its own. They were one, with the column check
    # done by running an `alter table` and catching the failure -- which on
    # Postgres aborted the transaction and rolled the `create table`
    # statements back with it, so every first import failed. SQLite hid it.
    assert db.commits == 2
    assert len(db.verses_es) == 35807
    assert db.english_writes == 0

    first = dict(db.verses_es)
    assert imp.main(['--apply']) == 0
    assert db.verses_es == first, 'a second run leaves the same rows'
    assert db.commits == 4, 'two per run: the tables, then the data'
    assert 'Re-running this is safe' in capsys.readouterr().out


@pytest.mark.parametrize('break_it,expected', [
    (lambda rs: rs[:-5], '35802 verses, expected 35807'),
    (lambda rs: rs + [{'book_slug': 'laodiceans', 'chapter': 1, 'verse': 1,
                       'text': 'x'}], '74 books, expected 73'),
    (lambda rs: rs + [{'book_slug': 'genesis', 'chapter': 1, 'verse': 1,
                       'text': ''}], 'have no text'),
    (lambda rs: rs + [{'book_slug': 'nehemias', 'chapter': 1, 'verse': 1,
                       'text': 'x'}], 'book identifier(s) we do not use'),
])
def test_a_dataset_that_fails_validation_writes_nothing(
        break_it, expected, monkeypatch, rows, tmp_path, capsys):
    import gzip
    import json
    import migrations.import_spanish_bible as imp
    bad = {'rows': break_it(list(rows)), 'source': {}, 'numbering': 'native'}
    p = tmp_path / 'bad.json.gz'
    with gzip.open(p, 'wt', encoding='utf-8') as fh:
        json.dump(bad, fh)
    en = {(r['book_slug'], r['chapter']): None for r in rows}
    db = FakeDB(en_chapters=en, verses_es={('genesis', 1, 1): 'vieja'})
    monkeypatch.setattr(imp, 'SessionLocal', lambda: db)

    assert imp.main(['--dataset', str(p), '--apply']) == 1
    assert db.commits == 0
    assert db.verses_es == {('genesis', 1, 1): 'vieja'}, 'the old text stands'
    out = capsys.readouterr().out
    assert 'FAILED' in out and expected in out
    assert 'Nothing was written' in out


def test_a_failure_part_way_through_rolls_the_whole_thing_back(
        monkeypatch, rows, capsys):
    """The delete and the insert are one transaction or the table is left
    half replaced, which is worse than either state."""
    import migrations.import_spanish_bible as imp
    en = {(r['book_slug'], r['chapter']): None for r in rows}
    before = {('genesis', 1, 1): 'vieja', ('john', 6, 51): 'vieja tambien'}
    db = FakeDB(en_chapters=en, verses_es=before, fail_on_insert=True)
    monkeypatch.setattr(imp, 'SessionLocal', lambda: db)

    assert imp.main(['--apply']) == 1
    # The table-creation step commits on its own, by design; what must not
    # be committed is the data, and the rows are the proof.
    assert db.rollbacks == 1
    assert db.verses_es == before, 'the previous Spanish text is intact'
    assert db.edition_rows == [], 'and no marker names a dataset that is not there'
    out = capsys.readouterr().out
    assert 'ROLLED BACK' in out
    assert 'exactly as it was' in out


def test_the_migration_refuses_a_broken_mapping_table(importer, monkeypatch, capsys):
    """If the tables contradict themselves, nothing is imported against them."""
    imp, db = importer
    monkeypatch.setattr(imp.sp, 'self_check', lambda: ['psalms 15 is nonsense'])
    assert imp.main(['--apply']) == 1
    assert db.commits == 0
    assert 'contradict themselves' in capsys.readouterr().out


def test_the_migration_names_what_depends_on_the_table(importer, capsys):
    imp, _db = importer
    imp.main([])
    out = capsys.readouterr().out
    assert 'saved verses: 2' in out
    assert 'reading progress: 1' in out
    assert 'shared' in out and 'none of them point into this table' in out


# --------------------------------------------------------------------------
# Reading Spanish through the service layer: Seek, readings, and switching.
# --------------------------------------------------------------------------

@pytest.fixture()
def es_db(rows):
    """A database holding real Spanish text for the test chapters."""
    keep = {('ecclesiasticus', 29), ('isaie', 45), ('john', 6), ('psalms', 15),
            ('1-thessalonians', 4), ('2-thessalonians', 2), ('psalms', 22),
            ('matthew', 5)}
    return FakeDB(verses_es={(r['book_slug'], r['chapter'], r['verse']): r['text']
                             for r in rows
                             if (r['book_slug'], r['chapter']) in keep})


def test_a_split_verse_reads_as_both_halves_joined(es_db):
    from services import spanish_segments
    from scripture import spanish as _sp
    rows_, absent, _notes = spanish_segments('john', [(6, [(51, 51)])])
    assert rows_ == [(6, 51), (6, 52)] and not absent
    text = ' '.join(es_db.execute(
        'select text from bible_verses_es',
        {'s': 'john', 'c': c, 'v': v}).scalar() for c, v in rows_)
    assert text.startswith('Yo soy el pan vivo')
    assert 'Quien comiere de este pan' in text
    assert _sp.to_shared('john', 6, 52) == [51]


def test_a_merged_verse_is_not_served_twice(es_db):
    from services import spanish_segments
    rows_, absent, _n = spanish_segments('1-thessalonians', [(4, [(11, 12)])])
    assert rows_ == [(4, 11)], 'two shared verses, one row, once'
    assert not absent


def test_an_unavailable_passage_returns_the_notice_not_another_verse(es_db):
    from services import spanish_segments
    rows_, absent, _n = spanish_segments('ecclesiasticus', [(29, [(16, 17)])])
    assert rows_ == []
    assert absent == [(29, 16), (29, 17)]
    # nothing was substituted from the neighbours
    assert (29, 15) not in rows_ and (29, 18) not in rows_


def test_a_partial_range_serves_what_is_there_and_says_what_is_not(es_db):
    from services import spanish_segments
    rows_, absent, _n = spanish_segments('ecclesiasticus', [(29, [(15, 19)])])
    assert rows_ == [(29, 15), (29, 16), (29, 19)]
    assert absent == [(29, 16), (29, 17)]


def _reading_row(ref='Sirach 29:16-17', english='English must not be served',
                 es=None):
    class Row:
        first_reading_ref = ref
        first_reading_text = english
        first_reading_text_es = es
        psalm_ref = gospel_ref = second_reading_ref = None
        psalm_text = gospel_text = second_reading_text = ''
        psalm_text_es = gospel_text_es = second_reading_text_es = None
    return Row()


def _resolves_to(monkeypatch, text='', absent=(), missing=(), notes=()):
    """Patch the resolver, not the decision.

    These tests go through the real spanish_scripture, because the decision
    about what a Spanish reader sees is the thing under test. Patching the
    decision itself would leave it untested."""
    import services
    monkeypatch.setattr(services, 'spanish_reading_text',
                        lambda db, ref, source='daily_readings':
                        (text, list(absent), list(missing), list(notes)))


def test_the_readings_path_reports_absence_instead_of_falling_back(monkeypatch):
    """A Spanish reading that this edition lacks must not come back in
    English under a Spanish heading."""
    import routers.readings_routes as rr
    _resolves_to(monkeypatch, absent=[(29, 16), (29, 17)])
    row = _reading_row()
    out = rr.spanish_reading_fields(FakeDB(), row)
    assert out[0] == sp.UNAVAILABLE_ES
    assert 'English' not in out[0]
    assert row.first_reading_text_es == sp.UNAVAILABLE_ES, 'and it caches'


def test_a_partial_reading_is_marked_rather_than_passed_off_as_whole(monkeypatch):
    import routers.readings_routes as rr
    _resolves_to(monkeypatch, text='Mete la limosna', absent=[(29, 17)])
    out = rr.spanish_reading_fields(FakeDB(), _reading_row('Sirach 29:15-19'))
    assert out[0].startswith('Mete la limosna')
    assert sp.UNAVAILABLE_ES in out[0]


def test_a_seek_citation_reaches_the_right_spanish_verses(es_db, monkeypatch):
    """Seek citations are in our own verse numbers with modern psalm
    chapters, so they convert to a shared address first and only then into
    this edition's numbering. Two conversions, in that order, and the
    Spanish layer never sees the modern psalm number."""
    import migrations.spanish_seek_report as rep
    monkeypatch.setattr(rep, 'SessionLocal', lambda: es_db)
    text, used, absent, missing, _notes = rep.spanish_for(es_db, 'Psalm 16:10')
    assert missing == [], 'the rows are in the table'
    assert used == ['psalms 15:10', 'psalms 15:11'], \
        'modern psalm 16 is our 15, and their 15:10 is split in two'
    assert absent == []
    assert text.startswith('Porque yo sé que no has de abandonar')

    text, used, absent, missing, _n = rep.spanish_for(es_db, 'Sirach 29:16-17')
    assert text == '' and absent == [(29, 16), (29, 17)] and missing == []

    text, used, absent, missing, _n = rep.spanish_for(es_db, 'Sirach 29:18')
    assert used == ['ecclesiasticus 29:16'] and missing == []


def test_switching_language_on_an_open_passage_lands_on_the_same_words(es_db):
    """A reader on Psalm 16:10 in English switches to Spanish and back."""
    from scripture import spanish as _sp
    shared = ('psalms', 15, 10)
    native = _sp.to_edition(*shared[:2], [shared[2]]).pairs
    assert native == [(15, 10), (15, 11)]
    back = {v for _c, nv in native for v in _sp.to_shared('psalms', 15, nv)}
    assert back == {10}, 'and back to the one verse it started on'

    # the merge direction: both of our verses land on one row, and that row
    # answers both, so switching does not silently move the reader
    native = _sp.to_edition('1-thessalonians', 4, [12]).pairs
    assert native == [(4, 11)]
    assert _sp.to_shared('1-thessalonians', 4, 11) == [11, 12]


def test_a_saved_verse_survives_the_replacement(es_db):
    """Saved verses are stored at shared addresses, so the Spanish text
    changing underneath them cannot move them."""
    from scripture import spanish as _sp
    for slug, chapter, verse in (('psalms', 15, 10), ('john', 6, 51),
                                 ('1-thessalonians', 4, 12),
                                 ('psalms', 22, 1)):
        res = _sp.to_edition(slug, chapter, [verse])
        assert res.pairs, f'{slug} {chapter}:{verse} has no Spanish row'
        for c, v in res.pairs:
            assert es_db.execute('select text from bible_verses_es',
                                 {'s': slug, 'c': c, 'v': v}).scalar()
        assert verse in {x for _c, nv in res.pairs
                         for x in _sp.to_shared(slug, chapter, nv)}


def test_reading_progress_points_at_a_chapter_that_still_exists(rows):
    """Progress is a chapter, and all 1,334 are present, including the 26
    the old set lacked."""
    chapters = {(r['book_slug'], r['chapter']) for r in rows}
    for slug, chapter in RECOVERED + [('ecclesiasticus', 29), ('psalms', 15)]:
        assert (slug, chapter) in chapters


def test_the_spanish_reader_serves_shared_addresses(es_db, monkeypatch):
    """The route's verse numbers are what the reader navigates and saves,
    so they are shared addresses even though the table holds native ones."""
    import routers.bible_routes as br

    def fake_execute(stmt, params=None):
        q = str(stmt).lower()
        if 'bible_editions_es' in q:
            return _R(None, [_edition_row()])
        if 'bible_verses_es' in q:
            p = params or {}
            got = [{'verse_num': v, 'text': t}
                   for (s, c, v), t in sorted(es_db.verses_es.items())
                   if s == p['book'] and c == p['chapter']]
            return _R(None, got)
        return _R(None, [])

    db = type('D', (), {'execute': staticmethod(fake_execute)})()
    out = br.get_chapter(book='psalms', chapter=15, lang='es', db=db)
    assert out['verse_count'] == 10, 'ten shared verses, eleven native rows'
    last = out['verses'][-1]
    assert last['verse'] == 10
    assert 'corrupcion' in last['text'] and 'Hicísteme' in last['text']


# --------------------------------------------------------------------------
# The defects found in review. One test per defect, written against the
# behaviour that was wrong rather than around it.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('slug,chapter,native_max,shared_last', [
    ('ecclesiasticus', 29, 35, 35),   # returned 18, dropping verses 19-35
    ('psalms', 15, 11, 10),
    ('john', 6, 72, 71),
    ('isaie', 45, 26, 25),
    ('1-thessalonians', 4, 17, 18),
    ('2-thessalonians', 2, 16, 17),
    ('psalms', 23, 10, 10),
])
def test_a_chapter_ends_where_the_chapter_ends(slug, chapter, native_max,
                                               shared_last):
    """Sirach 29's table covers 16 to 18 and the chapter runs to 35.

    Taking the highest verse the table named gave 18, so the reader would
    have shown 18 verses of a 35-verse chapter and dropped 19 to 35 even
    though the dataset has every one of them. Each entry states its own
    last shared verse now.
    """
    assert sp.shared_chapter_length(slug, chapter, native_max) == shared_last


def test_every_entry_states_where_its_chapter_ends():
    for key, entry in sp.CHAPTERS.items():
        assert entry.get('shared_last'), f'{key} does not say where it ends'
        assert max(entry['map']) <= entry['shared_last'], key
    assert sp.self_check() == []


@pytest.mark.parametrize('slug,chapter,shared_last,blocks', [
    ('ecclesiasticus', 29, 35, 35),
    ('psalms', 15, 10, 10),
    ('john', 6, 71, 71),
    ('isaie', 45, 25, 25),
    ('1-thessalonians', 4, 18, 17),
    ('2-thessalonians', 2, 17, 16),
    ('matthew', 5, 48, 47),
])
def test_the_whole_reader_output_of_every_affected_chapter(
        slug, chapter, shared_last, blocks, by_chapter):
    native = by_chapter[(slug, chapter)]
    out = sp.chapter_blocks(slug, chapter, native)
    assert len(out) == blocks

    # every shared address from 1 to the end appears exactly once
    shared = [s for b in out for s in b['shared_verses']]
    assert shared == list(range(1, shared_last + 1)), \
        f'{slug} {chapter}: shared addresses are {shared[:5]}...{shared[-3:]}'

    # no block repeats another's text, which is what a merged row did
    import collections as _c
    bodies = [b['text'] for b in out if not b.get('unavailable')]
    repeats = [t for t, n in _c.Counter(bodies).items() if n > 1]
    assert repeats == [], f'{slug} {chapter}: {len(repeats)} repeated block(s)'

    # every native row with text is shown exactly once
    shown = [nv for b in out for nv in b['native_verses']]
    assert sorted(shown) == sorted(v for v, x in native.items() if x.strip())
    assert len(shown) == len(set(shown))


def test_a_merged_native_verse_is_shown_once_and_reachable_from_either_half(
        by_chapter):
    """get_chapter resolved each shared verse on its own, so our 4:11 and
    4:12 both produced a block and the same Spanish sentence appeared
    twice."""
    out = sp.chapter_blocks('1-thessalonians', 4,
                            by_chapter[('1-thessalonians', 4)])
    merged = [b for b in out if len(b['shared_verses']) > 1]
    assert len(merged) == 1
    block = merged[0]
    assert block['shared_verses'] == [11, 12], 'navigable from either address'
    assert block['native_verses'] == [11]
    assert block['native_label'] == '11'
    assert 'conforme os tenemos ordenado' in block['text']
    assert 'no codicieis cosa alguna de nadie' in block['text']
    assert sum(1 for b in out if b['text'] == block['text']) == 1


def test_the_reader_shows_the_edition_s_own_verse_numbers(by_chapter):
    """A split is labelled with the native range it came from, so the
    Spanish reader is not presenting our numbering as the edition's."""
    out = sp.chapter_blocks('psalms', 15, by_chapter[('psalms', 15)])
    last = out[-1]
    assert last['verse'] == 10, 'shared address, for navigation and saving'
    assert last['native_verses'] == [10, 11]
    assert last['native_label'] == '10-11', 'the edition prints these as two'
    assert all(b['native_label'] for b in out if not b.get('unavailable'))


def test_the_unavailable_verses_still_occupy_their_shared_addresses(by_chapter):
    out = sp.chapter_blocks('ecclesiasticus', 29,
                            by_chapter[('ecclesiasticus', 29)])
    gone = [b for b in out if b.get('unavailable')]
    assert [b['verse'] for b in gone] == [16, 17]
    assert all(b['text'] == sp.UNAVAILABLE_ES for b in gone)
    assert all(b['native_verses'] == [] for b in gone)
    # and the chapter still runs to 35
    assert out[-1]['verse'] == 35


def test_a_database_gap_is_not_reported_as_an_edition_omission():
    """The two were one list, so a broken import would have shown the
    reader a notice saying an 1884 printing omits a verse it does not."""
    import services

    class DB:
        """Answers the edition marker and holds no verses."""
        def execute(self, stmt, *_a, **_k):
            if 'bible_editions_es' in str(stmt).lower():
                return _R(None, [_edition_row()])
            return _R(None, [])

    text, absent, missing, notes = services.spanish_reading_text(
        DB(), 'John 6:51')
    assert text == ''
    assert absent == [], 'this edition has John 6:51'
    assert missing == [(6, 51), (6, 52)], 'our table does not'
    assert any('import' in n for n in notes)


def test_an_incomplete_import_says_so_and_never_serves_english(monkeypatch):
    """Our table is short of a verse the edition does contain.

    This asserted `out[0] == 'English stands'` when it was written, which
    was the wrong requirement: Spanish mode showing an English sentence
    reads as though the Spanish Bible says it. It is also not an edition
    omission, so it must not get the edition notice either. It gets the
    load failure, and nothing is cached, so an import fixes it with no row
    to clear."""
    import routers.readings_routes as rr
    _resolves_to(monkeypatch, missing=[(6, 51)], notes=['not imported'])
    row = _reading_row('John 6:51', english='English must not be served')
    out = rr.spanish_reading_fields(FakeDB(), row)
    assert out[0] == sp.FAILED_ES
    assert 'English' not in out[0]
    assert sp.UNAVAILABLE_ES not in out[0], 'our gap is not the book\'s'
    assert row.first_reading_text_es is None, 'and nothing was cached'


def test_a_mixed_gap_and_omission_is_a_failure_not_a_partial_reading(
        monkeypatch):
    """Some rows missing from our table, some verses genuinely absent.

    The text built from that is short for two unrelated reasons and only one
    of them is true of the printed book, so it is never cached as a valid
    partial reading."""
    import routers.readings_routes as rr
    _resolves_to(monkeypatch, text='Mete la limosna', absent=[(29, 17)],
                 missing=[(29, 15)], notes=['not imported'])
    row = _reading_row('Sirach 29:15-19')
    out = rr.spanish_reading_fields(FakeDB(), row)
    assert out[0] == sp.FAILED_ES
    assert 'Mete la limosna' not in out[0]
    assert row.first_reading_text_es is None


def test_a_slot_with_no_scheduled_reading_renders_nothing(monkeypatch):
    """Not every day has a second reading. Nothing was asked for, so
    nothing is said: no notice, no failure line, and no English."""
    import routers.readings_routes as rr
    _resolves_to(monkeypatch, text='should not be reached')
    row = _reading_row(ref=None, english='English must not be served')
    out = rr.spanish_reading_fields(FakeDB(), row)
    assert out[0] == ''
    assert out[1] == out[2] == out[3] == ''
    assert sp.UNAVAILABLE_ES not in out[0], \
        'our missing data must not be described as the edition omitting it'


@pytest.mark.parametrize('ref,resolves', [
    ('Sirach 29:16-17', True),       # resolves, edition lacks it
    ('Zorbulon 4:2', False),         # no such book
    ('', False),                     # nothing asked for
])
def test_no_resolution_failure_path_falls_back_to_spanish_nonsense(
        ref, resolves, monkeypatch):
    """Every way this can fail, not only the one known absent passage."""
    import services

    class DB:
        """Answers the edition marker and holds no verses."""
        def execute(self, stmt, *_a, **_k):
            if 'bible_editions_es' in str(stmt).lower():
                return _R(None, [_edition_row()])
            return _R(None, [])

    text, absent, missing, notes = services.spanish_reading_text(DB(), ref)
    assert text == ''
    if not resolves:
        assert absent == [] and missing == []
        if ref:
            assert notes and 'could not be resolved' in notes[0]
    else:
        assert absent


def test_an_unresolvable_citation_says_so_and_never_serves_english(monkeypatch):
    """Also asserted 'English stands' when written. Same correction: a
    citation our resolver cannot read is our fault, so it says it could not
    be loaded and is not cached."""
    import routers.readings_routes as rr
    _resolves_to(monkeypatch, notes=['could not be resolved'])
    row = _reading_row('Zorbulon 4:2', english='English must not be served')
    out = rr.spanish_reading_fields(FakeDB(), row)
    assert out[0] == sp.FAILED_ES
    assert 'English' not in out[0]
    assert row.first_reading_text_es is None
    assert sp.UNAVAILABLE_ES not in out[0]


# --------------------------------------------------------------------------
# The migration safeguards.
# --------------------------------------------------------------------------

def test_the_import_enforces_the_approved_checksum(importer, monkeypatch,
                                                   capsys):
    """Counts cannot tell one transcription from another."""
    imp, db = importer
    monkeypatch.setattr(imp, 'APPROVED_SHA256', 'deadbeef' * 8)
    assert imp.main(['--apply']) == 1
    assert db.commits == 0
    out = capsys.readouterr().out
    assert 'not the transcription that was audited' in out
    assert '--accept-checksum' in out


def test_the_checksum_can_be_overridden_only_on_purpose(importer, capsys):
    imp, _db = importer
    import gzip
    import json
    with gzip.open(imp.DEFAULT_DATASET, 'rt', encoding='utf-8') as fh:
        rows = json.load(fh)['rows']
    assert imp.main(['--accept-checksum', imp.digest_of(rows), '--apply']) == 0
    out = capsys.readouterr().out
    assert 'ACCEPTING a dataset other than the approved one' in out


def test_the_import_validates_addresses_not_only_counts(monkeypatch, rows,
                                                        tmp_path, capsys):
    """The right number of rows carrying the wrong addresses passes every
    count check and breaks every citation."""
    import gzip
    import json
    import migrations.import_spanish_bible as imp

    broken = [dict(r) for r in rows]
    # same count, same books, same chapters: one verse renumbered off the end
    for r in broken:
        if r['book_slug'] == 'genesis' and r['chapter'] == 1 and r['verse'] == 5:
            r['verse'] = 999
    p = tmp_path / 'shifted.json.gz'
    with gzip.open(p, 'wt', encoding='utf-8') as fh:
        json.dump({'rows': broken, 'source': {}, 'numbering': 'native'}, fh)

    en = {(r['book_slug'], r['chapter']): None for r in rows}
    db = FakeDB(en_chapters=en, verses_es={('genesis', 1, 1): 'vieja'})
    monkeypatch.setattr(imp, 'SessionLocal', lambda: db)
    assert imp.main(['--dataset', str(p), '--accept-checksum',
                     imp.digest_of(broken), '--apply']) == 1
    assert db.commits == 0
    out = capsys.readouterr().out
    assert 'gaps or repeats in their verse numbers' in out
    assert 'genesis 1' in out


def test_sirach_29_s_two_unused_native_slots_are_declared_not_special_cased():
    """The contiguity check would otherwise report the dataset as gappy."""
    entry = sp.CHAPTERS[('ecclesiasticus', 29)]
    assert entry['native_absent'] == (17, 18)
    for key, other in sp.CHAPTERS.items():
        if key != ('ecclesiasticus', 29):
            assert not other.get('native_absent'), key


def _manifest_file(tmp_path, entries):
    from migrations import _manifest
    p = tmp_path / 'm.json'
    _manifest.write(str(p), entries, 'test')
    return str(p)


def test_the_manifest_helper_refuses_what_it_should(tmp_path):
    from migrations import _manifest
    good = [{'key': '1', 'reference': 'John 6:51',
             'expected_current': 'old', 'replacement': 'new'}]
    loaded = _manifest.load(_manifest_file(tmp_path, good))
    assert loaded['1'] == ('old', 'new', 'John 6:51')

    for bad in ([{'key': '1', 'reference': 'John 6:51',
                  'expected_current': 'same', 'replacement': 'same'}],
                [dict(good[0]), dict(good[0])],
                [{'key': '1', 'expected_current': 'o', 'replacement': 'n'}]):
        with pytest.raises(SystemExit):
            _manifest.load(_manifest_file(tmp_path, bad))

    with pytest.raises(SystemExit):
        _manifest.load(str(tmp_path / 'nonexistent.json'))


def test_the_manifest_gate_checks_the_citation_the_text_and_the_replacement():
    from migrations import _manifest
    approved = {'1': ('old', 'new', 'John 6:51')}
    assert _manifest.clear(approved, 1, 'John 6:51', 'old', 'new')[0] is True
    # the citation moved
    assert _manifest.clear(approved, 1, 'John 6:52', 'old', 'new')[0] is False
    # the stored text moved
    assert _manifest.clear(approved, 1, 'John 6:51', 'gone', 'new')[0] is False
    # the row is not on the manifest at all
    assert _manifest.clear(approved, 2, 'John 6:51', 'old', 'new')[0] is False
    # there is no manifest
    assert _manifest.clear(None, 1, 'John 6:51', 'old', 'new')[0] is False
    # and the replacement itself moved, which the first version did not
    # check: it carried the approved text in a variable named _replacement
    # and never compared it, so whatever the run recomputed was written.
    ok, why = _manifest.clear(approved, 1, 'John 6:51', 'old', 'something else')
    assert ok is False
    assert 'replacement' in why


def test_both_spanish_replacements_use_the_same_gate():
    import inspect
    import migrations.replace_spanish_readings as rd
    import migrations.spanish_seek_report as sk
    for mod in (rd, sk):
        src = inspect.getsource(mod)
        assert '_manifest.clear' in src, f'{mod.__name__} has no manifest gate'
        assert 'rowcount != 1' in src, f'{mod.__name__} has no rowcount guard'
        assert 'rollback' in src, f'{mod.__name__} does not roll back'
        assert '--write-manifest' in src


def test_the_readings_replacement_covers_populated_spanish_not_only_empty():
    """The cache only fills an empty slot, so a reading that already has
    Spanish text keeps the old incomplete set's wording forever. That is why
    this migration exists."""
    import inspect
    import migrations.replace_spanish_readings as rd
    src = inspect.getsource(rd.main)
    assert "buckets['would change' if had else 'would fill']" in src
    assert 'select id, date' in src and 'from daily_content' in src
    # it must not skip a row because it already has text
    assert 'and not have' not in src
    assert 'not r[es_col]' not in src


# --------------------------------------------------------------------------
# The manifest gate, behaviourally.
#
# The tests above this point check `clear()` directly, and the two further up
# that read the scripts' source with inspect.getsource only prove a function
# name appears. Neither would notice if the apply path computed its
# replacement, passed the manifest and then wrote something else. These run
# the actual migrations against a real database, tamper with the proposal
# after approval the way a resolver change or a dataset swap would, and
# assert the transaction refuses and the row is untouched.
# --------------------------------------------------------------------------

@pytest.fixture()
def live_db(rows):
    """A real SQLite session with the tables the migrations write to."""
    from sqlalchemy import create_engine, text as _sql
    from sqlalchemy.orm import sessionmaker
    engine = create_engine('sqlite://')
    db = sessionmaker(bind=engine)()
    db.execute(_sql('create table bible_verses_es (book_slug text, '
                    'chapter_num int, verse_num int, text text)'))
    db.execute(_sql('create table bible_editions_es (dataset text, '
                    'verses int, checksum text, '
                    'seek_migrated int not null default 0, '
                    'readings_migrated int not null default 0, '
                    'applied_at timestamp)'))
    db.execute(_sql('create table scripture_passages (id integer primary key, '
                    'category text, reference text, text text, text_es text)'))
    db.execute(_sql(
        'create table daily_content (id integer primary key, date text, '
        'first_reading_ref text, first_reading_text_es text, '
        'psalm_ref text, psalm_text_es text, '
        'second_reading_ref text, second_reading_text_es text, '
        'gospel_ref text, gospel_text_es text)'))
    db.execute(_sql(
        'insert into bible_editions_es (dataset, verses, checksum, '
        "applied_at) values (:d, 0, :k, '2026-01-01')"),
        {'d': sp.DATASET, 'k': sp.DATASET_CHECKSUM})
    keep = {('psalms', 15), ('john', 6), ('ecclesiasticus', 29)}
    db.execute(_sql('insert into bible_verses_es (book_slug, chapter_num, '
                    'verse_num, text) values (:s, :c, :v, :t)'),
               [{'s': r['book_slug'], 'c': r['chapter'], 'v': r['verse'],
                 't': r['text']} for r in rows
                if (r['book_slug'], r['chapter']) in keep])
    db.commit()
    yield db
    db.close()


def _tampered_manifest(tmp_path, path):
    """The approved manifest with every replacement altered by one word.

    This is what a resolver change, a re-import, or an edited dataset looks
    like from the apply's point of view: the citation and the stored text
    are exactly as reviewed, and the text that would be written is not.
    """
    import json
    with open(path) as fh:
        data = json.load(fh)
    for e in data['entries']:
        e['replacement'] = 'TAMPERED ' + e['replacement']
    out = tmp_path / 'tampered.json'
    with open(out, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False)
    return str(out)


def test_a_seek_replacement_altered_after_approval_is_refused(
        live_db, tmp_path, monkeypatch, capsys):
    from sqlalchemy import text as _sql
    import migrations.spanish_seek_report as rep
    live_db.execute(_sql(
        'insert into scripture_passages (id, category, reference, text, '
        "text_es) values (1, 'hope', 'Psalm 16:10', 'English', 'vieja')"))
    live_db.commit()
    monkeypatch.setattr(rep, 'SessionLocal', lambda: live_db)

    manifest = str(tmp_path / 'm.json')
    assert rep.main(['--write-manifest', manifest]) == 0

    # Approved as written: the apply goes through.
    before = live_db.execute(_sql(
        'select text_es from scripture_passages where id=1')).scalar()
    assert before == 'vieja'

    # Approved, then the proposal changed underneath it.
    rc = rep.main(['--approved', _tampered_manifest(tmp_path, manifest),
                   '--apply'])
    assert rc == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'replacement' in out
    assert live_db.execute(_sql(
        'select text_es from scripture_passages where id=1')).scalar() == 'vieja'


def test_a_seek_replacement_matching_its_approval_is_written(
        live_db, tmp_path, monkeypatch):
    """The other half: the refusal above is the gate working, not the gate
    refusing everything."""
    from sqlalchemy import text as _sql
    import migrations.spanish_seek_report as rep
    live_db.execute(_sql(
        'insert into scripture_passages (id, category, reference, text, '
        "text_es) values (1, 'hope', 'Psalm 16:10', 'English', 'vieja')"))
    live_db.commit()
    monkeypatch.setattr(rep, 'SessionLocal', lambda: live_db)
    manifest = str(tmp_path / 'm.json')
    assert rep.main(['--write-manifest', manifest]) == 0
    assert rep.main(['--approved', manifest, '--apply']) == 0
    got = live_db.execute(_sql(
        'select text_es from scripture_passages where id=1')).scalar()
    assert got.startswith('Porque yo sé que no has de abandonar')
    assert live_db.execute(_sql(
        'select text from scripture_passages where id=1')).scalar() == 'English'


def test_a_reading_replacement_altered_after_approval_is_refused(
        live_db, tmp_path, monkeypatch, capsys):
    from sqlalchemy import text as _sql
    import migrations.replace_spanish_readings as rd
    live_db.execute(_sql(
        'insert into daily_content (id, date, first_reading_ref, '
        "first_reading_text_es) values (1, '2026-07-01', 'Psalm 16:10', "
        "'texto viejo')"))
    live_db.commit()
    monkeypatch.setattr(rd, 'SessionLocal', lambda: live_db)

    manifest = str(tmp_path / 'r.json')
    assert rd.main(['--write-manifest', manifest]) == 0
    rc = rd.main(['--approved', _tampered_manifest(tmp_path, manifest),
                  '--apply'])
    assert rc == 1
    assert 'NOTHING WAS WRITTEN' in capsys.readouterr().out
    assert live_db.execute(_sql(
        'select first_reading_text_es from daily_content where id=1'
    )).scalar() == 'texto viejo'


def test_a_reading_replacement_matching_its_approval_is_written(
        live_db, tmp_path, monkeypatch):
    from sqlalchemy import text as _sql
    import migrations.replace_spanish_readings as rd
    live_db.execute(_sql(
        'insert into daily_content (id, date, first_reading_ref, '
        "first_reading_text_es) values (1, '2026-07-01', 'Psalm 16:10', "
        "'texto viejo')"))
    live_db.commit()
    monkeypatch.setattr(rd, 'SessionLocal', lambda: live_db)
    manifest = str(tmp_path / 'r.json')
    assert rd.main(['--write-manifest', manifest]) == 0
    assert rd.main(['--approved', manifest, '--apply']) == 0
    assert live_db.execute(_sql(
        'select first_reading_text_es from daily_content where id=1'
    )).scalar().startswith('Porque yo sé que no has de abandonar')


def test_the_compare_and_swap_uses_the_exact_stored_value(
        live_db, tmp_path, monkeypatch):
    """The guard compares the column against the value the manifest was
    written from, not a stripped copy of it.

    A stored value with surrounding whitespace used to pass `.strip()`
    equality and then fail to match in SQL, which turned a safe refusal into
    a rowcount of 0 and a rollback with a confusing message. Worse, the
    reverse: writing over a row whose exact text was never reviewed.
    """
    from sqlalchemy import text as _sql
    import migrations.replace_spanish_readings as rd
    live_db.execute(_sql(
        'insert into daily_content (id, date, first_reading_ref, '
        "first_reading_text_es) values (1, '2026-07-01', 'Psalm 16:10', "
        "'  texto viejo  ')"))
    live_db.commit()
    monkeypatch.setattr(rd, 'SessionLocal', lambda: live_db)
    manifest = str(tmp_path / 'r.json')
    assert rd.main(['--write-manifest', manifest]) == 0
    assert rd.main(['--approved', manifest, '--apply']) == 0, \
        'the padded value must still be found by the WHERE clause'
    assert live_db.execute(_sql(
        'select first_reading_text_es from daily_content where id=1'
    )).scalar().startswith('Porque yo sé que')


# --------------------------------------------------------------------------
# Deploying the resolver and the dataset separately.
#
# This resolver maps one dataset. The set it replaces numbered the Psalter
# differently and was served through an offset guessed at request time from
# the chapter's highest verse number, which this work deleted on purpose:
# it inferred an alignment from two counts, and it was wrong for this
# edition. But it was doing real work for the old rows, and deleting it
# means this resolver over those rows serves the wrong verse for most of the
# Psalter, in silence, because the two sets' rows are the same shape.
#
# So the rows carry a name and the resolver checks it.
# --------------------------------------------------------------------------

def test_the_resolver_only_accepts_its_own_dataset():
    assert sp.edition_matches(sp.DATASET, sp.DATASET_CHECKSUM)[0] is True
    for other in ('torres-amat-1825', 'torres-amat', None, '', 'whatever'):
        ok, why = sp.edition_matches(other, sp.DATASET_CHECKSUM)
        assert ok is False, other
        assert 'held back' in why


@pytest.mark.parametrize('recorded', ['torres-amat-1825', None,
                                      _NO_EDITION_TABLE, _NO_EDITION_ROW])
def test_a_mismatched_dataset_serves_no_spanish_scripture(recorded):
    """Not the old wrong verses, and not English either."""
    import services
    db = FakeDB(edition=recorded)
    ok, why = services.spanish_edition_ready(db)
    assert ok is False
    text, absent, missing, notes = services.spanish_reading_text(
        db, 'Psalm 16:10')
    assert text == ''
    assert absent == [], 'a mismatch is not an edition omission'
    assert notes and 'held back' in notes[0]
    served, cacheable = services.spanish_scripture(db, 'Psalm 16:10')
    assert served == sp.FAILED_ES
    assert cacheable is False, 'never cached: the import turns it on'


def test_the_bible_reader_serves_a_chapter_when_the_dataset_matches(es_db):
    """The control for the test below: without this, holding Spanish back
    could not be told apart from never serving it."""
    import routers.bible_routes as br
    out = br.get_chapter(book='psalms', chapter=15, lang='es', db=es_db)
    assert out['verse_count'] == 10
    assert out['shared_verse_count'] == 10
    assert out['verses'][-1]['native_label'] == '10-11'
    assert 'unavailable' not in out


@pytest.mark.parametrize('recorded', ['torres-amat-1825', None])
def test_the_bible_reader_holds_spanish_back_on_a_mismatch(recorded, es_db):
    import routers.bible_routes as br
    es_db.edition = recorded
    out = br.get_chapter(book='psalms', chapter=15, lang='es', db=es_db)
    assert out['verses'] == []
    assert out['unavailable'] == sp.FAILED_ES
    assert out['lang'] == 'es'


def test_the_bible_reader_holds_spanish_back_on_a_checksum_mismatch(es_db):
    import routers.bible_routes as br
    es_db.checksum = 'f' * 64
    out = br.get_chapter(book='psalms', chapter=15, lang='es', db=es_db)
    assert out['verses'] == []
    assert out['unavailable'] == sp.FAILED_ES


def test_english_keeps_working_while_spanish_is_held_back():
    """The whole point of a gate rather than a shutdown: a reader in
    English cannot tell that the Spanish dataset is mid-replacement."""
    import routers.bible_routes as br

    def execute(stmt, params=None):
        q = ' '.join(str(stmt).lower().split())
        if 'from bible_editions_es' in q:
            return _R(None, [_edition_row('torres-amat-1825')])  # the old set
        if 'bible_verses_es' in q:
            raise AssertionError('Spanish must not be read on a mismatch')
        if 'from bible_verses' in q:
            return _R(None, [{'verse_num': 1,
                              'text': 'The Lord ruleth me',
                              'book_title': 'Psalms'}])
        return _R(None, [])

    db = type('D', (), {'execute': staticmethod(execute)})()
    out = br.get_chapter(book='psalms', chapter=22, lang='en', db=db)
    assert out['verses'][0] == {'verse': 1, 'text': 'The Lord ruleth me'}
    assert out['verse_count'] == 1
    assert 'unavailable' not in out, 'the English response shape is unchanged'


def test_the_spanish_import_names_the_dataset_in_its_own_transaction(
        importer, rows):
    """The marker is what turns Spanish on, so it is written with the rows
    and not before them."""
    imp, db = importer
    db.edition = 'torres-amat-1825'
    assert imp.main(['--apply']) == 0
    assert db.edition == sp.DATASET
    assert db.edition_rows and db.edition_rows[0]['n'] == len(rows)
    assert db.edition_rows[0]['k'] == imp.APPROVED_SHA256
    assert db.english_writes == 0


def test_a_failed_import_leaves_the_old_dataset_name_in_place(monkeypatch, rows):
    """A rollback must not leave the new name over the old rows, which is
    the one combination that serves wrong verses silently."""
    import migrations.import_spanish_bible as imp
    en = {(r['book_slug'], r['chapter']) for r in rows}
    db = FakeDB(en_chapters={k: None for k in en},
                edition='torres-amat-1825', fail_on_insert=True)
    monkeypatch.setattr(imp, 'SessionLocal', lambda: db)
    assert imp.main(['--apply']) == 1
    assert db.rollbacks >= 1
    assert db.edition != sp.DATASET, 'the name must not survive a rollback'


# --------------------------------------------------------------------------
# The contract the frontend reads.
#
# frontend/src/utils/verseAddresses.js and the reader that imports it are
# written against the keys below and against these exact three shapes.
# frontend/scripts/check-verse-addresses.mjs holds them as fixtures, so if
# chapter_blocks ever changes shape the frontend keeps working against
# something that no longer exists. These are what notice that.
# --------------------------------------------------------------------------

def _blocks(rows, slug, chapter):
    native = {r['verse']: r['text'] for r in rows
              if r['book_slug'] == slug and r['chapter'] == chapter}
    return sp.chapter_blocks(slug, chapter, native)


def test_every_block_carries_the_keys_the_reader_reads(rows):
    for slug, chapter in sp.CHAPTERS:
        for b in _blocks(rows, slug, chapter):
            assert set(b) >= {'verse', 'shared_verses', 'native_verses',
                              'native_label', 'text', 'unavailable'}, (slug, chapter)
            assert isinstance(b['shared_verses'], list) and b['shared_verses']
            assert b['verse'] == b['shared_verses'][0], \
                'the reader keys its DOM on verse and queries on shared_verses'
            assert isinstance(b['native_label'], str)
            assert b['text'], 'a block with no text would render blank'


def test_the_three_shapes_are_what_the_frontend_fixtures_say(rows):
    """The exact blocks frontend/scripts/check-verse-addresses.mjs asserts
    against. Change either side and this fails."""
    merged = [b for b in _blocks(rows, '1-thessalonians', 4)
              if b['shared_verses'] == [11, 12]]
    assert len(merged) == 1
    assert merged[0]['native_verses'] == [11]
    assert merged[0]['native_label'] == '11'
    assert merged[0]['unavailable'] is False

    split = _blocks(rows, 'psalms', 15)[-1]
    assert split['shared_verses'] == [10]
    assert split['native_verses'] == [10, 11]
    assert split['native_label'] == '10-11'
    assert split['text'].startswith('Porque yo sé que no has de abandonar')
    assert 'Hicísteme' in split['text'], 'both halves, joined, nothing lost'

    gaps = [b for b in _blocks(rows, 'ecclesiasticus', 29) if b['unavailable']]
    assert [b['shared_verses'] for b in gaps] == [[16], [17]]
    assert all(b['native_verses'] == [] for b in gaps)
    assert all(b['native_label'] == '' for b in gaps), \
        'no number: our 16 is not this edition\'s 16'
    assert all(b['text'] == sp.UNAVAILABLE_ES for b in gaps)


def test_every_shared_address_of_a_chapter_reaches_exactly_one_block(rows):
    """"A merged native verse must be reachable from either shared address."

    The reader finds a block by its shared address, so every address in the
    chapter has to be on exactly one block or a citation lands nowhere.
    """
    for slug, chapter in sp.CHAPTERS:
        blocks = _blocks(rows, slug, chapter)
        seen = {}
        for i, b in enumerate(blocks):
            for n in b['shared_verses']:
                assert n not in seen, \
                    f'{slug} {chapter}:{n} is on two blocks'
                seen[n] = i
        last = sp.CHAPTERS[(slug, chapter)]['shared_last']
        assert sorted(seen) == list(range(1, last + 1)), \
            f'{slug} {chapter}: every shared address 1..{last} reaches a block'


# --------------------------------------------------------------------------
# Seek.
#
# The Seek endpoint built its Spanish text with pick(), which falls back to
# the English column whenever text_es is empty. That is an English sentence
# under a Spanish heading, and it reads as though the Spanish Bible says it.
# Scripture does not fall back. The saint, prayer and figure blurbs still
# do, because those are our own prose awaiting translation rather than a
# claim about what a printed Bible contains.
# --------------------------------------------------------------------------

def _seek_db(es_db, passages):
    """es_db plus a query() that answers the Seek endpoint's four lookups."""
    class Q:
        def __init__(self, model):
            self.model = model

        def filter(self, *_a):
            return self

        def all(self):
            return passages if self.model.__name__ == 'ScripturePassage' else []

        def first(self):
            return None

    es_db.query = lambda model: Q(model)
    return es_db


def _passage(**kw):
    d = {'id': 1, 'category': 'hope', 'reference': 'Psalm 16:10',
         'text': 'ENGLISH MUST NOT BE SERVED', 'text_es': None}
    d.update(kw)
    return type('P', (), d)()


def test_seek_resolves_spanish_scripture_instead_of_falling_back(es_db):
    import routers.struggle_routes as sr
    db = _seek_db(es_db, [_passage()])
    out = sr.search_struggle({'category': 'hope', 'lang': 'es'}, db=db, user=None)
    text = out['passages'][0]['text']
    assert 'ENGLISH' not in text
    assert text.startswith('Porque yo sé que no has de abandonar')


def test_seek_serves_the_stored_spanish_when_there_is_one(es_db):
    import routers.struggle_routes as sr
    db = _seek_db(es_db, [_passage(text_es='texto ya guardado')])
    out = sr.search_struggle({'category': 'hope', 'lang': 'es'}, db=db, user=None)
    assert out['passages'][0]['text'] == 'texto ya guardado'


def test_seek_says_so_for_a_passage_this_edition_lacks(es_db):
    import routers.struggle_routes as sr
    db = _seek_db(es_db, [_passage(reference='Sirach 29:16-17')])
    out = sr.search_struggle({'category': 'hope', 'lang': 'es'}, db=db, user=None)
    assert out['passages'][0]['text'] == sp.UNAVAILABLE_ES


def test_seek_says_so_when_the_dataset_is_the_wrong_one(es_db):
    import routers.struggle_routes as sr
    es_db.edition = 'torres-amat-1825'
    db = _seek_db(es_db, [_passage()])
    out = sr.search_struggle({'category': 'hope', 'lang': 'es'}, db=db, user=None)
    assert out['passages'][0]['text'] == sp.FAILED_ES
    assert 'ENGLISH' not in out['passages'][0]['text']


def test_seek_in_english_is_untouched(es_db):
    import routers.struggle_routes as sr
    db = _seek_db(es_db, [_passage()])
    out = sr.search_struggle({'category': 'hope', 'lang': 'en'}, db=db, user=None)
    assert out['passages'][0]['text'] == 'ENGLISH MUST NOT BE SERVED'


def test_a_chapter_note_is_not_a_failure(es_db):
    """The six renumbered chapters carry an editorial note explaining the
    difference, and it travels in the same `notes` list as a broken
    resolution. Reading any note as a failure served every citation in
    those six chapters -- Psalm 16:10 among them, which is in Seek -- as
    "could not be loaded". A failure is our table being short of a verse the
    mapping names, or nothing coming back with the edition not the reason.
    """
    import services
    text, absent, missing, notes = services.spanish_reading_text(
        es_db, 'Psalm 16:10', 'seek_curated')
    assert notes, 'the split is still reported'
    assert not missing and not absent
    served, cacheable = services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated')
    assert served.startswith('Porque yo sé que no has de abandonar')
    assert cacheable is True
    assert served != sp.FAILED_ES


def test_a_reading_in_a_renumbered_chapter_is_served_and_cached(es_db):
    """The same, end to end through the Daily Readings path."""
    import routers.readings_routes as rr
    row = _reading_row('Psalm 16:10', english='English must not be served')
    out = rr.spanish_reading_fields(es_db, row)
    assert out[0].startswith('Porque yo sé que no has de abandonar')
    assert 'Hicísteme' in out[0], 'both halves of the split verse'
    assert row.first_reading_text_es == out[0], 'and it is cached'
    assert es_db.commits == 1


# --------------------------------------------------------------------------
# Cached Spanish Scripture and the deployment safeguard.
#
# The first version of spanish_scripture returned stored text before it
# looked at the dataset marker, and spanish_reading_fields returned a
# populated column before calling spanish_scripture at all. So the
# safeguard only protected the empty columns: anything already cached was
# served whatever the database said it held, which during a deployment and
# between the import and the replacement migrations is text written by
# another resolver against another dataset.
# --------------------------------------------------------------------------

def test_cached_seek_text_is_not_served_on_a_dataset_mismatch(es_db):
    import services
    es_db.edition = 'torres-amat-1825'
    got, cacheable = services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated',
        stored='texto del dataset viejo', surface='seek')
    assert got == sp.FAILED_ES
    assert cacheable is False
    assert 'viejo' not in got


def test_cached_seek_text_is_not_served_before_its_migration_has_run(es_db):
    """The import has landed, the replacement has not.

    The cached value is still the old dataset's, so it is ignored and the
    passage is resolved live from the new one. Live resolution is already
    correct, so this costs a query and never correctness.
    """
    import services
    es_db.migrated = {'seek': 0, 'readings': 1}
    got, _c = services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated',
        stored='texto del dataset viejo', surface='seek')
    assert got.startswith('Porque yo sé que no has de abandonar')
    assert 'viejo' not in got

    es_db.migrated = {'seek': 1, 'readings': 1}
    got, _c = services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated',
        stored='texto del dataset viejo', surface='seek')
    assert got == 'texto del dataset viejo', \
        'once the migration has run the cache is this dataset\'s'


def test_the_surfaces_trust_their_own_cache_only(es_db):
    """Seek's migration having run says nothing about the readings'."""
    import services
    es_db.migrated = {'seek': 1, 'readings': 0}
    assert services.spanish_cache_trusted(es_db, 'seek') is True
    assert services.spanish_cache_trusted(es_db, 'readings') is False
    seek, _c = services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated', stored='cache', surface='seek')
    rd, _c = services.spanish_scripture(
        es_db, 'Psalm 16:10', 'daily_readings', stored='cache',
        surface='readings')
    assert seek == 'cache'
    assert rd.startswith('Porque yo sé'), 'resolved live, not from the column'


def test_a_cached_reading_is_not_served_before_its_migration_has_run(es_db):
    import routers.readings_routes as rr
    es_db.migrated = {'seek': 1, 'readings': 0}
    row = _reading_row('Psalm 16:10', english='English must not be served',
                       es='texto viejo del dataset anterior')
    out = rr.spanish_reading_fields(es_db, row)
    assert out[0].startswith('Porque yo sé que no has de abandonar')
    assert 'viejo' not in out[0]
    assert row.first_reading_text_es == 'texto viejo del dataset anterior', \
        'and nothing is written: the migration guards on the text it reviewed'
    assert es_db.commits == 0


def test_a_cached_reading_is_served_once_its_migration_has_run(es_db):
    import routers.readings_routes as rr
    es_db.migrated = {'seek': 1, 'readings': 1}
    row = _reading_row('Psalm 16:10', es='texto ya migrado')
    out = rr.spanish_reading_fields(es_db, row)
    assert out[0] == 'texto ya migrado'
    assert es_db.commits == 0, 'nothing to write: it was already there'


def test_a_cached_reading_is_not_served_on_a_dataset_mismatch(es_db):
    import routers.readings_routes as rr
    es_db.edition = 'torres-amat-1825'
    row = _reading_row('Psalm 16:10', english='English must not be served',
                       es='texto del dataset viejo')
    out = rr.spanish_reading_fields(es_db, row)
    assert out[0] == sp.FAILED_ES
    assert 'viejo' not in out[0] and 'English' not in out[0]
    assert es_db.commits == 0


def test_a_cached_seek_passage_is_not_served_on_a_mismatch(es_db):
    import routers.struggle_routes as sr
    es_db.edition = 'torres-amat-1825'
    db = _seek_db(es_db, [_passage(text_es='texto del dataset viejo')])
    out = sr.search_struggle({'category': 'hope', 'lang': 'es'}, db=db, user=None)
    assert out['passages'][0]['text'] == sp.FAILED_ES


def test_the_importer_leaves_both_surfaces_untrusted(importer, rows):
    """A new dataset means every cached value is the old one's."""
    imp, db = importer
    db.migrated = {'seek': 1, 'readings': 1}
    assert imp.main(['--apply']) == 0
    assert db.migrated == {'seek': 0, 'readings': 0}
    import services
    assert services.spanish_cache_trusted(db, 'seek') is False
    assert services.spanish_cache_trusted(db, 'readings') is False


def test_each_replacement_migration_records_only_its_own_surface(
        live_db, tmp_path, monkeypatch):
    from sqlalchemy import text as _sql
    import migrations.spanish_seek_report as rep
    import migrations.replace_spanish_readings as rd

    def flags():
        r = live_db.execute(_sql('select seek_migrated, readings_migrated '
                                 'from bible_editions_es')).first()
        return tuple(r)

    live_db.execute(_sql(
        'insert into scripture_passages (id, category, reference, text, '
        "text_es) values (1, 'hope', 'Psalm 16:10', 'English', 'vieja')"))
    live_db.execute(_sql(
        'insert into daily_content (id, date, first_reading_ref, '
        "first_reading_text_es) values (1, '2026-07-01', 'Psalm 16:10', "
        "'texto viejo')"))
    live_db.commit()
    assert flags() == (0, 0)

    monkeypatch.setattr(rep, 'SessionLocal', lambda: live_db)
    m = str(tmp_path / 's.json')
    assert rep.main(['--write-manifest', m]) == 0
    assert flags() == (0, 0), 'a dry run records nothing'
    assert rep.main(['--approved', m, '--apply']) == 0
    assert flags() == (1, 0), 'Seek only'

    monkeypatch.setattr(rd, 'SessionLocal', lambda: live_db)
    m2 = str(tmp_path / 'r.json')
    assert rd.main(['--write-manifest', m2]) == 0
    assert rd.main(['--approved', m2, '--apply']) == 0
    assert flags() == (1, 1)


def test_a_refused_replacement_does_not_record_itself(
        live_db, tmp_path, monkeypatch, capsys):
    """The flag is inside the transaction, so a refusal rolls it back with
    everything else."""
    from sqlalchemy import text as _sql
    import migrations.spanish_seek_report as rep
    live_db.execute(_sql(
        'insert into scripture_passages (id, category, reference, text, '
        "text_es) values (1, 'hope', 'Psalm 16:10', 'English', 'vieja')"))
    live_db.commit()
    monkeypatch.setattr(rep, 'SessionLocal', lambda: live_db)
    m = str(tmp_path / 's.json')
    assert rep.main(['--write-manifest', m]) == 0
    assert rep.main(['--approved', _tampered_manifest(tmp_path, m),
                     '--apply']) == 1
    assert live_db.execute(_sql(
        'select seek_migrated from bible_editions_es')).scalar() == 0


# --------------------------------------------------------------------------
# Missing database content versus an edition omission, per verse.
# --------------------------------------------------------------------------

def test_a_missing_row_becomes_a_load_failure_not_a_gap_in_the_chapter(rows):
    """It used to vanish: `if not rows: continue` dropped the address out
    of the chapter without a word, so the reader saw verse 4 followed by
    verse 6 and nothing to say why."""
    native = {r['verse']: r['text'] for r in rows
              if r['book_slug'] == 'psalms' and r['chapter'] == 15}
    short = {k: v for k, v in native.items() if k != 5}
    whole = sp.chapter_blocks('psalms', 15, native)
    gapped = sp.chapter_blocks('psalms', 15, short)
    assert len(gapped) == len(whole), 'the address is still there'
    at5 = [b for b in gapped if b['verse'] == 5]
    assert len(at5) == 1
    assert at5[0]['failed'] is True
    assert at5[0]['unavailable'] is False, 'our copy, not the printing'
    assert at5[0]['text'] == sp.FAILED_ES
    assert at5[0]['missing_native'] == [5]
    assert at5[0]['native_label'] == ''


def test_half_a_split_verse_is_never_served_as_the_whole_verse(rows):
    """Psalm 15:10 is printed as the edition's 15:10 and 15:11.

    With only the first half in the database the old walk built the block
    from it and labelled it "10", so a reader was shown part of a verse as
    the verse, with nothing to say half of it was missing. That is the one
    failure here that corrupts Scripture rather than hiding it.
    """
    native = {r['verse']: r['text'] for r in rows
              if r['book_slug'] == 'psalms' and r['chapter'] == 15}
    whole = sp.chapter_blocks('psalms', 15, native)[-1]
    assert whole['native_verses'] == [10, 11] and whole['failed'] is False

    for drop in (10, 11):
        short = {k: v for k, v in native.items() if k != drop}
        block = sp.chapter_blocks('psalms', 15, short)[-1]
        assert block['verse'] == 10
        assert block['failed'] is True, f'missing native {drop}'
        assert block['unavailable'] is False
        assert block['text'] == sp.FAILED_ES
        assert block['missing_native'] == [drop]
        assert block['native_verses'] == []
        # The surviving half must not appear anywhere in the block.
        assert native[drop][:24] not in block['text']
        other = 11 if drop == 10 else 10
        assert native[other][:24] not in block['text']


def test_a_missing_half_of_a_merged_verse_fails_both_its_addresses(rows):
    """Their 4:11 answers for our 4:11 and 4:12. If that row is missing,
    neither of our addresses can be served, and both say so."""
    native = {r['verse']: r['text'] for r in rows
              if r['book_slug'] == '1-thessalonians' and r['chapter'] == 4}
    short = {k: v for k, v in native.items() if k != 11}
    blocks = sp.chapter_blocks('1-thessalonians', 4, short)
    at = [b for b in blocks if b['verse'] in (11, 12)]
    assert [b['verse'] for b in at] == [11, 12]
    assert all(b['failed'] and not b['unavailable'] for b in at)
    assert all(b['text'] == sp.FAILED_ES for b in at)


def test_an_edition_omission_and_a_missing_row_stay_different(rows):
    """Sirach 29 has both: 16 and 17 are not in the printing, and here 20
    is missing from our copy. Two facts, two sentences."""
    native = {r['verse']: r['text'] for r in rows
              if r['book_slug'] == 'ecclesiasticus' and r['chapter'] == 29}
    short = {k: v for k, v in native.items() if k != 20}
    blocks = sp.chapter_blocks('ecclesiasticus', 29, short)
    omitted = [b for b in blocks if b['unavailable']]
    failed = [b for b in blocks if b['failed']]
    assert [b['verse'] for b in omitted] == [16, 17]
    assert all(b['text'] == sp.UNAVAILABLE_ES for b in omitted)
    assert all(not b['failed'] for b in omitted)
    assert failed and all(b['text'] == sp.FAILED_ES for b in failed)
    assert all(not b['unavailable'] for b in failed)


def test_the_reader_reports_a_missing_row_rather_than_shortening_a_chapter(
        es_db, rows):
    import routers.bible_routes as br
    del es_db.verses_es[('psalms', 15, 5)]
    out = br.get_chapter(book='psalms', chapter=15, lang='es', db=es_db)
    at5 = [v for v in out['verses'] if v['verse'] == 5]
    assert len(at5) == 1 and at5[0]['failed'] is True
    assert at5[0]['text'] == sp.FAILED_ES
    assert out['shared_verse_count'] == 10


# --------------------------------------------------------------------------
# The marker cannot authorize a different dataset.
# --------------------------------------------------------------------------

def test_the_name_alone_does_not_authorize_rows(es_db):
    """The hole --accept-checksum left open.

    The importer writes the name, so an import of a re-audited
    transcription under --accept-checksum would have written
    'torres-amat-1884' over a different set of rows, and the six mappings
    would then have been applied to a text nobody verified them against.
    The checksum is of the rows, so it says what they are.
    """
    import services
    es_db.checksum = 'f' * 64
    ok, why, trusted = services.spanish_edition_state(es_db)
    assert ok is False
    assert trusted == frozenset()
    assert 'checksum' in why and 'held back' in why
    served, _c = services.spanish_scripture(es_db, 'Psalm 16:10',
                                            'seek_curated')
    assert served == sp.FAILED_ES


@pytest.mark.parametrize('checksum', [None, '', 'f' * 64,
                                      sp.DATASET_CHECKSUM[:-1] + '0'])
def test_only_the_approved_checksum_clears(checksum):
    ok, why = sp.edition_matches(sp.DATASET, checksum)
    assert ok is False
    assert 'held back' in why
    assert sp.edition_matches(sp.DATASET, sp.DATASET_CHECKSUM)[0] is True


def test_an_accepted_alternative_dataset_records_its_own_checksum(
        monkeypatch, rows, dataset):
    """--accept-checksum must not stamp the approved name's authority on
    rows that are not the approved ones."""
    import copy
    import migrations.import_spanish_bible as imp
    altered = copy.deepcopy(dataset)
    altered['rows'] = copy.deepcopy(rows)
    altered['rows'][0]['text'] = altered['rows'][0]['text'] + ' alterado'
    other = imp.digest_of(altered['rows'])
    assert other != imp.APPROVED_SHA256

    en = {(r['book_slug'], r['chapter']) for r in rows}
    db = FakeDB(en_chapters={k: None for k in en})
    monkeypatch.setattr(imp, 'SessionLocal', lambda: db)
    monkeypatch.setattr(imp, 'load', lambda *_a, **_k: altered)
    assert imp.main(['--accept-checksum', other, '--apply']) == 0

    # The rows went in, and the marker records what they are.
    assert db.edition_rows[0]['k'] == other
    assert db.edition_rows[0]['k'] != imp.APPROVED_SHA256
    # So the resolver refuses to serve them.
    import services
    ok, why, _t = services.spanish_edition_state(db)
    assert ok is False
    assert 'checksum' in why
    served, _c = services.spanish_scripture(db, 'Psalm 16:10', 'seek_curated')
    assert served == sp.FAILED_ES


def test_a_database_that_changes_under_a_running_process_is_noticed(es_db):
    """The marker is read on every call, not cached.

    The first version cached a positive for the life of the process, so a
    database re-imported with a different dataset went on being served by
    a worker that had already said yes: the exact combination the marker
    exists to prevent, surviving in memory after the thing it described was
    replaced.
    """
    import services
    assert services.spanish_edition_ready(es_db)[0] is True
    served, _c = services.spanish_scripture(es_db, 'Psalm 16:10',
                                            'seek_curated')
    assert served.startswith('Porque yo sé')

    # Someone re-imports. Same process, same session.
    es_db.checksum = 'f' * 64
    assert services.spanish_edition_ready(es_db)[0] is False
    assert services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated')[0] == sp.FAILED_ES

    # And back again, without a restart.
    es_db.checksum = sp.DATASET_CHECKSUM
    assert services.spanish_edition_ready(es_db)[0] is True
    assert services.spanish_scripture(
        es_db, 'Psalm 16:10', 'seek_curated')[0].startswith('Porque yo sé')


def test_the_services_module_keeps_no_edition_state():
    """A module-level flag is what made the above possible."""
    import services
    assert not hasattr(services, '_es_edition_ok')


# --------------------------------------------------------------------------
# The table-creation step.
#
# This is where the import failed on Postgres and passed on SQLite. The
# marker table's two flag columns were probed by running
#
#     alter table bible_editions_es add column seek_migrated ...
#
# inside the data transaction and catching the failure with db.rollback().
# `create table if not exists` immediately above already defines both
# columns, so the alter always failed. Postgres aborts a transaction on a
# statement error, so the handler fired, and because Postgres DDL is
# transactional that rollback discarded the two create statements with it.
# The next statement found no bible_editions_es and the whole import rolled
# back -- on every first run, production included.
# --------------------------------------------------------------------------

def test_the_tables_are_prepared_in_their_own_committed_step(importer):
    """Separate from the data transaction, so a hiccup in one cannot
    discard the other."""
    imp, db = importer
    assert imp.ensure_tables(db) == [], 'both flag columns already present'
    assert db.commits == 1, 'committed on its own'


def test_a_marker_table_without_the_flag_columns_gets_them(importer):
    imp, db = importer
    db.marker_columns = ()
    added = imp.ensure_tables(db)
    assert added == ['seek_migrated', 'readings_migrated']
    assert db.rollbacks == 0, 'no rollback inside a transaction holding work'


def test_preparing_the_tables_never_rolls_back_to_find_a_column(importer):
    """The column check must be a statement that succeeds.

    A statement designed to fail is the defect: on Postgres it poisons the
    transaction, and the recovery takes the rest of the transaction with it.
    """
    import ast
    import inspect
    import textwrap
    imp, _db = importer
    src = textwrap.dedent(inspect.getsource(imp.ensure_tables))
    # The AST, not the text: the docstring explains the defect and says
    # "rollback" while doing no such thing.
    tree = ast.parse(src)
    calls = [n.func.attr for n in ast.walk(tree)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
    assert 'rollback' not in calls
    assert 'add column' in src, 'it still repairs an older marker table'
    assert 'where 1 = 0' in src, 'and reads the columns with a select'


def test_the_data_transaction_contains_no_ddl(importer):
    """What the atomicity guarantee is actually about: delete, insert,
    count, marker -- and no DDL, because a DDL statement that fails takes
    the data with it on Postgres.

    Checked against the statements the run actually issues, in order, not
    against the source text. A source check here passed against the broken
    version.
    """
    imp, db = importer
    assert imp.main(['--apply']) == 0
    log = db.log
    assert 'COMMIT' in log
    ddl = [i for i, q in enumerate(log)
           if q.startswith('create table') or q.startswith('alter table')]
    deletes = [i for i, q in enumerate(log) if q.startswith('delete from')]
    first_commit = log.index('COMMIT')
    assert ddl, 'the tables are still created'
    assert max(ddl) < first_commit, 'all DDL is before the first commit'
    assert min(deletes) > first_commit, \
        'the data transaction starts after the DDL has been committed'
    assert 'ROLLBACK' not in log, 'and nothing rolls back on a clean run'


def test_a_caught_read_error_is_rolled_back(importer):
    """Same hazard, read side. report_existing and dependants both catch a
    failed query; on Postgres that leaves the transaction aborted, so every
    later statement dies with "current transaction is aborted" unless the
    handler rolls back. Catching and carrying on turned a missing
    bible_verses_es into a traceback.
    """
    import inspect
    imp, _db = importer
    for fn in (imp.report_existing, imp.dependants):
        src = inspect.getsource(fn)
        assert 'except' in src and 'rollback' in src, fn.__name__


@pytest.mark.parametrize(('shared', 'native'), [
    ([12], [12]),
    ([13], [13]),
    ([14], [13]),
    ([13, 14], [13]),
    ([14, 15], [13, 14]),
    ([15, 16, 17], [14, 15, 16]),
    ([22, 23], [21, 22]),
    ([34, 35, 36], [33, 34, 35, 36]),
    ([35], [34, 35]),
    ([36], [36]),
    ([48], [48]),
    (range(1, 49), range(1, 49)),
])
def test_matthew_5_handoff_regressions(shared, native):
    result = sp.to_edition('matthew', 5, shared)
    assert result.pairs == [(5, n) for n in native]
    assert not result.absent
    for shared_verse in shared:
        for _, native_verse in sp.to_edition('matthew', 5, [shared_verse]).pairs:
            assert shared_verse in sp.to_shared('matthew', 5, native_verse)


def test_matthew_5_reader_exposes_native_labels_and_shared_bookmarks(es_db, by_chapter):
    from routers.bible_routes import get_chapter

    chapter = get_chapter('matthew', 5, lang='es', db=es_db)
    assert (chapter['shared_verse_count'], chapter['verse_count']) == (48, 47)
    blocks = {v: block for block in chapter['verses'] for v in block['shared_verses']}
    native = by_chapter['matthew', 5]
    assert blocks[13] is blocks[14]
    assert (blocks[14]['native_label'], blocks[14]['text']) == ('13', native[13])
    assert sp.to_shared('matthew', 5, 13) == [13, 14]
    assert (blocks[15]['native_label'], blocks[15]['text']) == ('14', native[14])
    assert blocks[35]['native_label'] == '34-35'
    assert blocks[35]['text'] == f'{native[34]} {native[35]}'
    assert sp.to_shared('matthew', 5, 34) == sp.to_shared('matthew', 5, 35) == [35]
    assert (blocks[36]['native_label'], blocks[36]['text']) == ('36', native[36])


def test_matthew_5_spanish_reading_bypasses_stale_cache(es_db, by_chapter):
    from routers.readings_routes import spanish_reading_fields

    row = _reading_row('Matthew 5:14-16', es='stale cached Spanish')
    native = by_chapter['matthew', 5]
    assert spanish_reading_fields(es_db, row)[0] == ' '.join(native[v] for v in (14, 15, 16))
    assert es_db.commits == 0


def test_matthew_5_seek_preserves_shared_links_and_bypasses_stale_text(es_db, by_chapter):
    from routers.struggle_routes import search_struggle

    db = _seek_db(es_db, [_passage(reference='Matthew 5:21-24',
                                  reference_es='Mateo 5:21-24',
                                  text_es='stale cached Spanish')])
    passage = search_struggle({'category': 'hope', 'lang': 'es'}, db=db)['passages'][0]
    native = by_chapter['matthew', 5]
    assert passage['text'] == ' '.join(native[v] for v in range(20, 24))
    assert (passage['reference'], passage['book_slug'], passage['chapter'],
            passage['verse_start'], passage['verse_end']) == (
                'Mateo 5:21-24', 'matthew', 5, 21, 24)


@pytest.mark.parametrize('english_gospel', ['fresh upstream text', ''])
def test_matthew_5_first_reading_request_serves_spanish(
        es_db, by_chapter, monkeypatch, english_gospel):
    import asyncio
    from routers import readings_routes as rr

    async def fetched(target):
        return dict(date=target.isoformat(), liturgical_season=None, liturgical_color='green',
                    first_reading_ref=None, first_reading_text='',
                    second_reading_ref=None, second_reading_text='',
                    psalm_ref=None, psalm_text='', gospel_ref='Matthew 5:14-16',
                    gospel_text=english_gospel, saint_name=None, saint_type=None,
                    saint_description=None)

    monkeypatch.setattr(rr, 'fetch_daily_content', fetched)
    response = _seek_db(es_db, [])
    saved = []
    response.add = saved.append
    response.refresh = lambda _: None
    result = asyncio.run(rr.get_today_readings('2027-02-07', 'es', db=response))
    native = by_chapter['matthew', 5]
    assert result['gospel_text'] == ' '.join(native[v] for v in (14, 15, 16))
    [location] = result['locations']
    assert (location['book_slug'], location['chapter'], location['verse']) == ('matthew', 5, 15)
    assert len(saved) == response.commits == bool(english_gospel)


def test_guadalupe_spanish_bypasses_stale_readings_cache(es_db, monkeypatch):
    from routers import readings_routes as rr
    from scripture.resolver import resolve
    es_db.migrated = {'seek': 1, 'readings': 1}
    row = _reading_row('Judith 13:18bcde, 19', es='texto incorrecto en caché')
    def resolve_spanish(db, reference, source='daily_readings'):
        result = resolve(reference, source)
        assert result.verified and result.segments == [(13, [23, 24, 25])]
        return 'Texto de prueba de los versículos correctos.', [], [], []
    import services
    monkeypatch.setattr(services, 'spanish_reading_text', resolve_spanish)
    assert rr.spanish_reading_fields(es_db, row)[0] == 'Texto de prueba de los versículos correctos.'
    assert row.first_reading_text_es == 'texto incorrecto en caché'
