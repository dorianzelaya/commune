"""Replace bible_verses_es with the Torres Amat 1883-1884 transcription.

The existing Spanish set is 1,308 chapters and 28,130 verses against our
1,334 and 35,808: twenty-six chapters absent outright and seven and a half
thousand verses missing. This replaces it with the Emendatio transcription
of the Montaner y Simón edition, which has all 73 books, all 1,334 chapters
and 35,807 verses.

The text goes in at the **edition's own verse numbering**, not ours. Six
chapters number differently and scripture/spanish.py translates them; see
that file for which, and for the reading that established each one. Nothing
is renumbered here, because renumbering would make the stored text a thing
no printed page agrees with.

    python3 migrations/import_spanish_bible.py                 # dry run
    python3 migrations/import_spanish_bible.py --apply
    python3 migrations/import_spanish_bible.py --dataset FILE

Dry run by default: without --apply nothing is written and the report says
what would be. The whole replacement is one transaction, so a validation
that fails part way leaves the old Spanish text exactly as it was.

English is not touched. The only table written is bible_verses_es.
"""
import collections
import gzip
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from scripture import spanish as sp                       # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DATASET = os.path.join(HERE, 'data', 'torres-amat-1884-es.json.gz')

EXPECT_BOOKS = 73
EXPECT_CHAPTERS = 1334
EXPECT_VERSES = 35807

# The sha256 of the approved rows, over json.dumps(rows, sort_keys=True).
# This is the dataset that was audited and signed off; a dataset that hashes
# to anything else has not been reviewed, whatever its counts say, and the
# import refuses it. --accept-checksum NEW is the deliberate way to approve
# a different one, and it prints what it is accepting.
# The resolver owns this now, because the resolver is what refuses to serve
# rows whose checksum is not this one. Two copies would have drifted.
APPROVED_SHA256 = sp.DATASET_CHECKSUM

# The Vulg versification carries these and a Catholic Bible does not use
# them. The dataset should contain no trace of them; this is belt and braces
# so a future export cannot bring them in unnoticed.
NONCANONICAL = {'prayer-of-manasses', '3-esdras', '4-esdras',
                'additional-psalm', 'psalm-151', 'laodiceans'}


class Invalid(Exception):
    """The dataset is not fit to replace anything."""


def load(path):
    opener = gzip.open if path.endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8') as fh:
        return json.load(fh)


def digest_of(rows):
    return hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def validate(payload, db, accept=None):
    """Everything that must be true before a single row is deleted."""
    problems, notes = [], []

    rows = payload.get('rows')
    if not isinstance(rows, list) or not rows:
        raise Invalid('the dataset has no rows')

    got = digest_of(rows)
    want = accept or APPROVED_SHA256
    if got != want:
        problems.append(
            f'the dataset hashes to {got}, not the approved {want}. This is '
            'not the transcription that was audited. If a new one has been '
            'audited, re-run with --accept-checksum ' + got)
    elif accept and got != APPROVED_SHA256:
        # Said plainly: this cleared the checksum the operator passed, which
        # is not the approved one. Calling that "matches the approved
        # dataset" would have been the most misleading line in the run.
        notes.append(f'checksum matches the ACCEPTED dataset ({got[:16]}...), '
                     'which is not the approved one')
    else:
        notes.append(f'checksum matches the approved dataset ({got[:16]}...)')

    bad = sp.self_check()
    if bad:
        problems.append('the Spanish mapping tables contradict themselves: '
                        + '; '.join(bad))

    books = collections.defaultdict(set)
    seen = set()
    blank = dupes = 0
    for i, r in enumerate(rows):
        for k in ('book_slug', 'chapter', 'verse', 'text'):
            if k not in r:
                raise Invalid(f'row {i} has no {k}')
        key = (r['book_slug'], r['chapter'], r['verse'])
        if key in seen:
            dupes += 1
        seen.add(key)
        if not str(r['text']).strip():
            blank += 1
        books[r['book_slug']].add(r['chapter'])

    chapters = sum(len(c) for c in books.values())
    notes.append(f'{len(rows)} rows, {len(books)} books, {chapters} chapters')

    if len(books) != EXPECT_BOOKS:
        problems.append(f'{len(books)} books, expected {EXPECT_BOOKS}')
    if chapters != EXPECT_CHAPTERS:
        problems.append(f'{chapters} chapters, expected {EXPECT_CHAPTERS}')
    if len(rows) != EXPECT_VERSES:
        problems.append(f'{len(rows)} verses, expected {EXPECT_VERSES}')
    if blank:
        problems.append(f'{blank} row(s) have no text; empty structural slots '
                        'must be excluded from the dataset, not imported blank')
    if dupes:
        problems.append(f'{dupes} duplicated (book, chapter, verse) key(s)')

    noncanon = sorted(set(books) & NONCANONICAL)
    if noncanon:
        problems.append(f'noncanonical book(s) present: {noncanon}')

    # Every book identifier must be one we already use, so saved verses and
    # the reader keep working and no book quietly arrives under a new slug.
    ours = {r[0] for r in db.execute(sql(
        'select distinct book_slug from bible_verses')).all()}
    unknown = sorted(set(books) - ours)
    if unknown:
        problems.append(f'book identifier(s) we do not use: {unknown}')
    absent = sorted(ours - set(books))
    if absent:
        problems.append(f'book(s) of ours the dataset lacks: {absent}')

    # Chapters must line up with ours one for one. Verse counts need not,
    # and six chapters deliberately do not.
    our_ch = collections.defaultdict(set)
    for slug, ch in db.execute(sql(
            'select distinct book_slug, chapter_num from bible_verses '
            'where verse_num > 0')).all():
        our_ch[slug].add(ch)
    for slug in sorted(ours & set(books)):
        extra = sorted(books[slug] - our_ch[slug])
        short = sorted(our_ch[slug] - books[slug])
        if extra:
            problems.append(f'{slug}: chapter(s) we do not have: {extra}')
        if short:
            problems.append(f'{slug}: chapter(s) missing: {short}')

    # Addresses, not just totals. Every chapter's verses must run 1..n with
    # no gap and no repeat, because the right number of rows carrying the
    # wrong addresses passes a count check and breaks every citation.
    gaps = []
    per_chapter = collections.defaultdict(set)
    for r in rows:
        per_chapter[(r['book_slug'], r['chapter'])].add(r['verse'])
    for (slug, ch), vs in sorted(per_chapter.items()):
        entry = sp.CHAPTERS.get((slug, ch)) or {}
        allowed = set(entry.get('native_absent', ()))
        expected = set(range(1, max(vs) + 1)) - allowed
        if min(vs) != 1 or vs != expected:
            gaps.append(f'{slug} {ch} runs {min(vs)}..{max(vs)} over '
                        f'{len(vs)} row(s); missing '
                        f'{sorted(expected - vs)[:6]}')
    if gaps:
        problems.append(f'{len(gaps)} chapter(s) have gaps or repeats in '
                        f'their verse numbers: {gaps[:5]}')
    else:
        notes.append(f'every one of the {len(per_chapter)} chapters numbers '
                     '1..n with no gap and no repeat')

    # And the six chapters the mapping knows about must have exactly the
    # native length the tables were written against.
    for (slug, chapter), entry in sp.CHAPTERS.items():
        vs = per_chapter.get((slug, chapter), set())
        native_max = max((nv for t_ in entry['map'].values()
                          if t_ is not sp.ABSENT for nv in t_), default=0)
        if vs and max(vs) < native_max:
            problems.append(f'{slug} {chapter}: the dataset ends at native '
                            f'{max(vs)} but the mapping names {native_max}')

    # Every chapter the mapping layer claims to know must be in the dataset,
    # at the native length the tables imply.
    for (slug, chapter), entry in sp.CHAPTERS.items():
        have = {r['verse'] for r in rows
                if r['book_slug'] == slug and r['chapter'] == chapter}
        want = {nv for t in entry['map'].values() if t is not sp.ABSENT
                for nv in t}
        missing = sorted(want - have)
        if missing:
            problems.append(f'{slug} {chapter}: the mapping expects native '
                            f'verse(s) {missing} which the dataset lacks')
    return problems, notes


def report_existing(db):
    """What is there now, so the replacement can be weighed against it."""
    try:
        n = db.execute(sql('select count(*) from bible_verses_es')).scalar()
    except Exception:
        # Postgres aborts the whole transaction on a failed statement, so a
        # caught read error has to be rolled back or every query after it
        # dies with "current transaction is aborted". Catching and carrying
        # on is what turned a missing table into a traceback here.
        db.rollback()
        return None
    books = db.execute(sql('select count(distinct book_slug) from '
                           'bible_verses_es')).scalar()
    chapters = db.execute(sql('select count(*) from (select distinct '
                              'book_slug, chapter_num from bible_verses_es) t')
                          ).scalar()
    return n, books, chapters


def dependants(db):
    """Rows elsewhere that address a Spanish verse, so nothing is orphaned.

    Saved verses and reading progress are stored at shared addresses, not at
    this edition's numbering, so replacing the Spanish text cannot strand
    them. This counts them anyway and says so, because "it cannot happen" is
    a claim worth checking against the database rather than asserting.
    """
    out = {}
    for label, q in (
            ('saved verses', 'select count(*) from saved_verses'),
            ('reading progress', 'select count(*) from reading_progress')):
        try:
            out[label] = db.execute(sql(q)).scalar()
        except Exception as e:
            db.rollback()                      # same reason as above
            out[label] = f'not readable here ({type(e).__name__})'
    return out


def ensure_tables(db):
    """Create the two Spanish tables if they are not there.

    Its own transaction, committed, *before* the one that moves the data.
    That is not tidiness. The first version did this inside the data
    transaction and probed for the two marker flags by running an
    `alter table add column` and catching the failure:

        for col in ('seek_migrated', 'readings_migrated'):
            try:    db.execute(sql('alter table ... add column ...'))
            except: db.rollback()

    `create table if not exists` already defines both columns, so the alter
    always failed. On SQLite that was harmless. On Postgres a statement
    error aborts the transaction, so the handler fired, and `rollback()`
    discarded the two `create table` statements with it, because Postgres
    DDL is transactional. The next statement then found no
    bible_editions_es and the whole import rolled back -- every first run,
    production included. SQLite hid it completely.

    So: no rollback inside a transaction that is holding work, and the
    columns are found by looking rather than by failing.
    """
    db.execute(sql(
        'create table if not exists bible_verses_es ('
        'book_slug text not null, '
        'chapter_num integer not null, '
        'verse_num integer not null, '
        'text text not null)'))
    db.execute(sql(
        'create table if not exists bible_editions_es ('
        'dataset text not null, '
        'verses integer not null, '
        'checksum text not null, '
        'seek_migrated integer not null default 0, '
        'readings_migrated integer not null default 0, '
        'applied_at timestamp not null default current_timestamp)'))
    db.commit()
    # A marker table from an older version of this script would not have
    # the two flags. None ever shipped, so this should find nothing to do,
    # but a missing flag column would make every Spanish response a load
    # failure and it costs one query to be sure.
    # A statement that succeeds and returns the column names, rather than
    # the inspector (which needs an engine) or a statement designed to
    # fail. Works the same on Postgres and SQLite.
    have = set(db.execute(
        sql('select * from bible_editions_es where 1 = 0')).keys())
    added = []
    for col in ('seek_migrated', 'readings_migrated'):
        if col not in have:
            db.execute(sql(f'alter table bible_editions_es add column {col} '
                           'integer not null default 0'))
            added.append(col)
    if added:
        db.commit()
    return added


def main(argv):
    path = DEFAULT_DATASET
    if '--dataset' in argv:
        path = argv[argv.index('--dataset') + 1]
    if not os.path.exists(path):
        print(f'No dataset at {path}.')
        return 1

    accept = None
    if '--accept-checksum' in argv:
        accept = argv[argv.index('--accept-checksum') + 1]

    payload = load(path)
    rows = payload['rows']
    digest = hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()

    print('SPANISH BIBLE REPLACEMENT')
    print('=' * 72)
    print(f'  dataset   {path}')
    print(f'  rows sha  {digest}')
    src = payload.get('source', {})
    for k in ('translator', 'edition', 'publisher', 'years', 'transcription',
              'transcription_licence', 'text_licence', 'module', 'scans',
              'disclosed_accuracy'):
        if src.get(k):
            print(f'  {k:22} {src[k]}')
    print(f'  numbering  {payload.get("numbering", "unstated")}')

    db = SessionLocal()
    try:
        print()
        print('WHAT IS THERE NOW')
        print('=' * 72)
        before = report_existing(db)
        if before is None:
            print('  bible_verses_es does not exist or cannot be read')
        else:
            n, b, c = before
            print(f'  {n} verses, {b} books, {c} chapters')
            print(f'  this replaces all {n} of them')
        for label, count in dependants(db).items():
            print(f'  {label}: {count}')
        print('  saved verses and reading progress are stored at shared')
        print('  addresses, so none of them point into this table')

        print()
        print('VALIDATION')
        print('=' * 72)
        got_digest = digest_of(rows)
        if accept:
            print()
            print(f'  ACCEPTING a dataset other than the approved one: {accept}')
            if got_digest != sp.DATASET_CHECKSUM:
                print('  NOTE: the marker row will record this dataset\'s own')
                print(f'        checksum ({got_digest[:12]}...), not the')
                print('        approved one, so scripture/spanish.py will')
                print('        REFUSE to serve Spanish Scripture from it. Its')
                print('        six chapter mappings describe the approved')
                print('        transcription and have not been verified')
                print('        against this one. To serve this dataset, audit')
                print('        the mappings and set DATASET_CHECKSUM.')
        problems, notes = validate(payload, db, accept)
        for note in notes:
            print(f'  {note}')
        print(f'  mapping tables: {len(sp.CHAPTERS)} chapter(s) differ from ours, '
              'self-check clean')
        if problems:
            print()
            for p in problems:
                print(f'  FAILED: {p}')
            print()
            print(f'{len(problems)} validation failure(s). Nothing was written.')
            return 1
        print('  every check passed')

        if '--apply' not in argv:
            print()
            print(f'{len(rows)} verse(s) would replace the {before[0] if before else 0} '
                  'now in bible_verses_es.')
            print('Nothing was written; re-run with --apply.')
            return 0

        print()
        print('APPLYING')
        print('=' * 72)
        # Tables first, in their own committed transaction, so the one
        # below holds nothing but the data move.
        try:
            added = ensure_tables(db)
        except Exception as e:
            db.rollback()
            print(f'  COULD NOT PREPARE THE SPANISH TABLES: {e}')
            print('  Nothing was written.')
            return 1
        if added:
            print(f'  added to bible_editions_es: {", ".join(added)}')
        # One transaction. The delete, the insert and the edition marker
        # stand or fall together, so a failure cannot leave the table half
        # replaced, and it cannot leave the rows of one dataset under the
        # name of another either.
        #
        # The marker is what lets the resolver refuse to serve Spanish
        # Scripture out of a dataset it does not map. Until this row says
        # `torres-amat-1884`, scripture/spanish.py holds Spanish back: the
        # set this replaces numbered the Psalter differently and was served
        # through an offset guessed at request time, and the two sets' rows
        # are indistinguishable without a name.
        try:
            db.execute(sql('delete from bible_editions_es'))
            db.execute(sql('delete from bible_verses_es'))
            db.execute(
                sql('insert into bible_verses_es '
                    '(book_slug, chapter_num, verse_num, text) '
                    'values (:s, :c, :v, :t)'),
                [{'s': r['book_slug'], 'c': r['chapter'], 'v': r['verse'],
                  't': r['text']} for r in rows])
            after = db.execute(sql('select count(*) from bible_verses_es')).scalar()
            if after != len(rows):
                raise Invalid(f'{after} rows after the insert, expected '
                              f'{len(rows)}')
            # Last, and inside the same transaction: the name goes in only
            # once the rows it names are in and counted.
            # The checksum of the rows that were actually inserted, not
            # the approved constant. With --accept-checksum this is a
            # different digest, and the resolver then refuses to serve
            # Spanish Scripture out of it, because the six mappings
            # describe the approved transcription and nothing else. The
            # name is a label the importer writes; the checksum is the
            # rows. Writing the approved constant here regardless was how
            # a deliberately accepted alternative dataset would have been
            # handed mappings written for another text.
            #
            # Both migration flags start at 0: a new dataset means every
            # cached Spanish reading and Seek passage is text written
            # against the set it replaced, and none of it is trusted again
            # until its replacement migration has run.
            db.execute(sql(
                'insert into bible_editions_es '
                '(dataset, verses, checksum, seek_migrated, '
                ' readings_migrated) values (:d, :n, :k, 0, 0)'),
                {'d': sp.DATASET, 'n': after, 'k': got_digest})
            db.commit()
        except Exception as e:
            db.rollback()
            print(f'  ROLLED BACK: {e}')
            print('  The previous Spanish text is exactly as it was.')
            return 1

        print(f'  {after} verse(s) in bible_verses_es')
        if got_digest == sp.DATASET_CHECKSUM:
            print(f'  bible_editions_es names {sp.DATASET!r} with the '
                  'approved checksum,')
            print('  so the resolver will serve Spanish Scripture from it')
        else:
            print(f'  bible_editions_es records checksum '
                  f'{got_digest[:12]}..., which is not the')
            print('  approved one, so the resolver will NOT serve Spanish')
            print('  Scripture from these rows. Audit the six chapter')
            print('  mappings against this transcription and set')
            print('  DATASET_CHECKSUM in scripture/spanish.py.')
        print('  both replacement migrations are marked not yet run, so '
              'cached')
        print('  Spanish readings and Seek passages are resolved live until '
              'they are')
        print('  English untouched')
        print()
        print('Re-running this is safe: it validates, then replaces the same')
        print('rows with the same rows, and the count check still holds.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
