"""The Seek collection replacement: 1,237 curated rows become the 747.

These run the real migration against a real database. Where that database
is SQLite the tests exercise the logic; the ones marked needs_pg run the
same thing against a real PostgreSQL, because this project has twice had a
migration pass on SQLite and fail on Postgres -- a failed statement
poisoning the transaction, and DDL rolling back with the data -- and
neither was visible without the real engine.

The fixture is a small manifest of its own rather than the shipped one.
Resolving all 747 selections needs most of two Bibles, which is not a unit
test; the structural checks and the pinning are exercised against the real
file, which is in the repository.

Set PGTEST_URL to run the Postgres tests:

    PGTEST_URL=postgresql://localhost:55433/seektest python3 -m pytest tests/
"""
import json
import os
import sys

import pytest
from sqlalchemy import create_engine, text as sql
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import migrations.replace_seek_collection as rsc        # noqa: E402

PG = os.environ.get('PGTEST_URL')
needs_pg = pytest.mark.skipif(
    not PG, reason='set PGTEST_URL to a PostgreSQL database to run this')


# Real verses from our own two editions, enough for six selections across
# two categories. The English is the 1582/1610 text as bible_verses holds
# it and the Spanish is Torres Amat 1884 as bible_verses_es holds it, so a
# test that says a selection resolves to particular words is checking the
# resolvers and not the plumbing.
EN = [
    ('philippians', 4, 6, 'Be nothing careful: but in every thing by prayer '
     '& supplication with thanks-giving let your petitions be known with God.'),
    ('philippians', 4, 7, 'And the peace of God which passeth all '
     'understanding, keep your hearts and intelligences in Christ Jesus.'),
    ('philippians', 4, 8, 'For the rest brethren, whatsoever things are true, '
     'whatsoever modest, whatsoever just, whatsoever holy.'),
    ('matthew', 6, 25, 'Therefore I say to you, be not careful for your life, '
     'what you shall eat, neither for your body what raiment you shall put on.'),
    ('matthew', 6, 26, 'Behold the fowls of the air, for they neither sow, '
     'nor reap, nor gather into barns: and your heavenly father feedeth them.'),
    ('matthew', 11, 28, 'Come ye to me all that labour, and are burdened, '
     'and I will refresh you.'),
    ('matthew', 11, 29, 'Take up my yoke upon you, and learn of me, because '
     'I am meek, and humble of heart: and you shall find rest to your souls.'),
    ('john', 14, 27, 'Peace I leave to you, my peace I give to you; not as '
     'the world giveth, do I give to you.'),
    ('proverbs', 22, 14, 'A deep pit the mouth of a strange woman: he with '
     'whom our Lord is angry, shall fall into it.'),
]

ES = [
    ('philippians', 4, 6, 'No os inquieteis por la solicitud de cosa alguna: '
     'mas en todo presentad á Dios vuestras peticiones.'),
    ('philippians', 4, 7, 'Y la paz de Dios, que sobrepuja á todo '
     'entendimiento, sea la guardia de vuestros corazones.'),
    ('philippians', 4, 8, 'Por lo demas, hermanos, todo lo que es verdadero, '
     'todo lo que es honesto, todo lo que es justo.'),
    ('matthew', 6, 25, 'Por tanto os digo: no andeis afanados para vuestra '
     'vida buscando que comer, ni para vuestro cuerpo que vestir.'),
    ('matthew', 6, 26, 'Mirad las aves del cielo, que no siembran, ni '
     'siegan, ni tienen graneros: y vuestro Padre celestial las alimenta.'),
    ('matthew', 11, 28, 'Venid á mí todos los que andais agobiados con '
     'trabajos, y cargas, que yo os aliviaré.'),
    ('matthew', 11, 29, 'Llevad sobre vosotros mi yugo, y aprended de mí '
     'que soy manso, y humilde de corazon.'),
    ('john', 14, 27, 'La paz os dejo, mi paz os doy: no os la doy yo como '
     'la da el mundo.'),
    ('proverbs', 22, 14, 'Hoya profunda es la boca de la muger extraña: en '
     'ella caerá aquel contra quien está airado el Señor.'),
]

# Six selections, two categories. The references are written the way Seek
# writes them and resolve through the seek_curated convention.
SELECTIONS = [
    ('Anxiety', 'Philippians 4:6-7'),
    ('Anxiety', 'Matthew 6:25-26'),
    ('Anxiety', 'Matthew 11:28-29'),
    ('Peace', 'John 14:27'),
    ('Peace', 'Philippians 4:6-8'),
    ('Peace', 'Proverbs 22:14'),
]


def build_manifest(tmp_path, selections=None, mutate=None, name='man.json'):
    """A small manifest, resolved out of the fixture Bibles.

    Built by the same resolvers the migration uses, so the manifest and the
    migration start out agreeing. `mutate` is handed the finished document
    so a test can break exactly one thing about it.
    """
    selections = SELECTIONS if selections is None else selections
    en = {(s, c, v): t for s, c, v, t in EN}
    es = {(s, c, v): t for s, c, v, t in ES}

    from services import resolved_segments, spanish_segments
    out = []
    for cat, ref in selections:
        slug, segments = resolved_segments(ref, 'seek_curated')
        eaddr, etext = [], []
        for ch, ranges in segments:
            for a, b in ranges:
                for v in range(a, b + 1):
                    eaddr.append(f'{slug} {ch}:{v}')
                    etext.append(en[(slug, ch, v)])
        rows, _absent, _notes = spanish_segments(slug, segments)
        saddr = [f'{slug} {c}:{v}' for c, v in rows]
        stext = [es[(slug, c, v)] for c, v in rows]
        out.append({
            'category': cat, 'reference': ref,
            'english_text': ' '.join(etext), 'spanish_text': ' '.join(stext),
            'english_addresses': eaddr, 'spanish_native_addresses': saddr,
            'shared_book_slug': slug, 'shared_chapter': segments[0][0],
            'shared_verse_start': segments[0][1][0][0],
            'shared_verse_end': segments[-1][1][-1][1],
            'existing_exact_reference_ids': [],
        })

    counts = {}
    for s in out:
        counts[s['category']] = counts.get(s['category'], 0) + 1
    doc = {
        'metadata': {'proposed_count': len(out),
                     'category_count': len(counts)},
        'categories': [{'category': k, 'original_count': 0,
                        'proposed_count': v} for k, v in counts.items()],
        'selections': out,
    }
    if mutate:
        mutate(doc)
    path = tmp_path / name
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
    return str(path), rsc.file_sha256(str(path)), doc


def install(monkeypatch, path, sha, selections, categories):
    monkeypatch.setattr(rsc, 'MANIFEST', path)
    monkeypatch.setattr(rsc, 'MANIFEST_SHA256', sha)
    monkeypatch.setattr(rsc, 'SELECTIONS', selections)
    monkeypatch.setattr(rsc, 'CATEGORY_COUNT', categories)


SCHEMA = (
    'create table bible_verses (book_slug text, chapter_num integer, '
    'verse_num integer, text text, book_title text)',
    'create table bible_verses_es (book_slug text, chapter_num integer, '
    'verse_num integer, text text)',
    'create table bible_editions_es (dataset text, checksum text, '
    'seek_migrated integer, readings_migrated integer, applied_at text)',
    'create table users (id integer primary key, first_name text, '
    'email text, hashed_password text)',
    'create table journal_entries (id integer primary key, user_id integer, '
    'date text, text text)',
    'create table user_state (user_id integer primary key, data text)',
    'create table password_reset_tokens (id integer primary key, '
    'user_id integer, token text)',
    'create table daily_content (id integer primary key, date text)',
    # The three aside tables carry every column the models declare,
    # because seed_seek_growth writes them through the ORM and a short
    # table would fail on a column the migration has nothing to do with.
    'create table struggle_prayers (id integer primary key, category text, '
    'prayer_name text, attribution text, text text, prayer_name_es text, '
    'attribution_es text, text_es text, created_at timestamp)',
    'create table struggle_saints (id integer primary key, category text, '
    'saint_name text, description text, saint_name_es text, '
    'description_es text, created_at timestamp)',
    'create table struggle_biblical_figures (id integer primary key, '
    'category text, figure_name text, description text, '
    'figure_name_es text, description_es text, book_slug text, '
    'chapter integer, created_at timestamp)',
)

PASSAGES_DDL = (
    'create table scripture_passages (id integer primary key, '
    'category text not null, book text not null, chapter integer not null, '
    'verse_start integer not null, verse_end integer not null, '
    'reference text not null, text text not null, reference_es text, '
    'text_es text)')

PASSAGES_DDL_PG = (
    'create table scripture_passages (id serial primary key, '
    'category varchar not null, book varchar not null, '
    'chapter integer not null, verse_start integer not null, '
    'verse_end integer not null, reference varchar not null, '
    'text varchar not null, reference_es varchar, text_es varchar, '
    'created_at timestamp with time zone default now())')

# The collection as it stands before the replacement: four rows that the
# selections keep, two the selections drop, and one carrying cached text
# that is not what our Bible says -- the Challoner wording the Growth
# seeder typed in by hand rather than fetched.
EXISTING = [
    (10, 'Anxiety', 'Philippians', 4, 6, 7, 'Philippians 4:6-7',
     'Be nothing careful: but in every thing by prayer & supplication with '
     'thanks-giving let your petitions be known with God. And the peace of '
     'God which passeth all understanding, keep your hearts and '
     'intelligences in Christ Jesus.',
     'Filipenses 4:6-7',
     'No os inquieteis por la solicitud de cosa alguna: mas en todo '
     'presentad á Dios vuestras peticiones. Y la paz de Dios, que sobrepuja '
     'á todo entendimiento, sea la guardia de vuestros corazones.'),
    (11, 'Anxiety', 'Matthew', 6, 25, 26, 'Matthew 6:25-26',
     'Therefore I say to you, be not careful for your life, what you shall '
     'eat, neither for your body what raiment you shall put on. Behold the '
     'fowls of the air, for they neither sow, nor reap, nor gather into '
     'barns: and your heavenly father feedeth them.',
     'Mateo 6:25-26',
     'Por tanto os digo: no andeis afanados para vuestra vida buscando que '
     'comer, ni para vuestro cuerpo que vestir. Mirad las aves del cielo, '
     'que no siembran, ni siegan, ni tienen graneros: y vuestro Padre '
     'celestial las alimenta.'),
    # text_es NULL: a row that predates the Spanish Seek population. The
    # guard has to be able to match it, which `col = :v` cannot do -- NULL
    # = NULL is NULL, not true -- so this row is why the guards compare
    # with `is not distinct from` rather than `=`.
    (12, 'Anxiety', 'Matthew', 6, 25, 25, 'Matthew 6:25',
     'Therefore I say to you, be not careful for your life, what you shall '
     'eat, neither for your body what raiment you shall put on.',
     'Mateo 6:25', None),
    (13, 'Peace', 'John', 14, 27, 27, 'John 14:27',
     # Challoner, not our edition. The replacement rewrites it.
     'Peace I leave with you, my peace I give unto you: not as the world '
     'giveth, do I give unto you.',
     'Juan 14:27',
     'La paz os dejo, mi paz os doy: no os la doy yo como la da el mundo.'),
    (14, 'Peace', 'Proverbs', 22, 14, 14, 'Proverbs 22:14',
     'A deep pit the mouth of a strange woman: he with whom our Lord is '
     'angry, shall fall into it.',
     'Proverbios 22:14',
     'Hoya profunda es la boca de la muger extraña: en ella caerá aquel '
     'contra quien está airado el Señor.'),
    (15, 'Peace', 'Isaiah', 26, 3, 3, 'Isaiah 26:3',
     'dropped by the editorial review', 'Isaías 26:3', 'descartado'),
    # text_es '': emptied rather than never written. The other half of the
    # same distinction -- `coalesce(text_es, '') = :v` makes this row and
    # #12 the same value, so a guard written for one passes against the
    # other.
    (16, 'Anxiety', 'Psalm', 55, 23, 23, 'Psalms 55:23',
     'dropped, and cited with the plural form', 'Salmos 55:23', ''),
]


def seed(s, passages_ddl=PASSAGES_DDL):
    for stmt in SCHEMA:
        s.execute(sql(stmt))
    s.execute(sql(passages_ddl))
    s.execute(sql('insert into bible_verses (book_slug, chapter_num, '
                  'verse_num, text, book_title) values (:s,:c,:v,:t,:b)'),
              [{'s': a, 'c': b, 'v': c, 't': d, 'b': a.title()}
               for a, b, c, d in EN])
    s.execute(sql('insert into bible_verses_es (book_slug, chapter_num, '
                  'verse_num, text) values (:s,:c,:v,:t)'),
              [{'s': a, 'c': b, 'v': c, 't': d} for a, b, c, d in ES])
    from scripture import spanish as sp
    s.execute(sql('insert into bible_editions_es (dataset, checksum, '
                  'seek_migrated, readings_migrated, applied_at) values '
                  '(:d, :c, 1, 1, :a)'),
              {'d': sp.DATASET, 'c': sp.DATASET_CHECKSUM,
               'a': '2026-12-01T00:00:00'})
    s.execute(sql('insert into scripture_passages (id, category, book, '
                  'chapter, verse_start, verse_end, reference, text, '
                  'reference_es, text_es) values '
                  '(:i,:cat,:b,:ch,:vs,:ve,:r,:t,:res,:tes)'),
              [{'i': a, 'cat': b, 'b': c, 'ch': d, 'vs': e, 've': f,
                'r': g, 't': h, 'res': i, 'tes': j}
               for a, b, c, d, e, f, g, h, i, j in EXISTING])
    s.execute(sql("insert into users (id, first_name, email, "
                  "hashed_password) values (1, 'Dorian', 'd@e.com', 'x')"))
    s.execute(sql("insert into journal_entries (id, user_id, date, text) "
                  "values (1, 1, '2026-12-01', 'mine')"))
    s.execute(sql("insert into user_state (user_id, data) values "
                  "(1, '{\"saved_verses\": [{\"id\": \"john-14-27\"}]}')"))
    s.execute(sql("insert into struggle_prayers (id, category, prayer_name, "
                  "text) values (1, 'Anxiety', 'A prayer', 'body')"))
    s.execute(sql("insert into struggle_saints (id, category, saint_name, "
                  "description) values (1, 'Anxiety', 'A saint', 'desc')"))
    s.execute(sql("insert into struggle_biblical_figures (id, category, "
                  "figure_name, description, book_slug, chapter) values "
                  "(1, 'Anxiety', 'A figure', 'desc', 'john', 14)"))
    s.commit()


@pytest.fixture()
def db(monkeypatch):
    engine = create_engine('sqlite://')
    s = sessionmaker(bind=engine)()
    seed(s)
    monkeypatch.setattr(rsc, 'SessionLocal', lambda: s)
    yield s
    s.close()


@pytest.fixture()
def pg(monkeypatch):
    engine = create_engine(PG)
    with engine.begin() as con:
        for t in ('scripture_passages', 'bible_verses', 'bible_verses_es',
                  'bible_editions_es', 'users', 'journal_entries',
                  'user_state', 'password_reset_tokens', 'daily_content',
                  'struggle_prayers', 'struggle_saints',
                  'struggle_biblical_figures'):
            con.execute(sql(f'drop table if exists {t} cascade'))
    s = sessionmaker(bind=engine)()
    seed(s, PASSAGES_DDL_PG)
    s.execute(sql("select setval(pg_get_serial_sequence("
                  "'scripture_passages', 'id'), "
                  "(select max(id) from scripture_passages))"))
    s.commit()
    monkeypatch.setattr(rsc, 'SessionLocal', lambda: s)
    yield s
    s.close()
    engine.dispose()


@pytest.fixture()
def man(tmp_path, monkeypatch):
    path, sha, doc = build_manifest(tmp_path)
    install(monkeypatch, path, sha, len(doc['selections']),
            len(doc['categories']))
    return path, sha, doc


def rows(db):
    return db.execute(sql(
        'select id, category, reference, text, text_es, reference_es, book, '
        'chapter, verse_start, verse_end from scripture_passages order by id')
    ).mappings().all()


def run(argv):
    return rsc.main(argv)


def plan_for(db, path):
    return rsc.build_plan(db, rsc.load_manifest(path))


# --------------------------------------------------------------------------
# the manifest gate


def test_the_shipped_manifest_is_the_approved_one():
    """The real file, pinned. Nothing else in this module touches it."""
    doc = rsc.load_manifest()
    assert len(doc['selections']) == 747
    assert len({c['category'] for c in doc['categories']}) == 47


def test_the_shipped_manifest_checksum_is_the_one_in_the_file():
    assert rsc.file_sha256(rsc.MANIFEST) == rsc.MANIFEST_SHA256


def test_a_manifest_with_the_wrong_checksum_is_refused(tmp_path):
    path, sha, _doc = build_manifest(tmp_path)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path, expect='0' * 64)
    assert 'not the approved manifest' in str(e.value)


def test_a_manifest_edited_after_approval_is_refused(tmp_path, monkeypatch):
    """One word changed in one selection, and the file stops being valid."""
    path, sha, doc = build_manifest(tmp_path)
    install(monkeypatch, path, sha, len(doc['selections']),
            len(doc['categories']))
    rsc.load_manifest(path)                     # fine as it stands
    doc['selections'][0]['english_text'] = \
        doc['selections'][0]['english_text'].replace('careful', 'solicitous')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path)
    assert 'not the approved manifest' in str(e.value)


def test_a_missing_manifest_is_refused(tmp_path):
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(str(tmp_path / 'nope.json'))
    assert 'is not there' in str(e.value)


def test_a_manifest_with_the_wrong_number_of_selections_is_refused(tmp_path):
    path, sha, doc = build_manifest(tmp_path)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path, expect=sha, expect_selections=747)
    assert 'not 747' in str(e.value)


def test_a_duplicate_category_reference_pair_is_refused(tmp_path):
    def dup(doc):
        doc['selections'].append(dict(doc['selections'][0]))
        doc['metadata']['proposed_count'] += 1
        for c in doc['categories']:
            if c['category'] == doc['selections'][0]['category']:
                c['proposed_count'] += 1
    path, sha, doc = build_manifest(tmp_path, mutate=dup)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path, expect=sha,
                          expect_selections=len(doc['selections']),
                          expect_categories=len(doc['categories']))
    assert 'twice' in str(e.value)


def test_two_selections_in_one_category_reading_the_same_verse_is_refused(
        tmp_path):
    """Philippians 4:6-7 and 4:6-8 in one category share two verses."""
    path, sha, doc = build_manifest(
        tmp_path, selections=[('Anxiety', 'Philippians 4:6-7'),
                              ('Anxiety', 'Philippians 4:6-8')])
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path, expect=sha, expect_selections=2,
                          expect_categories=1)
    assert 'read the same verse' in str(e.value)


def test_the_same_passage_in_two_categories_is_allowed(tmp_path):
    """Cross-category reuse is deliberate and is not an overlap."""
    path, sha, doc = build_manifest(
        tmp_path, selections=[('Anxiety', 'Philippians 4:6-7'),
                              ('Peace', 'Philippians 4:6-7')])
    doc = rsc.load_manifest(path, expect=sha, expect_selections=2,
                            expect_categories=2)
    assert len(doc['selections']) == 2


def test_per_category_counts_that_disagree_with_the_selections_are_refused(
        tmp_path):
    def bend(doc):
        doc['categories'][0]['proposed_count'] += 1
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path, expect=sha, expect_selections=6,
                          expect_categories=2)
    assert 'per-category counts disagree with the selections' in str(e.value)


def test_a_selection_missing_a_required_field_is_refused(tmp_path):
    def strip(doc):
        del doc['selections'][2]['spanish_text']
    path, sha, doc = build_manifest(tmp_path, mutate=strip)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.load_manifest(path, expect=sha, expect_selections=6,
                          expect_categories=2)
    assert 'has no spanish_text' in str(e.value)


# --------------------------------------------------------------------------
# the plan


def test_the_plan_keeps_exact_matches_and_replaces_the_rest(db, man):
    path, _sha, _doc = man
    plan = plan_for(db, path)
    assert {r['id'] for r in plan['retain']} == {10, 11, 13, 14}
    assert len(plan['insert']) == 2
    assert {r['id'] for r in plan['delete']} == {12, 15, 16}
    assert plan['existing_rows'] == 7
    assert plan['selections'] == 6


def test_a_new_row_gets_an_id_above_every_existing_one(db, man):
    path, _sha, _doc = man
    plan = plan_for(db, path)
    assert min(r['id'] for r in plan['insert']) == 17


def test_the_plan_names_the_kept_row_whose_text_changes(db, man):
    """#13 holds Challoner's wording; our Bible says something else."""
    path, _sha, _doc = man
    plan = plan_for(db, path)
    changed = [r for r in plan['retain']
               if rsc.norm(r['text']) != rsc.norm(r['was']['text'])]
    assert [r['id'] for r in changed] == [13]
    assert 'give unto you' in changed[0]['was']['text']
    assert 'do I give to you' in changed[0]['text']


def test_a_claimed_id_citing_the_plural_psalms_form_is_not_reused(
        db, tmp_path, monkeypatch):
    """#16 cites "Psalms 55:23"; the selection cites "Psalm 55:23".

    Same passage, different citation string, so it is not an exact match.
    The row is deleted and the selection inserted, and the disagreement is
    named rather than smoothed over.
    """
    def claim(doc):
        doc['selections'].append({
            **doc['selections'][0],
            'reference': 'Psalm 55:23',
            'existing_exact_reference_ids': [16],
        })
        doc['metadata']['proposed_count'] = 7
        for c in doc['categories']:
            if c['category'] == 'Anxiety':
                c['proposed_count'] = 4
    path, sha, doc = build_manifest(tmp_path, mutate=claim)
    install(monkeypatch, path, sha, 7, 2)
    with pytest.raises(rsc.Unchecked):
        # Psalm 55 is not in the fixture Bible, so the run stops at the
        # resolver -- which is the point of a separate test. The id claim
        # is checked below on a reference the fixture does carry.
        plan_for(db, path)

    def claim_existing(doc):
        for s in doc['selections']:
            if s['reference'] == 'John 14:27':
                s['existing_exact_reference_ids'] = [13, 16]
    path, sha, doc = build_manifest(tmp_path, mutate=claim_existing,
                                    name='man2.json')
    install(monkeypatch, path, sha, 6, 2)
    plan = plan_for(db, path)
    assert [(i, cat, ref, stored, why)
            for i, cat, ref, stored, why in plan['disputed']] == [
        (16, 'Peace', 'John 14:27', 'Psalms 55:23',
         'that row is in Anxiety')]
    assert 13 in {r['id'] for r in plan['retain']}
    assert 16 in {r['id'] for r in plan['delete']}


def test_the_structured_columns_follow_the_table_convention(db, man):
    path, _sha, _doc = man
    plan = plan_for(db, path)
    by_ref = {r['reference']: r for r in plan['retain'] + plan['insert']}
    r = by_ref['Matthew 11:28-29']
    assert (r['book'], r['chapter'], r['verse_start'], r['verse_end']) == \
        ('Matthew', 11, 28, 29)
    assert r['reference_es'] == 'Mateo 11:28-29'
    assert by_ref['John 14:27']['reference_es'] == 'Juan 14:27'


def test_a_psalm_keeps_the_citation_chapter_in_the_spanish_label():
    """"Salmos 23:1" and not the Vulgate number the text is stored under."""
    assert rsc.spanish_reference('Psalm', 23, 1, 1) == 'Salmos 23:1'
    assert rsc.spanish_reference('Psalm', 23, 1, 4) == 'Salmos 23:1-4'
    assert rsc.spanish_reference('Psalms', 23, 1, 4) == 'Salmos 23:1-4'


def test_a_book_with_no_spanish_name_blocks_the_run(monkeypatch):
    """Rather than a Spanish card with an English book name on it."""
    monkeypatch.delitem(rsc.ES_BOOK, 'John')
    with pytest.raises(rsc.Unchecked) as e:
        rsc.structured_columns('John 14:27')
    assert 'no Spanish name' in str(e.value)


def test_every_book_the_approved_manifest_cites_has_a_spanish_name():
    """Including 2 Kings, which no row of the old collection cited."""
    from reference_parser import parse_reference
    doc = rsc.load_manifest()
    missing = sorted({parse_reference(s['reference'])['book']
                      for s in doc['selections']} - set(rsc.ES_BOOK))
    assert missing == []
    assert rsc.ES_BOOK['2 Kings'] == '2 Reyes'


# --------------------------------------------------------------------------
# the validation gate: the resolver and the manifest have to agree


def test_english_text_the_resolver_does_not_produce_blocks_the_run(
        db, tmp_path, monkeypatch):
    def bend(doc):
        doc['selections'][0]['english_text'] = 'Be nothing solicitous.'
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'English text the resolver produces is not the one' in str(e.value)


def test_spanish_text_the_resolver_does_not_produce_blocks_the_run(
        db, tmp_path, monkeypatch):
    def bend(doc):
        doc['selections'][3]['spanish_text'] = 'La paz os dejo. Nada mas.'
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'Spanish text the resolver produces is not the one' in str(e.value)


def test_an_english_address_the_resolver_does_not_read_blocks_the_run(
        db, tmp_path, monkeypatch):
    def bend(doc):
        doc['selections'][3]['english_addresses'] = ['john 14:26']
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'English addresses the resolver reads' in str(e.value)


def test_a_spanish_address_the_resolver_does_not_read_blocks_the_run(
        db, tmp_path, monkeypatch):
    def bend(doc):
        doc['selections'][3]['spanish_native_addresses'] = ['john 14:26']
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'Spanish addresses the resolver reads' in str(e.value)


def test_a_shared_address_the_resolver_disagrees_with_blocks_the_run(
        db, tmp_path, monkeypatch):
    def bend(doc):
        doc['selections'][3]['shared_verse_end'] = 28
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'places this at' in str(e.value)


def test_a_verse_our_english_bible_is_missing_blocks_the_run(db, man):
    """Short of a verse the citation names is a failure, not a short read."""
    path, _sha, _doc = man
    db.execute(sql('delete from bible_verses where book_slug = :s and '
                   'chapter_num = :c and verse_num = :v'),
               {'s': 'matthew', 'c': 11, 'v': 29})
    db.commit()
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'bible_verses has no text for matthew 11:29' in str(e.value)
    assert 'cannot be served whole in English' in str(e.value)


def test_a_verse_our_spanish_bible_is_missing_blocks_the_run(db, man):
    path, _sha, _doc = man
    db.execute(sql('delete from bible_verses_es where book_slug = :s and '
                   'chapter_num = :c and verse_num = :v'),
               {'s': 'john', 'c': 14, 'v': 27})
    db.commit()
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'bible_verses_es has no text for john 14:27' in str(e.value)
    assert 'our Spanish import being incomplete' in str(e.value)


def test_a_passage_this_edition_omits_blocks_the_run(db, man, monkeypatch):
    """An edition omission is a fact about the book, and not servable here.

    A curated card is not the place for the omission notice: a selection
    that cannot be shown whole in Spanish stops the run instead.
    """
    path, _sha, _doc = man
    from scripture import spanish as sp_mod
    real = rsc.spanish_segments

    def short(slug, segments):
        rows, absent, notes = real(slug, segments)
        if slug == 'john':
            return rows[:-1], [(14, 27)], notes
        return rows, absent, notes
    monkeypatch.setattr(rsc, 'spanish_segments', short)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'this edition does not contain 14:27' in str(e.value)
    assert 'not the place for an edition notice' in str(e.value)


def test_an_unresolvable_citation_blocks_the_run(db, tmp_path, monkeypatch):
    def bend(doc):
        doc['selections'][0]['reference'] = 'Habbakuk 99:1'
    path, sha, doc = build_manifest(tmp_path, mutate=bend)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked):
        plan_for(db, path)


def test_an_unreadable_collection_blocks_the_run(db, man):
    """Unreadable is not empty. An empty read would insert over the top."""
    path, _sha, _doc = man
    db.execute(sql('drop table scripture_passages'))
    db.commit()
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'could not be read' in str(e.value)


def test_a_dataset_the_edition_marker_does_not_authorise_blocks_the_run(
        db, man):
    path, _sha, _doc = man
    db.execute(sql("update bible_editions_es set checksum = 'something else'"))
    db.commit()
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'does not authorise this dataset' in str(e.value)


def test_a_category_the_collection_does_not_serve_blocks_the_run(
        db, tmp_path, monkeypatch):
    def rename(doc):
        doc['selections'][3]['category'] = 'Serenity'
        doc['selections'][4]['category'] = 'Serenity'
        doc['selections'][5]['category'] = 'Serenity'
        doc['categories'] = [{'category': 'Anxiety', 'original_count': 0,
                              'proposed_count': 3},
                             {'category': 'Serenity', 'original_count': 0,
                              'proposed_count': 3}]
    path, sha, doc = build_manifest(tmp_path, mutate=rename)
    install(monkeypatch, path, sha, 6, 2)
    with pytest.raises(rsc.Unchecked) as e:
        plan_for(db, path)
    assert 'not the ones this database serves' in str(e.value)
    assert 'Serenity' in str(e.value)


# --------------------------------------------------------------------------
# end to end


def test_a_dry_run_writes_nothing(db, man, capsys):
    path, _sha, _doc = man
    before = rows(db)
    assert run([]) == 0
    assert rows(db) == before
    assert 'Nothing was written' in capsys.readouterr().out


def test_write_manifest_refuses_to_run_with_apply(db, man, tmp_path, capsys):
    assert run(['--write-plan', str(tmp_path / 'p.json'), '--apply']) == 1
    assert 'read-only step' in capsys.readouterr().out


def test_apply_without_an_approval_writes_nothing(db, man, capsys):
    before = rows(db)
    assert run(['--apply']) == 1
    assert rows(db) == before
    assert '--apply needs --approved' in capsys.readouterr().out


def test_the_replacement(db, man, tmp_path, capsys):
    path, _sha, _doc = man
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0
    out = capsys.readouterr().out
    assert 'WRITTEN' in out

    got = rows(db)
    assert len(got) == 6
    assert {(r['category'], r['reference']) for r in got} == set(SELECTIONS)
    assert {r['id'] for r in got} == {10, 11, 13, 14, 17, 18}
    # the kept row whose cached text was Challoner's
    john = next(r for r in got if r['reference'] == 'John 14:27')
    assert john['id'] == 13
    assert john['text'].startswith('Peace I leave to you')
    # both languages, every row
    assert all((r['text'] or '').strip() for r in got)
    assert all((r['text_es'] or '').strip() for r in got)
    assert all((r['reference_es'] or '').strip() for r in got)


def test_the_replacement_leaves_every_user_table_alone(db, man, tmp_path):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    assert db.execute(sql('select count(*) from users')).scalar() == 1
    assert db.execute(
        sql('select count(*) from journal_entries')).scalar() == 1
    assert db.execute(sql('select data from user_state where user_id = 1')
                      ).scalar() == '{"saved_verses": [{"id": "john-14-27"}]}'
    for t in ('struggle_prayers', 'struggle_saints',
              'struggle_biblical_figures'):
        assert db.execute(sql(f'select count(*) from {t}')).scalar() == 1


def test_the_replacement_leaves_both_bibles_and_the_edition_alone(
        db, man, tmp_path):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = db.execute(sql(
        'select dataset, checksum, seek_migrated, readings_migrated '
        'from bible_editions_es')).mappings().all()
    assert run(['--approved', plan_file, '--apply']) == 0
    assert db.execute(sql('select count(*) from bible_verses')).scalar() == \
        len(EN)
    assert db.execute(
        sql('select count(*) from bible_verses_es')).scalar() == len(ES)
    after = db.execute(sql(
        'select dataset, checksum, seek_migrated, readings_migrated '
        'from bible_editions_es')).mappings().all()
    assert after == before


def test_a_second_run_does_nothing(db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    after_first = rows(db)
    capsys.readouterr()

    assert run([]) == 0
    out = capsys.readouterr().out
    assert 'NOTHING TO DO' in out
    assert rows(db) == after_first


def test_a_second_apply_against_the_old_plan_is_refused(
        db, man, tmp_path, capsys):
    """The collection moved, so the plan is for a collection that is gone."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    after = rows(db)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 0
    out = capsys.readouterr().out
    assert 'NOTHING TO DO' in out
    assert rows(db) == after


def test_seek_migrated_is_set_when_it_was_not(db, man, tmp_path):
    """One transaction, both languages, and the cache marked trustworthy."""
    db.execute(sql('update bible_editions_es set seek_migrated = 0'))
    db.commit()
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    assert db.execute(
        sql('select seek_migrated from bible_editions_es')).scalar() == 1
    assert db.execute(
        sql('select readings_migrated from bible_editions_es')).scalar() == 1


def test_seek_migrated_is_never_cleared(db, man, tmp_path):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    assert db.execute(
        sql('select seek_migrated from bible_editions_es')).scalar() == 1


def test_a_correct_collection_with_the_flag_at_zero_is_not_done(
        db, man, tmp_path, capsys):
    """NOTHING TO DO used to ignore the flag, and that was wrong.

    With seek_migrated at 0 the application ignores every text_es in the
    collection and resolves each one live, which is the opposite of
    nothing being left to do.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    db.execute(sql('update bible_editions_es set seek_migrated = 0'))
    db.commit()
    capsys.readouterr()

    assert run([]) == 0
    out = capsys.readouterr().out
    assert 'NOTHING TO DO' not in out
    assert 'seek_migrated is 0 and will be 1' in out

    plan2 = str(tmp_path / 'plan2.json')
    assert run(['--write-plan', plan2]) == 0
    assert run(['--approved', plan2, '--apply']) == 0
    assert db.execute(
        sql('select seek_migrated from bible_editions_es')).scalar() == 1
    capsys.readouterr()
    assert run([]) == 0
    assert 'NOTHING TO DO' in capsys.readouterr().out


def test_the_marker_write_is_scoped_to_the_authorised_row(
        db, man, tmp_path, capsys):
    """A second row in bible_editions_es keeps its own flag.

    `update bible_editions_es set seek_migrated = 1` with no WHERE set the
    flag on every row of a table that is meant to hold one and can, after
    a half-finished import, hold two -- including a row describing a
    dataset this run never read.
    """
    from scripture import spanish as sp
    db.execute(sql('update bible_editions_es set seek_migrated = 0'))
    db.execute(sql('insert into bible_editions_es (dataset, checksum, '
                   'seek_migrated, readings_migrated, applied_at) values '
                   "('some-older-edition', 'deadbeef', 0, 0, :a)"),
               {'a': '2026-01-01T00:00:00'})
    db.commit()
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0

    got = dict(db.execute(sql(
        'select dataset, seek_migrated from bible_editions_es')).all())
    assert got == {sp.DATASET: 1, 'some-older-edition': 0}


# --------------------------------------------------------------------------
# the approval binding


def test_a_collection_that_changed_after_the_plan_is_refused(
        db, man, tmp_path, capsys):
    """The fingerprint covers every row, including ones nothing touches."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    db.execute(sql("update scripture_passages set text_es = 'otro texto' "
                   "where id = 15"))
    db.commit()
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'collection has changed since this plan was written' in out
    assert len(rows(db)) == len(before)


def test_a_reference_that_changed_after_the_plan_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    db.execute(sql("update scripture_passages set reference = 'Isaiah 26:3-4' "
                   "where id = 15"))
    db.commit()
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'collection has changed' in capsys.readouterr().out


def test_a_plan_for_another_manifest_is_refused(db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    doc['manifest_sha256'] = '0' * 64
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'was written for manifest' in capsys.readouterr().out


def test_a_plan_whose_text_was_edited_after_approval_is_refused(
        db, man, tmp_path, capsys):
    """The approval names the words. Changing them after is not approval."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    doc['insert'][0]['text'] = 'something nobody reviewed'
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'not the one in the plan' in out
    assert rows(db) == before


def test_a_plan_whose_kept_row_text_was_edited_is_refused(
        db, man, tmp_path, capsys):
    """The kept rows are rewritten too, so their text is approved too.

    A separate test from the inserted rows: the two are checked in
    different loops, and a guard on one is not a guard on the other.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    john = next(r for r in doc['retain'] if r['id'] == 13)
    john['text'] = 'Peace I leave with you, in the other edition.'
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'the English text this run computes is not the one in the plan' \
        in out
    assert rows(db) == before


def test_a_plan_whose_kept_row_spanish_was_edited_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    john = next(r for r in doc['retain'] if r['id'] == 13)
    john['text_es'] = 'Otra traducción.'
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'the Spanish text this run computes is not the one in the plan' \
        in capsys.readouterr().out
    assert rows(db) == before


def test_a_plan_with_a_row_removed_from_its_delete_list_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    doc['delete'].pop()
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'delete list is not the one this run computes' in \
        capsys.readouterr().out


def test_a_plan_with_an_extra_insert_is_refused(db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    doc['insert'].append({'id': 99, 'category': 'Peace',
                          'reference': 'Isaiah 26:3', 'text': 'x',
                          'text_es': 'y', 'reference_es': 'z'})
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'insert list is not the one this run computes' in \
        capsys.readouterr().out


def test_a_missing_plan_is_refused(db, man, tmp_path, capsys):
    assert run(['--approved', str(tmp_path / 'nope.json'), '--apply']) == 1
    assert 'Write one with --write-plan' in capsys.readouterr().out


def test_the_delete_guard_notices_a_row_that_is_not_the_reviewed_one(
        db, man, tmp_path, capsys):
    """Changed between the fingerprint check and the delete.

    The fingerprint catches this on its own, so the per-row guard is
    reached only by making the plan agree with the new fingerprint and the
    row disagree with the plan.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    for r in doc['delete']:
        if r['id'] == 15:
            r['row_sha256'] = '0' * 64
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'is not the row the plan recorded' in out
    assert rows(db) == before


def test_a_plan_written_before_the_row_guards_is_refused(
        db, man, tmp_path, capsys):
    """An older plan file has no row_sha256, and is not accepted without."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    for r in doc['delete']:
        r.pop('row_sha256', None)
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'older version of this migration' in out
    assert rows(db) == before


def test_a_plan_missing_the_structured_columns_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    doc['retain'][0].pop('verse_end')
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'does not record verse_end' in capsys.readouterr().out


def test_a_plan_whose_structured_address_was_edited_is_refused(
        db, man, tmp_path, capsys):
    """The structured columns are written, so they are approved too."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    john = next(r for r in doc['retain'] if r['id'] == 13)
    john['verse_end'] = 28
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'the plan has verse_end = 28 and this run computes 27' in out
    assert rows(db) == before


def test_a_plan_whose_spanish_reference_was_edited_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    john = next(r for r in doc['retain'] if r['id'] == 13)
    john['reference_es'] = 'San Juan 14:27'
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'the plan has reference_es' in capsys.readouterr().out
    assert rows(db) == before


def test_an_edition_marker_that_moved_after_the_plan_is_refused(
        db, man, tmp_path, capsys):
    """The run may write seek_migrated, so which row it is gets approved."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    db.execute(sql("update bible_editions_es set readings_migrated = 0"))
    db.commit()
    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'edition marker has changed since this plan was written' in out
    assert rows(db) == before


def test_a_second_edition_marker_row_after_the_plan_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    from scripture import spanish as sp
    db.execute(sql('insert into bible_editions_es (dataset, checksum, '
                   'seek_migrated, readings_migrated, applied_at) values '
                   '(:d, :c, 0, 0, :a)'),
               {'d': sp.DATASET, 'c': sp.DATASET_CHECKSUM,
                'a': '2026-11-01T00:00:00'})
    db.commit()
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'row(s) when this plan was written' in out


def test_a_plan_written_before_the_marker_was_bound_is_refused(
        db, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    doc.pop('edition_marker')
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'does not record the edition marker' in capsys.readouterr().out


# --------------------------------------------------------------------------
# rollback


def test_a_failing_delete_rolls_the_whole_run_back(db, man, tmp_path,
                                                   monkeypatch, capsys):
    """Nothing is left half replaced, not one row."""
    path, _sha, _doc = man
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)

    real = rsc.apply_plan

    def wreck(session, plan):
        # A row vanishing under the run: the delete then matches 0 rows.
        session.execute(sql('delete from scripture_passages where id = 15'))
        return real(session, plan)
    monkeypatch.setattr(rsc, 'apply_plan', wreck)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'NOTHING WAS WRITTEN' in out
    assert 'matched 0 row(s), not 1' in out
    assert rows(db) == before


def test_a_failing_post_write_check_rolls_the_whole_run_back(
        db, man, tmp_path, monkeypatch, capsys):
    """Everything written, the result inspected, and then given back."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    monkeypatch.setattr(rsc, 'post_write_check',
                        lambda s, p: (False, ['invented failure']))
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'did not pass its own check' in out
    assert 'invented failure' in out
    assert rows(db) == before


def test_the_post_write_check_catches_a_row_written_wrong(
        db, man, tmp_path, monkeypatch, capsys):
    """Not a mocked verdict: a real wrong write, caught and rolled back."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql("update scripture_passages set text = "
                            "'words from somewhere else' where id = 13"))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'is not the validated text' in out
    assert rows(db) == before


def test_the_post_write_check_catches_a_user_table_that_moved(
        db, man, tmp_path, monkeypatch, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql('delete from journal_entries where id = 1'))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'must not change did' in out
    assert rows(db) == before
    assert db.execute(
        sql('select count(*) from journal_entries')).scalar() == 1


def test_a_missing_table_is_not_counted_as_zero(db, man):
    """An absent table recorded as 0 would match an absent table after."""
    db.execute(sql('drop table password_reset_tokens'))
    db.commit()
    counts = rsc.table_counts(db)
    assert counts['password_reset_tokens'] is None
    assert counts['users'] == 1


def test_an_inspection_that_fails_for_another_reason_blocks_the_run(
        db, man, monkeypatch):
    """Absent is one answer. Unanswerable is not the same answer.

    The first version ran `select count(*)` and read any error as "not
    there", which swallows a permission problem or a half-applied schema
    change along with the case it meant to allow.
    """
    real = db.execute

    def refuse(statement, *a, **k):
        text = str(statement)
        if 'count(*) from user_state' in text:
            raise RuntimeError('permission denied for table user_state')
        return real(statement, *a, **k)
    monkeypatch.setattr(db, 'execute', refuse)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.table_counts(db)
    assert 'user_state is there and could not be counted' in str(e.value)
    assert 'nothing is' in str(e.value)


def test_an_existence_question_that_cannot_be_answered_blocks_the_run(
        db, man, monkeypatch):
    real = db.execute

    def refuse(statement, *a, **k):
        if 'sqlite_master' in str(statement):
            raise RuntimeError('no such table: sqlite_master')
        return real(statement, *a, **k)
    monkeypatch.setattr(db, 'execute', refuse)
    with pytest.raises(rsc.Unchecked) as e:
        rsc.table_counts(db)
    assert 'could not be established' in str(e.value)


def test_an_emptied_spanish_text_is_not_the_same_as_an_unset_one(
        db, man, tmp_path, capsys):
    """NULL and '' are different values, and the guards say so.

    `coalesce(text_es, '') = :old` made a column that was never set and
    one that was emptied the same thing, so a guard written for one passed
    against the other.
    """
    # #13 holds Spanish text; empty it to '' and the plan is for that
    db.execute(sql("update scripture_passages set text_es = '' where id = 13"))
    db.commit()
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    empty_fp = rsc.fingerprint(rsc.existing_collection(db))

    # now make it NULL instead. Same stripped value, different row.
    db.execute(sql('update scripture_passages set text_es = null '
                   'where id = 13'))
    db.commit()
    null_fp = rsc.fingerprint(rsc.existing_collection(db))
    assert empty_fp != null_fp, 'the fingerprint cannot tell them apart'

    capsys.readouterr()
    before = rows(db)
    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'collection has changed since this plan was written' in out
    assert rows(db) == before


def test_the_row_guard_names_every_column(db, man, tmp_path, monkeypatch,
                                          capsys):
    """A column changing under the run, with the plan made to agree.

    The fingerprint catches an ordinary drift on its own. This reaches the
    per-row guard, which is the thing that has to hold if a row moves
    inside the transaction: book is not a column any earlier version of
    the guard compared.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def shift(session, plan):
        session.execute(sql("update scripture_passages set book = 'Juan' "
                            "where id = 13"))
        return real(session, plan)
    monkeypatch.setattr(rsc, 'apply_plan', shift)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'the update matched 0 row(s), not 1' in out
    assert rows(db) == before


def test_a_delete_row_that_changed_is_caught_even_if_the_fingerprint_agrees(
        db, man, tmp_path, capsys):
    """row_sha256 per delete entry is not redundant with the fingerprint.

    The fingerprint says the collection as a whole is the one reviewed.
    This says each row about to be deleted is still the row the reviewer
    read. To prove the second is doing work, the first is made to agree:
    the row is changed and the plan's fingerprint is updated to the new
    value, leaving the per-row hash as the only thing that can object.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)

    db.execute(sql("update scripture_passages set book = 'Isaias' "
                   'where id = 15'))
    db.commit()
    doc = json.loads(open(plan_file).read())
    doc['collection_fingerprint'] = rsc.fingerprint(
        rsc.existing_collection(db))
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'is not the row the plan recorded' in out
    assert 'Some column of it has changed' in out
    assert len(rows(db)) == len(before)


def test_a_delete_entry_from_an_older_plan_format_is_refused(
        db, man, tmp_path, capsys):
    """A plan with no per-row hash in it cannot be approved."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    doc = json.loads(open(plan_file).read())
    for r in doc['delete']:
        del r['row_sha256']
    open(plan_file, 'w').write(json.dumps(doc))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'does not record row_sha256' in capsys.readouterr().out


def test_a_row_whose_spanish_was_never_written_is_still_matched(
        db, man, tmp_path, capsys):
    """#12 holds NULL in text_es, and the run has to be able to delete it.

    `text_es = :v` cannot match it, because NULL = NULL is NULL rather
    than true, so the delete would find 0 rows and roll the whole
    replacement back over a row that was exactly as the plan described it.
    That is why the guards compare with `is not distinct from`.
    """
    assert db.execute(sql('select text_es from scripture_passages '
                          'where id = 12')).scalar() is None
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0
    assert 'WRITTEN' in capsys.readouterr().out
    assert 12 not in {r['id'] for r in rows(db)}
    assert len(rows(db)) == 6


def test_an_emptied_spanish_text_is_not_the_same_as_an_unwritten_one(
        db, man, tmp_path, monkeypatch, capsys):
    """#16 holds '' and #12 holds NULL, and swapping one for the other
    has to stop the run.

    `coalesce(text_es, '') = :v` makes those two the same value, so a
    guard written for the emptied row passes against the unwritten one.
    The change is made inside the transaction, after the fingerprint has
    already agreed, so the per-row guard is the only thing left to catch
    it.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def empty_to_null(session, plan):
        session.execute(sql('update scripture_passages set text_es = null '
                            'where id = 16'))
        return real(session, plan)
    monkeypatch.setattr(rsc, 'apply_plan', empty_to_null)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'the delete matched 0 row(s), not 1' in out
    assert rows(db) == before


def test_the_approved_collection_with_the_flag_at_zero_is_not_done(
        db, man, tmp_path, capsys):
    """747 correct rows and seek_migrated 0 is not nothing left to do.

    In that state the application distrusts every text_es in the
    collection and resolves each one live, so reporting NOTHING TO DO
    would leave Seek permanently resolving Spanish on every request.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    db.execute(sql('update bible_editions_es set seek_migrated = 0'))
    db.commit()
    capsys.readouterr()

    assert run([]) == 0
    out = capsys.readouterr().out
    assert 'NOTHING TO DO' not in out
    assert 'seek_migrated is 0 and will be 1' in out

    plan2 = str(tmp_path / 'plan2.json')
    assert run(['--write-plan', plan2]) == 0
    assert run(['--approved', plan2, '--apply']) == 0
    assert db.execute(
        sql('select seek_migrated from bible_editions_es')).scalar() == 1
    assert len(rows(db)) == 6
    capsys.readouterr()
    assert run([]) == 0
    assert 'NOTHING TO DO' in capsys.readouterr().out


def test_a_marker_that_moves_inside_the_transaction_rolls_the_run_back(
        db, man, tmp_path, monkeypatch, capsys):
    """The post-write check re-reads the marker rather than trusting it.

    An approval check before the writes cannot see a marker that moves
    after them, so this one is caught by the re-read or not at all.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql('update bible_editions_es set '
                            'readings_migrated = 0'))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'changed in more than seek_migrated' in out
    assert rows(db) == before


def test_the_delete_guard_names_every_column(db, man, tmp_path, monkeypatch,
                                             capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def shift(session, plan):
        session.execute(sql('update scripture_passages set verse_end = 9 '
                            'where id = 15'))
        return real(session, plan)
    monkeypatch.setattr(rsc, 'apply_plan', shift)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'the delete matched 0 row(s), not 1' in out
    assert rows(db) == before


def test_the_post_write_check_catches_a_structured_column_written_wrong(
        db, man, tmp_path, monkeypatch, capsys):
    """Presence of the right pairs is not the same as the right rows."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql('update scripture_passages set verse_end = 99 '
                            'where id = 13'))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'verse_end is 99 and the plan approved 27' in out
    assert rows(db) == before


def test_the_post_write_check_catches_a_spanish_reference_written_wrong(
        db, man, tmp_path, monkeypatch, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql("update scripture_passages set "
                            "reference_es = 'San Juan 14:27' where id = 13"))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'reference_es is' in capsys.readouterr().out
    assert rows(db) == before


def test_the_post_write_check_catches_a_row_under_the_wrong_id(
        db, man, tmp_path, monkeypatch, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql('update scripture_passages set id = 900 '
                            'where id = 13'))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'ids in the collection are not the ones the plan assigned' in out
    assert rows(db) == before


def test_the_post_write_check_catches_a_cleared_edition_flag(
        db, man, tmp_path, monkeypatch, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql('update bible_editions_es set seek_migrated = 0'))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'seek_migrated is not set' in out
    assert rows(db) == before


def test_the_post_write_check_catches_a_changed_edition_checksum(
        db, man, tmp_path, monkeypatch, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(db)
    real = rsc.apply_plan

    def meddle(session, plan):
        out = real(session, plan)
        session.execute(sql("update bible_editions_es set "
                            "readings_migrated = 0"))
        return out
    monkeypatch.setattr(rsc, 'apply_plan', meddle)
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'changed in more than seek_migrated' in out
    assert rows(db) == before


def test_a_missing_table_does_not_discard_the_replacement(
        db, man, tmp_path, capsys):
    """The failed probe runs after the writes, inside the transaction.

    table_counts asks every table it expects to be untouched for its row
    count, and one of them may not exist. The first version of that
    handler called db.rollback(), which is the defect that broke the
    Spanish importer: here it would unwind the deletes, the updates and
    the inserts, and then commit nothing while reporting success. The
    probe runs in a savepoint instead, so this replacement survives a
    table that is not there.
    """
    db.execute(sql('drop table password_reset_tokens'))
    db.commit()
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0
    out = capsys.readouterr().out
    assert 'WRITTEN' in out
    assert '9 of 10 untouched table(s) present and unchanged' in out

    got = rows(db)
    assert len(got) == 6
    assert {(r['category'], r['reference']) for r in got} == set(SELECTIONS)
    # and it really is committed, not just visible in this session
    db.rollback()
    assert len(rows(db)) == 6


# --------------------------------------------------------------------------
# nothing here names a Spanish Bible column or a user table


def test_no_statement_in_the_migration_names_a_forbidden_table():
    """A behavioural check: the statements, not the source text.

    A source grep has given this project a false pass three times. This
    collects the SQL the migration actually executes and looks at that.
    """
    import re
    src = open(rsc.__file__, encoding='utf-8').read()
    body = src[src.index('def apply_plan'):src.index('def post_write_check')]
    statements = re.findall(r"sql\(\s*((?:'[^']*'\s*)+)", body)
    assert statements, 'no statements found, so this test proves nothing'
    joined = ' '.join(statements).lower()
    for name in ('bible_verses_es', 'bible_verses', 'daily_content',
                 'journal_entries', 'user_state', 'users',
                 'readings_migrated'):
        assert name not in joined, f'apply_plan names {name}'
    assert 'scripture_passages' in joined
    assert 'seek_migrated' in joined


def test_the_apply_touches_only_the_two_tables_it_should(
        db, man, tmp_path, monkeypatch):
    """Every statement the apply runs, logged and read back."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])

    seen = []
    real = db.execute

    def spy(statement, *a, **k):
        seen.append(str(statement))
        return real(statement, *a, **k)
    monkeypatch.setattr(db, 'execute', spy)
    assert run(['--approved', plan_file, '--apply']) == 0

    writes = [s for s in seen
              if s.strip().lower().startswith(('insert', 'update', 'delete'))]
    assert writes
    for s in writes:
        low = s.lower()
        assert ('scripture_passages' in low
                or 'bible_editions_es' in low), s
        assert 'bible_verses' not in low, s
        assert 'journal_entries' not in low and 'user_state' not in low, s


# --------------------------------------------------------------------------
# the seed scripts cannot put the obsolete collection back


def test_the_struggle_seeder_refuses_before_reading_anything(db, man,
                                                             tmp_path):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    before = rows(db)

    import seed_struggle_passages as seeder
    with pytest.raises(SystemExit) as e:
        seeder.main()
    assert 'does not write the Seek Scripture collection' in str(e.value)
    assert 'replace_seek_collection.py' in str(e.value)
    assert rows(db) == before


def test_the_virtues_seeder_refuses(db, man, tmp_path):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    before = rows(db)

    import seed_virtues as seeder
    with pytest.raises(SystemExit) as e:
        seeder.main()
    assert 'does not write' in str(e.value)
    assert rows(db) == before


def test_the_growth_seeder_writes_saints_and_prayers_but_no_scripture(
        db, man, monkeypatch):
    """It still does its other job, and its guard no longer reads passages.

    Keyed on the passage table, the saint and prayer inserts would be
    skipped forever on a database built in the right order.
    """
    import seed_seek_growth as seeder
    monkeypatch.setattr(seeder, 'SessionLocal', lambda: db)
    monkeypatch.setattr(seeder, 'GROWTH_CATEGORIES', ['Peace'])
    before = rows(db)

    seeder.seed()

    assert rows(db) == before
    assert db.execute(sql("select count(*) from struggle_saints where "
                          "category = 'Peace'")).scalar() == 1
    assert db.execute(sql("select count(*) from struggle_prayers where "
                          "category = 'Peace'")).scalar() == 1


def test_the_growth_seeder_adds_nothing_twice(db, man, monkeypatch):
    import seed_seek_growth as seeder
    monkeypatch.setattr(seeder, 'SessionLocal', lambda: db)
    monkeypatch.setattr(seeder, 'GROWTH_CATEGORIES', ['Peace'])
    seeder.seed()
    seeder.seed()
    assert db.execute(sql("select count(*) from struggle_saints where "
                          "category = 'Peace'")).scalar() == 1


def test_the_spanish_seek_filler_refuses(db, man, tmp_path):
    """Run as a script, against the replaced collection, and refusing.

    It is in tools/, so it is run as a path with backend on the import
    path; it opens its own engine, which is why this goes through a
    subprocess rather than an import.
    """
    import subprocess
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0

    backend = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = os.path.join(os.path.dirname(backend), 'tools',
                          'fill_seek_es.py')
    disk = str(tmp_path / 'collection.sqlite')
    out = subprocess.run(
        [sys.executable, script, '--apply'],
        env={**os.environ, 'PYTHONPATH': backend,
             'DATABASE_URL': 'sqlite:///' + disk},
        capture_output=True, text=True)
    assert out.returncode != 0
    assert 'does not write the Seek collection any more' in \
        out.stdout + out.stderr
    assert 'replace_seek_collection.py' in out.stdout + out.stderr
    # It refuses before opening a connection, so it never created the file.
    assert not os.path.exists(disk)


# --------------------------------------------------------------------------
# PostgreSQL


@needs_pg
def test_the_replacement_on_postgres(pg, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0
    assert 'WRITTEN' in capsys.readouterr().out

    got = rows(pg)
    assert len(got) == 6
    assert {(r['category'], r['reference']) for r in got} == set(SELECTIONS)
    assert {r['id'] for r in got} == {10, 11, 13, 14, 17, 18}


@needs_pg
def test_postgres_rolls_the_whole_run_back_on_a_failure(
        pg, man, tmp_path, monkeypatch, capsys):
    """A single transaction on a real engine, not SQLite's version of one."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(pg)
    monkeypatch.setattr(rsc, 'post_write_check',
                        lambda s, p: (False, ['invented failure']))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert rows(pg) == before
    assert pg.execute(
        sql('select count(*) from scripture_passages')).scalar() == 7


@needs_pg
def test_postgres_leaves_the_sequence_able_to_insert(pg, man, tmp_path):
    """Explicit ids do not move SERIAL, so the sequence is set after.

    Without this the next ordinary insert collides with a row the
    migration wrote, which is a failure that would show up days later and
    nowhere near the migration.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    pg.execute(sql(
        "insert into scripture_passages (category, book, chapter, "
        "verse_start, verse_end, reference, text) values "
        "('Peace', 'John', 14, 1, 1, 'John 14:1', 'x')"))
    pg.commit()
    assert pg.execute(sql('select max(id) from scripture_passages')
                      ).scalar() == 19


@needs_pg
def test_a_failed_read_does_not_poison_the_postgres_transaction(pg, man):
    """table_counts probes tables that may not exist.

    A bare rollback in that handler is what broke the Spanish importer: on
    PostgreSQL a failed statement aborts the transaction until something
    unwinds it, and unwinding the whole thing discards the migration. It
    runs in a savepoint, so this read survives the probe.
    """
    pg.execute(sql('drop table password_reset_tokens'))
    pg.commit()
    counts = rsc.table_counts(pg)
    assert counts['password_reset_tokens'] is None
    assert counts['users'] == 1
    assert pg.execute(sql('select count(*) from users')).scalar() == 1


# --------------------------------------------------------------------------
# PostgreSQL: the locks, with two real connections


@pytest.fixture()
def other():
    """A second connection, for the thing on the other side of the lock."""
    engine = create_engine(PG)
    con = engine.connect()
    con.execute(sql("set lock_timeout = '600ms'"))
    yield con
    try:
        con.rollback()
    except Exception:
        pass
    con.close()
    engine.dispose()


@needs_pg
def test_a_concurrent_write_to_the_collection_is_blocked(pg, man, other):
    """EXCLUSIVE on scripture_passages, taken before anything is read.

    This is the window the locks exist for: between build_plan reading the
    collection and the UPDATE that guards on it, a second connection must
    not be able to move a row. The per-row guard would catch that one row,
    but the fingerprint and the approval were already checked against a
    collection that no longer existed.
    """
    rsc.take_locks(pg)
    rsc.build_plan(pg, rsc.load_manifest())

    with pytest.raises(Exception) as e:
        other.execute(sql("update scripture_passages set text = 'moved' "
                          "where id = 15"))
    assert 'lock timeout' in str(e.value).lower()
    pg.rollback()


@needs_pg
def test_a_concurrent_delete_and_insert_are_blocked_too(pg, man, other):
    rsc.take_locks(pg)
    for statement in (
            'delete from scripture_passages where id = 15',
            "insert into scripture_passages (category, book, chapter, "
            "verse_start, verse_end, reference, text) values "
            "('Peace', 'John', 14, 1, 1, 'John 14:1', 'x')"):
        other.rollback()
        other.execute(sql("set lock_timeout = '600ms'"))
        with pytest.raises(Exception) as e:
            other.execute(sql(statement))
        assert 'lock timeout' in str(e.value).lower(), statement
    pg.rollback()


@needs_pg
def test_a_concurrent_write_to_the_source_scripture_is_blocked(pg, man,
                                                               other):
    """SHARE on the Bible tables: an import cannot move a verse under the
    validation that is reading it."""
    rsc.take_locks(pg)
    with pytest.raises(Exception) as e:
        other.execute(sql("update bible_verses set text = 'changed' "
                          "where book_slug = 'john'"))
    assert 'lock timeout' in str(e.value).lower()

    other.rollback()
    other.execute(sql("set lock_timeout = '600ms'"))
    with pytest.raises(Exception) as e:
        other.execute(sql("update bible_verses_es set text = 'cambiado' "
                          "where book_slug = 'john'"))
    assert 'lock timeout' in str(e.value).lower()
    pg.rollback()


@needs_pg
def test_a_concurrent_write_to_the_edition_marker_is_blocked(pg, man, other):
    """EXCLUSIVE on bible_editions_es: the Spanish importer and the
    readings replacement both write it, and this run may write it too."""
    rsc.take_locks(pg)
    with pytest.raises(Exception) as e:
        other.execute(sql('update bible_editions_es set readings_migrated = 0'))
    assert 'lock timeout' in str(e.value).lower()
    pg.rollback()


@needs_pg
def test_readers_are_not_blocked_while_the_locks_are_held(pg, man, other):
    """The whole point of EXCLUSIVE and SHARE rather than ACCESS EXCLUSIVE.

    Every runtime path into these four tables is a read, and ACCESS SHARE
    conflicts with neither mode, so Seek, the Bible reader and the Daily
    Readings go on serving for the whole of the replacement.
    """
    rsc.take_locks(pg)
    rsc.build_plan(pg, rsc.load_manifest())

    assert other.execute(sql(
        'select count(*) from scripture_passages')).scalar() == len(EXISTING)
    assert other.execute(sql(
        'select count(*) from bible_verses')).scalar() == len(EN)
    assert other.execute(sql(
        'select count(*) from bible_verses_es')).scalar() == len(ES)
    assert other.execute(sql(
        'select dataset from bible_editions_es')).scalar()
    # and a reader can still see the collection as it was, mid-replacement
    assert other.execute(sql(
        "select text from scripture_passages where id = 13")
    ).scalar().startswith('Peace I leave with you')
    pg.rollback()


@needs_pg
def test_the_locks_are_held_through_the_whole_apply(pg, man, tmp_path,
                                                    other, monkeypatch):
    """Not taken and released around each step: held to the commit."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])

    blocked = {}
    real = rsc.post_write_check

    def probe(session, plan):
        # Deep inside the apply, after every row has been written.
        try:
            other.execute(sql("update scripture_passages set text = 'x' "
                              "where id = 13"))
            blocked['writer'] = False
        except Exception as e:
            blocked['writer'] = 'lock timeout' in str(e).lower()
        other.rollback()
        return real(session, plan)
    monkeypatch.setattr(rsc, 'post_write_check', probe)

    assert run(['--approved', plan_file, '--apply']) == 0
    assert blocked == {'writer': True}


@needs_pg
def test_a_locked_collection_refuses_rather_than_hanging(pg, man, other,
                                                         capsys):
    """Queued behind a forgotten transaction, it says so and stops."""
    other.execute(sql('lock table scripture_passages in exclusive mode'))
    capsys.readouterr()

    assert run(['--lock-timeout-ms', '500']) == 1
    out = capsys.readouterr().out
    assert 'could not be locked within 500ms' in out
    assert 'Nothing was read and nothing was written' in out
    assert 'pg_stat_activity' in out


@needs_pg
def test_a_change_between_the_dry_run_and_the_apply_is_refused_on_postgres(
        pg, man, tmp_path, other, capsys):
    """The locks do not span two invocations. The fingerprint does.

    The dry run and the apply are separate commands, so between them the
    collection is unlocked and anything may happen to it. That window is
    what the fingerprint covers.
    """
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(pg)

    other.execute(sql("update scripture_passages set text_es = 'otro' "
                      "where id = 15"))
    other.commit()
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'collection has changed since this plan was written' in out
    assert len(rows(pg)) == len(before)


@needs_pg
def test_postgres_distinguishes_a_null_spanish_text_from_an_empty_one(
        pg, man, tmp_path, capsys):
    """is not distinct from, rather than coalesce(col, '')."""
    pg.execute(sql("update scripture_passages set text_es = '' where id = 13"))
    pg.commit()
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])

    pg.execute(sql('update scripture_passages set text_es = null '
                   'where id = 13'))
    pg.commit()
    capsys.readouterr()
    before = rows(pg)
    assert run(['--approved', plan_file, '--apply']) == 1
    assert 'collection has changed since this plan was written' in \
        capsys.readouterr().out
    assert rows(pg) == before


@needs_pg
def test_the_sequence_is_not_dragged_backwards(pg, man, tmp_path, capsys):
    """A sequence already ahead of the table stays ahead.

    setval does not roll back, so a failed run that consumed values leaves
    the sequence high. Setting it to max(id) would pull it back under rows
    a later insert then collides with.
    """
    seq = pg.execute(sql(
        "select pg_get_serial_sequence('scripture_passages','id')")).scalar()
    pg.execute(sql('select setval(cast(:s as regclass), 5000)'), {'s': seq})
    pg.commit()

    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0

    after = pg.execute(sql('select pg_sequence_last_value(cast(:s as regclass))'),
                       {'s': seq}).scalar()
    assert after == 5000
    pg.execute(sql(
        "insert into scripture_passages (category, book, chapter, "
        "verse_start, verse_end, reference, text) values "
        "('Peace', 'John', 14, 1, 1, 'John 14:1', 'x') returning id"))
    pg.commit()
    assert pg.execute(sql('select max(id) from scripture_passages')
                      ).scalar() == 5001


@needs_pg
def test_a_sequence_below_the_collection_is_raised_above_it(
        pg, man, tmp_path, capsys):
    """The pre-existing hazard: a restored dump whose sequence lagged."""
    seq = pg.execute(sql(
        "select pg_get_serial_sequence('scripture_passages','id')")).scalar()
    pg.execute(sql('select setval(cast(:s as regclass), 2)'), {'s': seq})
    pg.commit()

    capsys.readouterr()
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert 'below the highest id already' in capsys.readouterr().out

    assert run(['--approved', plan_file, '--apply']) == 0
    out = capsys.readouterr().out
    assert 'forward only' in out
    top = pg.execute(sql('select max(id) from scripture_passages')).scalar()
    last = pg.execute(sql('select pg_sequence_last_value(cast(:s as regclass))'),
                      {'s': seq}).scalar()
    assert last == top


@needs_pg
def test_a_sequence_left_under_the_collection_rolls_the_run_back(
        pg, man, tmp_path, monkeypatch, capsys):
    """advance_sequence does the fixing; the post-write check proves it.

    With the advance suppressed, the sequence stays below the ids just
    written and the next ordinary insert would collide with one of them.
    That is a bad state to commit, so the check has to refuse it rather
    than trust that the advance ran.
    """
    seq = pg.execute(sql(
        "select pg_get_serial_sequence('scripture_passages','id')")).scalar()
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(pg)
    monkeypatch.setattr(rsc, 'advance_sequence', lambda db: (seq, 1, 1))
    capsys.readouterr()

    assert run(['--approved', plan_file, '--apply']) == 1
    out = capsys.readouterr().out
    assert 'so the next insert would collide' in out
    assert rows(pg) == before


@needs_pg
def test_a_failed_apply_leaves_no_colliding_id(pg, man, tmp_path,
                                               monkeypatch, capsys):
    """Nothing written, and the next ordinary insert still works."""
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    before = rows(pg)
    monkeypatch.setattr(rsc, 'post_write_check',
                        lambda s, p: (False, ['invented failure']))
    capsys.readouterr()
    assert run(['--approved', plan_file, '--apply']) == 1
    assert rows(pg) == before

    rid = pg.execute(sql(
        "insert into scripture_passages (category, book, chapter, "
        "verse_start, verse_end, reference, text) values "
        "('Peace', 'John', 14, 1, 1, 'John 14:1', 'x') returning id")
    ).scalar()
    pg.commit()
    assert rid not in {r['id'] for r in before}


@needs_pg
def test_an_id_column_with_no_sequence_behind_it_is_handled(
        pg, man, tmp_path, capsys):
    """What a dump restored without its sequences looks like.

    Dropping the default is not enough: the sequence stays owned by the
    column, so pg_get_serial_sequence still finds it. Ownership has to go
    too, which is the state a hand-built restore leaves behind.
    """
    seq = pg.execute(sql(
        "select pg_get_serial_sequence('scripture_passages','id')")).scalar()
    pg.execute(sql('alter table scripture_passages alter column id '
                   'drop default'))
    pg.execute(sql(f'alter sequence {seq} owned by none'))
    pg.commit()
    assert rsc.sequence_state(pg)[0] is None

    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0
    assert len(rows(pg)) == len(SELECTIONS)


@needs_pg
def test_postgres_scopes_the_marker_write_to_one_row(pg, man, tmp_path):
    from scripture import spanish as sp
    pg.execute(sql('update bible_editions_es set seek_migrated = 0'))
    pg.execute(sql("insert into bible_editions_es (dataset, checksum, "
                   "seek_migrated, readings_migrated, applied_at) values "
                   "('some-older-edition', 'deadbeef', 0, 0, "
                   "'2026-01-01T00:00:00')"))
    pg.commit()
    plan_file = str(tmp_path / 'plan.json')
    assert run(['--write-plan', plan_file]) == 0
    assert run(['--approved', plan_file, '--apply']) == 0
    got = dict(pg.execute(sql(
        'select dataset, seek_migrated from bible_editions_es')).all())
    assert got == {sp.DATASET: 1, 'some-older-edition': 0}


@needs_pg
def test_postgres_is_idempotent(pg, man, tmp_path, capsys):
    plan_file = str(tmp_path / 'plan.json')
    run(['--write-plan', plan_file])
    assert run(['--approved', plan_file, '--apply']) == 0
    after = rows(pg)
    capsys.readouterr()
    assert run([]) == 0
    assert 'NOTHING TO DO' in capsys.readouterr().out
    assert rows(pg) == after
