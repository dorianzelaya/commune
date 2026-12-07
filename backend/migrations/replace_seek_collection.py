"""Replace the Seek collection with the approved 747 selections.

The curated collection grew by seeding: three scripts, each with its own
hand-written citation list, inserting whatever was not already there. It
ended at 1,237 rows whose only review was the list they came from. The
approved editorial manifest reduces it to 747 selections across the same 47
categories, and this replaces the collection with those.

    python3 migrations/replace_seek_collection.py                     # read-only
    python3 migrations/replace_seek_collection.py \\
        --write-plan migrations/approved-seek-collection.json         # read-only
    python3 migrations/replace_seek_collection.py \\
        --approved migrations/approved-seek-collection.json --apply

WHAT THE MANIFEST IS FOR, AND WHAT IT IS NOT
--------------------------------------------
It is a validation gate. Every word written to the database is read out of
bible_verses and bible_verses_es by the application's own resolvers, the
same ones the Bible reader and the Daily Readings use. The manifest's
english_text and spanish_text are then compared against what those
resolvers produced, and a single difference stops the run.

So the manifest cannot introduce Scripture of its own, and the resolvers
cannot quietly serve something nobody reviewed. Both have to agree, for all
747, in both languages, before anything is written.

The manifest is pinned by checksum. A different file -- even a
well-formed, plausible one -- is refused.

WHAT IT WILL NOT DO
-------------------
  - change, shorten, widen or substitute any selected citation. The 747
    references are written as the manifest has them.
  - write a word of Scripture that the manifest and the resolver do not
    agree on, character for character after Unicode normalisation and
    whitespace collapse.
  - write a passage that is short of a verse its citation asks for, that
    this Spanish edition does not fully contain, or that would carry an
    edition notice. Seek is a curated collection: a selection that cannot
    be served whole in both languages is not a selection, it is a defect,
    and it stops the run rather than being written with a notice in it.
  - leave the Spanish cache in a state the application distrusts. English
    and Spanish are written in the same statement, in one transaction.
  - touch bible_verses, bible_verses_es, the Spanish edition dataset or
    checksum, daily_content, or any user table.
  - write anything without --approved and --apply.

APPROVAL IS BOUND TO TWO THINGS
-------------------------------
The manifest's checksum, and a fingerprint of the existing collection --
every row's id, category, reference, both texts, both the Spanish reference
and the structured columns. The dry run records both in the plan. The apply
recomputes both and refuses if either moved, so a collection that changed
between the review and the apply cannot be replaced against a plan written
for the collection it used to be.

Safe to re-run. A database already holding the approved collection reports
nothing to do and writes nothing.
"""
import hashlib
import json
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from services import (resolved_segments, spanish_segments,    # noqa: E402
                      spanish_edition_state)                  # noqa: E402
from reference_parser import parse_reference               # noqa: E402
from scripture import spanish as sp                        # noqa: E402

# Seek citations are written in our own verse numbers with modern psalm
# chapter labels. That is a different convention from the lectionary's and
# from the Bible reader's, and reading them under the wrong one puts every
# psalm with a superscription a verse out.
SOURCE = 'seek_curated'

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'seek-collection-v3.json')

# The approved editorial manifest, v3. Pinned so that no other file can be
# passed to --manifest, however well-formed it is. v3 supersedes v2
# (08909be4...42eba9) and the original (46b7024e...4763ba); the difference
# is metadata and one English text corrected by the fused-word repair.
MANIFEST_SHA256 = \
    'b51cb4f5a8624674aad762edfc55a6e2af89acf5b9ce334338e13aace5dac1d6'

SELECTIONS = 747
CATEGORY_COUNT = 47

# The Spanish display name for each book, as Seek shows it. Taken from
# tools/fill_seek_es.py, which is what filled reference_es on the existing
# collection, so the Spanish reference reads the same way it does today.
#
# The names follow the citation as written rather than the Douay title, the
# same convention the English side uses: Seek cites "1 Kings 3:9" and the
# reader navigates to 3 Kings, and the Spanish says "1 Reyes 3:9" to match
# what the reader of the Spanish card sees above the text.
#
# "2 Kings" is new here. No row of the existing collection cites it, so
# tools/fill_seek_es.py never needed it; one of the 747 does.
ES_BOOK = {
    'Genesis': 'Génesis', 'Exodus': 'Éxodo', 'Leviticus': 'Levítico',
    'Numbers': 'Números', 'Deuteronomy': 'Deuteronomio', 'Joshua': 'Josué',
    'Judges': 'Jueces', '1 Samuel': '1 Samuel', '2 Samuel': '2 Samuel',
    '1 Kings': '1 Reyes', '2 Kings': '2 Reyes',
    '1 Chronicles': '1 Crónicas', '2 Chronicles': '2 Crónicas',
    'Ezra': 'Esdras', 'Nehemiah': 'Nehemías', 'Tobit': 'Tobías',
    'Judith': 'Judit', 'Esther': 'Ester', 'Job': 'Job',
    'Psalm': 'Salmos', 'Psalms': 'Salmos',
    'Proverbs': 'Proverbios', 'Ecclesiastes': 'Eclesiastés',
    'Song of Songs': 'Cantar de los Cantares',
    'Wisdom': 'Sabiduría', 'Sirach': 'Eclesiástico', 'Isaiah': 'Isaías',
    'Jeremiah': 'Jeremías', 'Lamentations': 'Lamentaciones',
    'Baruch': 'Baruc', 'Ezekiel': 'Ezequiel', 'Daniel': 'Daniel',
    'Hosea': 'Oseas', 'Joel': 'Joel', 'Amos': 'Amós',
    'Obadiah': 'Abdías', 'Jonah': 'Jonás', 'Micah': 'Miqueas',
    'Nahum': 'Nahúm', 'Habakkuk': 'Habacuc', 'Zephaniah': 'Sofonías',
    'Haggai': 'Ageo', 'Zechariah': 'Zacarías', 'Malachi': 'Malaquías',
    '1 Maccabees': '1 Macabeos', '2 Maccabees': '2 Macabeos',
    'Matthew': 'Mateo', 'Mark': 'Marcos', 'Luke': 'Lucas', 'John': 'Juan',
    'Acts': 'Hechos', 'Romans': 'Romanos', '1 Corinthians': '1 Corintios',
    '2 Corinthians': '2 Corintios', 'Galatians': 'Gálatas',
    'Ephesians': 'Efesios', 'Philippians': 'Filipenses',
    'Colossians': 'Colosenses', '1 Thessalonians': '1 Tesalonicenses',
    '2 Thessalonians': '2 Tesalonicenses', '1 Timothy': '1 Timoteo',
    '2 Timothy': '2 Timoteo', 'Titus': 'Tito', 'Philemon': 'Filemón',
    'Hebrews': 'Hebreos', 'James': 'Santiago', '1 Peter': '1 Pedro',
    '2 Peter': '2 Pedro', '1 John': '1 Juan', '2 John': '2 Juan',
    '3 John': '3 Juan', 'Jude': 'Judas', 'Revelation': 'Apocalipsis',
}

# Columns of scripture_passages this migration writes, in a fixed order, so
# the fingerprint, the row guards and the post-write check cannot drift
# apart from each other. Every one of them is compared before a row is
# written over or deleted, and every one is compared again afterwards.
ROW_COLUMNS = ('id', 'category', 'book', 'chapter', 'verse_start',
               'verse_end', 'reference', 'text', 'reference_es', 'text_es')

# The columns that identify the one authorised row of bible_editions_es.
# The table has no primary key -- the importer empties it and writes a
# single row -- so the row is named by everything it holds.
EDITION_COLUMNS = ('dataset', 'checksum', 'seek_migrated',
                   'readings_migrated', 'applied_at')

# The locks, in a fixed order, so two migrations reaching for the same
# tables queue rather than deadlock.
#
# EXCLUSIVE on scripture_passages blocks every writer -- INSERT, UPDATE and
# DELETE all take ROW EXCLUSIVE, which conflicts with it -- and blocks no
# reader, because ACCESS SHARE does not conflict. Nothing in the running
# application writes this table, so in practice it excludes another
# migration and nothing else: Seek goes on serving throughout.
#
# SHARE on the two Bible tables is the same bargain for the Scripture being
# read. An import cannot change a verse underneath the validation, and the
# Bible reader goes on reading.
#
# EXCLUSIVE on bible_editions_es because this transaction may write
# seek_migrated. A transaction already holding EXCLUSIVE can take the ROW
# EXCLUSIVE its own UPDATE needs -- a lock never conflicts with itself --
# while the Spanish importer and the readings replacement are held off.
LOCKS = (
    ('bible_editions_es', 'exclusive'),
    ('bible_verses', 'share'),
    ('bible_verses_es', 'share'),
    ('scripture_passages', 'exclusive'),
)

# How long to wait for them. Long enough for a slow commit to finish,
# short enough that a migration queued behind a forgotten open transaction
# says so instead of hanging until somebody notices.
LOCK_TIMEOUT_MS = 15000

# Tables that must come out of the run with exactly the row count they went
# in with. The user tables are the point: a collection replacement has no
# business touching an account, a journal entry or a saved-verse blob, and
# saying so is cheaper than trusting it.
UNTOUCHED = ('users', 'journal_entries', 'user_state',
             'password_reset_tokens', 'daily_content', 'bible_verses',
             'bible_verses_es', 'struggle_prayers', 'struggle_saints',
             'struggle_biblical_figures')

# Columns no statement in this migration may name. The Spanish Bible and
# the edition's identity are not this migration's business; seek_migrated
# is, and only ever to set it, which is why it is not on the list.
FORBIDDEN = ('bible_verses_es', 'bible_verses', 'daily_content',
             'readings_migrated', 'dataset', 'checksum',
             'journal_entries', 'user_state', 'users')


class Unchecked(Exception):
    """Something that has to be established could not be.

    Raised rather than reported, so an inability to check is an inability
    to proceed. The dry run refuses too: a scripted sequence has to stop
    here rather than at the apply.
    """


def norm(s):
    """The comparison form: NFC, whitespace collapsed, nothing else.

    Not a normaliser for storage. The text written is the resolver's own,
    byte for byte; this is only how it is compared with the manifest, so
    that a line break in a reviewed JSON string is not a mismatch while a
    changed word still is.
    """
    return unicodedata.normalize('NFC', ' '.join((s or '').split()))


def dialect(db):
    return db.bind.dialect.name


def null_safe(db):
    """The comparison operator that tells NULL apart from an empty string.

    `coalesce(col, '') = :v` was the first version of the row guards, and
    it is wrong in a way that matters: it makes a column that was never set
    and one that was emptied the same value, so a guard written for one
    passes against the other. These two operators compare NULL to NULL as
    equal, NULL to '' as different, and everything else as you would
    expect.
    """
    return 'is not distinct from' if dialect(db) == 'postgresql' else 'is'


def row_guard(db, columns, prefix):
    """`col is not distinct from :prefixcol and ...` for a whole row."""
    op = null_safe(db)
    return ' and '.join(f'{c} {op} :{prefix}{c}' for c in columns)


def row_params(row, columns, prefix):
    return {f'{prefix}{c}': row[c] for c in columns}


def take_locks(db, timeout_ms=LOCK_TIMEOUT_MS):
    """Hold the collection and its sources still for the whole run.

    Taken before anything is read, and held to the commit, so that the plan
    is built, the approval is checked, the rows are written and the result
    is verified against one state of the database rather than four. Without
    them a row could change between build_plan and the UPDATE that guards
    on it: the guard would catch that one row, but the fingerprint and the
    approval would already have been checked against a collection that no
    longer existed.

    Returns a line for the report. On SQLite there is nothing to take --
    a write transaction locks the file -- and that is what it says.
    """
    if dialect(db) != 'postgresql':
        return (f'{dialect(db)}: no table locks; a write transaction takes '
                'the whole database')
    try:
        # Before the first LOCK, or the timeout in the message below is a
        # claim about nothing: without it lock_timeout is 0 on a default
        # server and `lock table` waits for as long as the other
        # transaction stays open. SET LOCAL is a utility statement and
        # takes no bound parameter, hence the int().
        db.execute(sql(f'set local lock_timeout = {int(timeout_ms)}'))
        for table, mode in LOCKS:
            db.execute(sql(f'lock table {table} in {mode} mode'))
    except Exception as e:
        # Almost always another transaction holding one of these. Say which
        # tables were wanted and stop: waiting longer is not the operator's
        # decision to make silently.
        raise Unchecked(
            'the collection could not be locked within '
            f'{timeout_ms}ms ({type(e).__name__}: '
            f'{str(e).strip().splitlines()[0] if str(e).strip() else e}).\n'
            '  Something else is holding one of '
            + ', '.join(t for t, _m in LOCKS) + '.\n'
            '  Nothing was read and nothing was written. Find the open '
            'transaction:\n'
            "    select pid, state, query_start, left(query, 80) from "
            "pg_stat_activity\n"
            "     where state <> 'idle' order by query_start;")
    return ('postgresql: ' + ', '.join(f'{t} {m}' for t, m in LOCKS)
            + f'; lock_timeout {timeout_ms}ms. Readers are not blocked.')


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def text_sha256(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def row_sha256(row):
    """One row's every column, the same way `fingerprint` hashes them.

    NULL and the empty string hash differently, because they are not the
    same thing: a Spanish text that was never written and one that was
    emptied have to be told apart by a guard meant to protect either.
    """
    h = hashlib.sha256()
    for c in ROW_COLUMNS:
        v = row[c]
        h.update(b'\x00' if v is None else b'\x02')
        h.update(('' if v is None else str(v)).encode('utf-8'))
    return h.hexdigest()


# --------------------------------------------------------------------------
# the manifest


def load_manifest(path=None, expect=None, expect_selections=None,
                  expect_categories=None):
    """The approved manifest, or Unchecked.

    The checksum is checked before the file is parsed, and the shape after.
    Every structural claim the rest of the migration relies on is settled
    here: the count, the categories, the per-category counts, that no
    category cites the same reference twice, and that no two selections in
    one category read the same verse.

    The four expectations are arguments rather than call-time defaults so
    that a test can point the whole migration at a small manifest of its
    own without the pinning becoming decorative.
    """
    path = MANIFEST if path is None else path
    expect = MANIFEST_SHA256 if expect is None else expect
    expect_selections = (SELECTIONS if expect_selections is None
                         else expect_selections)
    expect_categories = (CATEGORY_COUNT if expect_categories is None
                         else expect_categories)
    if not os.path.exists(path):
        raise Unchecked(
            f'{path} is not there. The approved manifest ships with this '
            'migration; without it there is nothing to validate against.')
    got = file_sha256(path)
    if got != expect:
        raise Unchecked(
            f'{path} is not the approved manifest.\n'
            f'    expected sha256 {expect}\n'
            f'    this file is    {got}\n'
            '  The manifest is pinned deliberately. A file that looks right '
            'is not the one that was reviewed.')
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except ValueError as e:                       # pragma: no cover - pinned
        raise Unchecked(f'{path} is not JSON: {e}')

    for key in ('metadata', 'categories', 'selections'):
        if key not in data:
            raise Unchecked(f'{path} has no "{key}".')

    sel = data['selections']
    if len(sel) != expect_selections:
        raise Unchecked(f'{path} holds {len(sel)} selection(s), not '
                        f'{expect_selections}.')

    required = ('category', 'reference', 'english_text', 'spanish_text',
                'english_addresses', 'spanish_native_addresses',
                'shared_book_slug', 'shared_chapter', 'shared_verse_start',
                'shared_verse_end')
    for i, s in enumerate(sel):
        for key in required:
            if key not in s or s[key] is None or (
                    isinstance(s[key], (str, list)) and not s[key]):
                raise Unchecked(f'{path}: selection {i} has no {key}.')

    counts = {}
    for c in data['categories']:
        if c['category'] in counts:
            raise Unchecked(f'{path}: category {c["category"]!r} is listed '
                            'twice.')
        counts[c['category']] = c['proposed_count']
    if len(counts) != expect_categories:
        raise Unchecked(f'{path} lists {len(counts)} categories, not '
                        f'{expect_categories}.')

    actual = {}
    for s in sel:
        actual[s['category']] = actual.get(s['category'], 0) + 1
    if set(actual) != set(counts):
        only_sel = sorted(set(actual) - set(counts))
        only_cat = sorted(set(counts) - set(actual))
        raise Unchecked(
            f'{path}: the category list and the selections disagree. '
            f'selections only: {only_sel}; list only: {only_cat}')
    off = {k: (counts[k], actual[k]) for k in counts if counts[k] != actual[k]}
    if off:
        raise Unchecked(f'{path}: per-category counts disagree with the '
                        f'selections: {off}')
    if sum(counts.values()) != expect_selections:
        raise Unchecked(f'{path}: the per-category counts total '
                        f'{sum(counts.values())}, not {expect_selections}.')

    seen = set()
    for s in sel:
        key = (s['category'], s['reference'])
        if key in seen:
            raise Unchecked(f'{path}: {s["category"]} cites '
                            f'{s["reference"]!r} twice.')
        seen.add(key)

    overlaps = within_category_overlaps(sel)
    if overlaps:
        shown = '; '.join(f'{c}: {a} and {b} share {", ".join(v)}'
                          for c, a, b, v in overlaps[:4])
        raise Unchecked(f'{path}: {len(overlaps)} pair(s) of selections in '
                        f'one category read the same verse. {shown}')

    return data


def within_category_overlaps(selections):
    """Pairs in one category that read the same verse, English or Spanish.

    Two selections in one category quoting the same verse is a repeat in
    the pool a reader cycles through, not a defect in the Scripture, so it
    is checked here rather than left to be noticed on a topic page. Across
    categories it is deliberate and is not checked.
    """
    by = {}
    for s in selections:
        by.setdefault(s['category'], []).append(s)
    out = []
    for cat, rows in sorted(by.items()):
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                for field in ('english_addresses', 'spanish_native_addresses'):
                    shared = sorted(set(rows[i][field]) & set(rows[j][field]))
                    if shared:
                        out.append((cat, rows[i]['reference'],
                                    rows[j]['reference'], shared))
                        break
    return out


# --------------------------------------------------------------------------
# resolving, through the application's own resolvers


def english_for(db, reference):
    """(text, addresses) out of bible_verses, or Unchecked.

    Short of a verse the citation names is a failure, not a shorter
    passage: nothing downstream can tell a three-verse selection from one
    that lost its last three, and a curated collection is the last place
    that should be guessed at.
    """
    try:
        slug, segments = resolved_segments(reference, SOURCE)
    except Exception as e:
        raise Unchecked(f'{reference!r} does not resolve in English: '
                        f'{type(e).__name__}: {e}')
    out, used, missing = [], [], []
    for chapter, ranges in segments:
        for start, end in ranges:
            rows = db.execute(sql(
                'select verse_num, text from bible_verses '
                'where book_slug = :s and chapter_num = :c '
                'and verse_num between :a and :b and verse_num > 0 '
                'order by verse_num'),
                {'s': slug, 'c': chapter, 'a': start, 'b': end}
            ).mappings().all()
            got = {r['verse_num']: (r['text'] or '').strip() for r in rows}
            for v in range(start, end + 1):
                if got.get(v):
                    out.append(got[v])
                    used.append(f'{slug} {chapter}:{v}')
                else:
                    missing.append(f'{slug} {chapter}:{v}')
    if missing:
        raise Unchecked(
            f'{reference!r}: bible_verses has no text for '
            f'{", ".join(missing)}, so this selection cannot be served '
            'whole in English.')
    return ' '.join(out).strip(), used, slug, segments


def spanish_for(db, reference):
    """(text, addresses) out of bible_verses_es, or Unchecked.

    Three failure kinds, kept apart because they mean different things and
    all three stop the run:

        absent   this printed edition does not contain the verse. A fact
                 about an 1884 book, and a reason the selection is not
                 servable in Spanish -- not a reason to write a notice into
                 a curated card.
        missing  the mapping says the verse exists and bible_verses_es does
                 not have it. Our import, not the edition.
        notes    with nothing resolved: the citation did not map at all.
    """
    try:
        slug, segments = resolved_segments(reference, SOURCE)
    except Exception as e:
        raise Unchecked(f'{reference!r} does not resolve in Spanish: '
                        f'{type(e).__name__}: {e}')
    rows, absent, notes = spanish_segments(slug, segments)
    parts, used, missing = [], [], []
    for chapter, verse in rows:
        got = db.execute(sql(
            'select text from bible_verses_es where book_slug = :s '
            'and chapter_num = :c and verse_num = :v'),
            {'s': slug, 'c': chapter, 'v': verse}).scalar()
        if got and got.strip():
            parts.append(got.strip())
            used.append(f'{slug} {chapter}:{verse}')
        else:
            missing.append(f'{slug} {chapter}:{verse}')
    if missing:
        raise Unchecked(
            f'{reference!r}: bible_verses_es has no text for '
            f'{", ".join(missing)}. The mapping says those verses exist, '
            'so this is our Spanish import being incomplete rather than '
            'the edition being short. Import the Spanish Bible first.')
    if absent:
        where = ', '.join(f'{c}:{v}' for c, v in absent)
        raise Unchecked(
            f'{reference!r}: this edition does not contain {where}, so the '
            'selection cannot be served whole in Spanish. A curated card '
            'is not the place for an edition notice.')
    text = ' '.join(parts).strip()
    if not text:
        raise Unchecked(f'{reference!r} resolved to nothing in Spanish'
                        + (f': {"; ".join(notes[:2])}' if notes else '.'))
    return text, used


def structured_columns(reference):
    """(book, chapter, verse_start, verse_end) for the citation as written.

    The table's own convention, unchanged: `book` is the citation's book
    name, `chapter` is the citation's chapter -- modern psalm numbering,
    not the Vulgate number the text is stored under -- and the verse range
    is the citation's first and last. tools/fill_seek_es.py builds
    reference_es out of these four, so the Spanish label depends on them
    keeping the convention they have.
    """
    try:
        p = parse_reference(reference)
    except Exception as e:
        raise Unchecked(f'{reference!r} does not parse: '
                        f'{type(e).__name__}: {e}')
    book = p['book']
    if book not in ES_BOOK:
        raise Unchecked(
            f'{reference!r}: there is no Spanish name for {book!r}, so this '
            'selection would show an English book name on a Spanish card. '
            'Add it to ES_BOOK.')
    return (book, p['chapter'], p['verse_ranges'][0][0],
            p['verse_ranges'][-1][1])


def spanish_reference(book, chapter, verse_start, verse_end):
    """"Salmos 23:1-4". The formula tools/fill_seek_es.py used."""
    rng = (str(verse_start) if not verse_end or verse_end == verse_start
           else f'{verse_start}-{verse_end}')
    return f'{ES_BOOK[book]} {chapter}:{rng}'


# --------------------------------------------------------------------------
# the existing collection


def existing_collection(db):
    """Every row of scripture_passages, or Unchecked.

    An unreadable collection is not an empty one. Reporting it as empty
    would turn a broken database into a clean insert of 747 rows over the
    top of whatever is actually there.
    """
    cols = ', '.join(ROW_COLUMNS)
    try:
        rows = db.execute(sql(
            f'select {cols} from scripture_passages order by id')
        ).mappings().all()
    except Exception as e:
        raise Unchecked(
            f'scripture_passages could not be read ({type(e).__name__}: '
            f'{e}), so the collection being replaced is unknown and '
            'nothing is written.')
    return [dict(r) for r in rows]


def fingerprint(rows):
    """A checksum over the collection exactly as it stands.

    Every column this migration writes, every row, in id order. This is
    what binds an approval to a collection state: if any reference or any
    cached text has moved since the plan was written, this value moves with
    it and the apply refuses.

    Built out of the per-row hashes, so that NULL and the empty string
    separate here exactly as they do in the row guards. An earlier version
    hashed both as the same empty value, which left one way for a row to
    change without the fingerprint saying so.
    """
    h = hashlib.sha256()
    for r in sorted(rows, key=lambda r: r['id']):
        h.update(row_sha256(r).encode('ascii'))
        h.update(b'\x01')
    return h.hexdigest()


def edition_marker(db):
    """The one row of bible_editions_es this run is authorised against.

    The dataset and its checksum have to be the approved ones before a
    single Spanish word is read, let alone written: text resolved against
    one dataset and cached under the marker of another is the exact thing
    the marker exists to prevent.

    The whole row comes back, and the table's row count with it, because
    that is what scopes the write. `update bible_editions_es set
    seek_migrated = 1` with no WHERE sets the flag on every row of a table
    that is meant to hold one and could, after a half-finished import, hold
    two -- including a row describing a dataset this run never looked at.
    """
    ok, why, trusted = spanish_edition_state(db)
    if not ok:
        raise Unchecked(
            'the Spanish edition marker does not authorise this dataset, so '
            'no Spanish text may be resolved or cached: ' + why)
    cols = ', '.join(EDITION_COLUMNS)
    try:
        rows = db.execute(sql(
            f'select {cols} from bible_editions_es '
            'order by applied_at desc')).mappings().all()
    except Exception as e:
        raise Unchecked(f'bible_editions_es is unreadable '
                        f'({type(e).__name__}: {e}).')
    if not rows:                                  # pragma: no cover - ok above
        raise Unchecked('bible_editions_es is empty.')
    return dict(rows[0]), len(rows), 'seek' in trusted


# --------------------------------------------------------------------------
# the plan


def build_plan(db, man):
    """What the apply would do, and every check that has to pass first.

    Returns a dict. Raises Unchecked on anything unexpected, in the dry run
    as well as the apply.
    """
    rows = existing_collection(db)
    marker, marker_rows, _trusted = edition_marker(db)

    # The manifest's 47 categories have to be the application's 47. The
    # authority for that is the collection the application is serving right
    # now, not a list copied into this file: a category this migration
    # invented would get a topic page with no way to reach it, and one it
    # dropped would get a page that 404s.
    man_cats = {c['category'] for c in man['categories']}
    db_cats = {r['category'] for r in rows}
    if rows and man_cats != db_cats:
        raise Unchecked(
            'the manifest\'s categories are not the ones this database '
            'serves. manifest only: '
            f'{sorted(man_cats - db_cats)}; database only: '
            f'{sorted(db_cats - man_cats)}')

    # Exact (category, reference) matches keep their id. "Exact" is the
    # whole citation string: a row citing "Psalms 37:8-9" is not an exact
    # match for a selection citing "Psalm 37:8-9", and one citing
    # "Psalm 43:5-6" is a different passage from "Psalm 43:5". Those are
    # reported, and replaced rather than reused, because reusing the id of
    # a row that quotes a different range is relabelling and not
    # preservation. Nothing in the schema, the API or the client refers to
    # these ids, so this is tidiness, not a dependency.
    by_key = {}
    for r in rows:
        by_key.setdefault((r['category'], r['reference']), []).append(r)

    retain, insert, resolved = [], [], []
    kept_ids, next_id = set(), max((r['id'] for r in rows), default=0) + 1

    for s in man['selections']:
        cat, ref = s['category'], s['reference']
        etext, eaddr, slug, segments = english_for(db, ref)
        stext, saddr = spanish_for(db, ref)

        if norm(etext) != norm(s['english_text']):
            raise Unchecked(
                f'{cat} | {ref}: the English text the resolver produces is '
                'not the one the manifest approved.\n'
                f'    manifest: {norm(s["english_text"])[:120]}\n'
                f'    resolved: {norm(etext)[:120]}')
        if norm(stext) != norm(s['spanish_text']):
            raise Unchecked(
                f'{cat} | {ref}: the Spanish text the resolver produces is '
                'not the one the manifest approved.\n'
                f'    manifest: {norm(s["spanish_text"])[:120]}\n'
                f'    resolved: {norm(stext)[:120]}')
        if eaddr != list(s['english_addresses']):
            raise Unchecked(
                f'{cat} | {ref}: the English addresses the resolver reads '
                f'are {eaddr}, and the manifest approved '
                f'{list(s["english_addresses"])}.')
        if saddr != list(s['spanish_native_addresses']):
            raise Unchecked(
                f'{cat} | {ref}: the Spanish addresses the resolver reads '
                f'are {saddr}, and the manifest approved '
                f'{list(s["spanish_native_addresses"])}.')

        shared = (slug, segments[0][0], segments[0][1][0][0],
                  segments[-1][1][-1][1])
        want = (s['shared_book_slug'], s['shared_chapter'],
                s['shared_verse_start'], s['shared_verse_end'])
        if shared != want:
            raise Unchecked(
                f'{cat} | {ref}: the resolver places this at {shared} and '
                f'the manifest approved {want}.')

        book, chapter, vstart, vend = structured_columns(ref)
        ref_es = spanish_reference(book, chapter, vstart, vend)
        row = {'category': cat, 'book': book, 'chapter': chapter,
               'verse_start': vstart, 'verse_end': vend, 'reference': ref,
               'text': etext, 'reference_es': ref_es, 'text_es': stext}

        exact = by_key.get((cat, ref), [])
        if exact:
            # More than one row for one (category, reference) means the
            # collection already holds a duplicate. The lowest id is kept
            # and the rest are deleted with everything else that is not
            # retained, which is how 747 selections can retain more than
            # 747 rows' worth of ids.
            keep = min(exact, key=lambda r: r['id'])
            kept_ids.add(keep['id'])
            retain.append({**row, 'id': keep['id'], 'was': keep})
        else:
            insert.append({**row, 'id': next_id})
            next_id += 1
        resolved.append({'category': cat, 'reference': ref,
                         'text': etext, 'text_es': stext})

    delete = [r for r in rows if r['id'] not in kept_ids]
    disputed = id_claims(man, rows, kept_ids)

    # The collection as it should stand afterwards, every column of every
    # row. This is what the post-write check compares against: that the
    # right (category, reference) pairs are present is not the same claim
    # as that each of them is the right row, under the right id, with the
    # right structured address and the right Spanish reference.
    final = {}
    for r in retain + insert:
        final[r['id']] = {c: r[c] for c in ROW_COLUMNS}
    if len(final) != len(retain) + len(insert):    # pragma: no cover - ids
        raise Unchecked('two selections were assigned the same row id.')

    before = table_counts(db)
    seq, seq_last, seq_top = sequence_state(db)
    return {
        'manifest_sha256': MANIFEST_SHA256,
        'collection_fingerprint': fingerprint(rows),
        'existing_rows': len(rows),
        'selections': len(man['selections']),
        'marker': marker,
        'marker_rows': marker_rows,
        'seek_migrated_before': bool(marker['seek_migrated']),
        'retain': retain,
        'insert': insert,
        'delete': delete,
        'final': final,
        'disputed': disputed,
        'resolved': resolved,
        'counts_before': before,
        'sequence': seq,
        'sequence_last': seq_last,
        'sequence_top': seq_top,
        'category_counts': {c['category']: c['proposed_count']
                            for c in man['categories']},
    }


def id_claims(man, rows, kept_ids):
    """Where the manifest's claimed row ids and the live collection differ.

    Each selection records the ids the manifest believes hold that exact
    (category, reference). That is a claim about a database, made
    elsewhere, so it is checked rather than used: the ids kept are the ones
    this collection actually matches on the whole citation string.

    The two disagree in a way worth naming. Some claimed rows cite a psalm
    range a verse wider than the selection -- the collection was seeded
    with psalm citations deliberately widened to absorb the Douay
    superscription shift, and a few of the 747 narrow them back -- and some
    say "Psalms" where the selection says "Psalm". Those are not exact
    matches, and reusing their ids would relabel a row that quotes
    something else rather than preserve one that quotes the same thing.
    """
    by_id = {r['id']: r for r in rows}
    out = []
    for s in man['selections']:
        for i in s.get('existing_exact_reference_ids') or ():
            if i in kept_ids:
                continue
            r = by_id.get(i)
            if r is None:
                why = 'no such row in this collection'
                stored = '-'
            elif r['category'] != s['category']:
                why = f'that row is in {r["category"]}'
                stored = r['reference']
            else:
                stored = r['reference']
                a = stored.replace('Psalms ', 'Psalm ')
                b = s['reference'].replace('Psalms ', 'Psalm ')
                why = ('the same passage, cited as "Psalms"'
                       if a == b else
                       'a different verse range, so a different passage')
            out.append((i, s['category'], s['reference'], stored, why))
    return out


def table_exists(db, name):
    """Whether this table is there, or Unchecked if that cannot be settled.

    Asked rather than inferred from a failure. The first version of
    table_counts ran `select count(*)` and treated any error as "not
    there", which quietly swallows a permission problem, a typo and a
    half-applied schema change along with the one case it meant to allow.
    Neither query below errors on a table that simply does not exist.
    """
    try:
        if dialect(db) == 'postgresql':
            return db.execute(sql('select to_regclass(:n) is not null'),
                              {'n': name}).scalar() is True
        return bool(db.execute(sql(
            "select count(*) from sqlite_master where type = 'table' "
            "and name = :n"), {'n': name}).scalar())
    except Exception as e:
        raise Unchecked(
            f'whether {name} exists could not be established '
            f'({type(e).__name__}: {e}), so this run cannot say afterwards '
            'that the table came out unchanged. Nothing is written.')


def table_counts(db):
    """Row counts for the tables that must come out unchanged.

    A table that is genuinely not there is recorded as absent rather than
    as zero, so a missing table cannot pass the after-comparison by
    matching a zero the before-read invented. Anything else that goes wrong
    raises: an inspection this run cannot complete is not an inspection it
    may skip.
    """
    out = {}
    for t in UNTOUCHED:
        if not table_exists(db, t):
            out[t] = None
            continue
        try:
            out[t] = db.execute(sql(f'select count(*) from {t}')).scalar()
        except Exception as e:
            raise Unchecked(
                f'{t} is there and could not be counted '
                f'({type(e).__name__}: {e}). This run has to be able to say '
                'afterwards that it came out unchanged, so nothing is '
                'written.')
    return out


def sequence_state(db):
    """(sequence name, its last value, the collection's highest id).

    None for the name when the id column has no sequence behind it, which
    is what a dump restored without its sequences looks like.
    """
    top = db.execute(sql('select max(id) from scripture_passages')).scalar()
    if dialect(db) != 'postgresql':
        return None, None, top
    seq = db.execute(sql(
        "select pg_get_serial_sequence('scripture_passages', 'id')")).scalar()
    if not seq:
        return None, None, top
    last = db.execute(sql('select pg_sequence_last_value(cast(:s as regclass))'),
                      {'s': seq}).scalar()
    return seq, last, top


def advance_sequence(db):
    """Move the id sequence past the rows just written, never backwards.

    The inserts carry explicit ids, so the sequence has not moved and the
    next ordinary insert would collide with one of them. setval fixes that,
    and it takes `greatest` of where the sequence is and the highest id,
    for two reasons.

    Sequences are outside the transaction: a setval does not roll back. So
    a run that fails after this point leaves the sequence where it put it,
    and the only safe direction to leave it is forward -- ids skipped cost
    nothing, ids reused collide. And a sequence already ahead of the table,
    which is what a failed run that consumed values leaves behind, must not
    be dragged back under them.

    Returns (name, before, after) or (None, None, None) when there is no
    sequence to move.
    """
    seq, before, top = sequence_state(db)
    if seq is None:
        return None, None, None
    want = max(before or 1, top or 1)
    db.execute(sql('select setval(cast(:s as regclass), :v)'), {'s': seq, 'v': want})
    _s, after, _t = sequence_state(db)
    return seq, before, after


def already_done(plan):
    """True when there is nothing at all left for this run to write.

    The collection has to be the approved one *and* the edition marker has
    to say its cached Spanish may be served. The first version only looked
    at the rows, so a database holding all 747 correctly with
    seek_migrated at 0 reported NOTHING TO DO -- and in that state the
    application ignores every text_es in the collection and resolves each
    one live, which is the opposite of nothing being left to do.
    """
    if not plan['seek_migrated_before']:
        return False
    if plan['insert'] or plan['delete']:
        return False
    for r in plan['retain']:
        was = r['was']
        for c in ROW_COLUMNS:
            if c in ('text', 'text_es'):
                if norm(r[c]) != norm(was[c]):
                    return False
            elif r[c] != was[c]:
                return False
    return True


# --------------------------------------------------------------------------
# the plan file


def write_plan(path, plan):
    """The reviewable record of what the apply would do."""
    doc = {
        'reviewed': 'Seek collection replacement: 1,237 curated rows '
                    'replaced by the approved 747 selections',
        'note': 'Read this before passing it to --approved. Every word of '
                'Scripture in it came out of bible_verses and '
                'bible_verses_es through the application resolvers and '
                'matched the approved manifest exactly.',
        'manifest': os.path.basename(MANIFEST),
        'manifest_sha256': plan['manifest_sha256'],
        'collection_fingerprint': plan['collection_fingerprint'],
        'existing_rows': plan['existing_rows'],
        'selections': plan['selections'],
        'seek_migrated_before': plan['seek_migrated_before'],
        'edition_marker': {k: str(v) for k, v in plan['marker'].items()},
        'edition_marker_rows': plan['marker_rows'],
        'id_sequence': plan['sequence'],
        'id_sequence_last_value': plan['sequence_last'],
        'highest_existing_id': plan['sequence_top'],
        'retain': [{'id': r['id'], 'category': r['category'],
                    'reference': r['reference'],
                    'book': r['book'], 'chapter': r['chapter'],
                    'verse_start': r['verse_start'],
                    'verse_end': r['verse_end'],
                    'text': r['text'], 'text_es': r['text_es'],
                    'reference_es': r['reference_es'],
                    # the whole row as it stands now, so the approval is
                    # bound to every column and not only to the two texts
                    'row_was_sha256': row_sha256(r['was']),
                    'text_was_sha256': text_sha256(r['was']['text']),
                    'text_es_was_sha256': text_sha256(r['was']['text_es']),
                    'text_changes': norm(r['text']) != norm(r['was']['text']),
                    'text_es_changes':
                        norm(r['text_es']) != norm(r['was']['text_es']),
                    'other_columns_change': any(
                        r[c] != r['was'][c] for c in ROW_COLUMNS
                        if c not in ('text', 'text_es'))}
                   for r in plan['retain']],
        'insert': [{'id': r['id'], 'category': r['category'],
                    'reference': r['reference'],
                    'book': r['book'], 'chapter': r['chapter'],
                    'verse_start': r['verse_start'],
                    'verse_end': r['verse_end'],
                    'text': r['text'], 'text_es': r['text_es'],
                    'reference_es': r['reference_es']}
                   for r in plan['insert']],
        'delete': [{'id': r['id'], 'category': r['category'],
                    'reference': r['reference'],
                    'row_sha256': row_sha256(r),
                    'text_sha256': text_sha256(r['text']),
                    'text_es_sha256': text_sha256(r['text_es'])}
                   for r in plan['delete']],
        'manifest_id_claims_not_kept': [
            {'claimed_id': i, 'category': c, 'selection_reference': ref,
             'stored_reference': stored, 'why': why}
            for i, c, ref, stored, why in plan['disputed']],
    }
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
    return doc


def load_approval(path, plan):
    """(ok, why) for an approval file against the plan this run computed.

    Both bindings are checked here, and both are recomputed from the live
    database rather than read back out of the file: the file says what was
    reviewed, the database says what is there now, and they have to agree.
    """
    try:
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
    except OSError as e:
        return False, (f'{path}: {e.strerror}. Write one with --write-plan, '
                       'read it, then pass it here.')
    except ValueError as e:
        return False, f'{path} is not a plan file: {e}'

    for key in ('manifest_sha256', 'collection_fingerprint', 'retain',
                'insert', 'delete'):
        if key not in doc:
            return False, f'{path} has no "{key}".'

    if doc['manifest_sha256'] != plan['manifest_sha256']:
        return False, (
            f'{path} was written for manifest '
            f'{doc["manifest_sha256"][:16]}... and this run is using '
            f'{plan["manifest_sha256"][:16]}...')
    if doc['collection_fingerprint'] != plan['collection_fingerprint']:
        return False, (
            'the collection has changed since this plan was written.\n'
            f'    the plan was reviewed against {doc["collection_fingerprint"]}\n'
            f'    the database now fingerprints {plan["collection_fingerprint"]}\n'
            '  Some reference or cached text has moved. Re-run the dry run '
            'and read the new plan.')

    # The plan has to describe this run's work, row for row. A matching
    # fingerprint says the collection has not moved; this says the plan is
    # for the same work, so an approval written against a different
    # manifest revision with the same checksum claim cannot be reused.
    for name in ('retain', 'insert', 'delete'):
        want = {(r['id'], r['category'], r['reference'])
                for r in plan[name]}
        got = {(r['id'], r['category'], r['reference']) for r in doc[name]}
        if want != got:
            missing = sorted(want - got)[:3]
            extra = sorted(got - want)[:3]
            return False, (
                f'{path}: the {name} list is not the one this run computes '
                f'({len(got)} entries against {len(want)}). '
                f'not in the plan: {missing}; not in this run: {extra}')

    # Every column of every row that will be written, not only its two
    # texts: the structured address and the Spanish reference are written
    # too, so they are approved too.
    for name in ('retain', 'insert'):
        for r in doc[name]:
            key = (r['id'], r['category'], r['reference'])
            mine = next(x for x in plan[name]
                        if (x['id'], x['category'], x['reference']) == key)
            for c in ('text', 'text_es'):
                if norm(r.get(c)) != norm(mine[c]):
                    lang = 'English' if c == 'text' else 'Spanish'
                    return False, (
                        f'#{r["id"]} {r["reference"]}: the {lang} text this '
                        'run computes is not the one in the plan.')
            for c in ('book', 'chapter', 'verse_start', 'verse_end',
                      'reference_es'):
                if c not in r:
                    return False, (f'{path}: entry #{r["id"]} does not '
                                   f'record {c}, so it was written by an '
                                   'older version of this migration. Write '
                                   'a new plan.')
                if r[c] != mine[c]:
                    return False, (
                        f'#{r["id"]} {r["reference"]}: the plan has {c} = '
                        f'{r[c]!r} and this run computes {mine[c]!r}.')

    # And the rows about to be deleted have to still be the rows the plan
    # was read against, column for column.
    for r in doc['delete']:
        key = (r['id'], r['category'], r['reference'])
        mine = next(x for x in plan['delete']
                    if (x['id'], x['category'], x['reference']) == key)
        if 'row_sha256' not in r:
            return False, (f'{path}: the delete entry for #{r["id"]} does '
                           'not record row_sha256, so it was written by an '
                           'older version of this migration. Write a new '
                           'plan.')
        if r['row_sha256'] != row_sha256(mine):
            return False, (f'#{r["id"]} {r["reference"]}: the row about to '
                           'be deleted is not the row the plan recorded. '
                           'Some column of it has changed.')

    # The edition marker is part of the approved state: the run may write
    # its seek_migrated, so which row it is, and what it says, is reviewed.
    want = doc.get('edition_marker')
    if want is None:
        return False, (f'{path} does not record the edition marker, so it '
                       'was written by an older version of this migration. '
                       'Write a new plan.')
    got = {k: str(v) for k, v in plan['marker'].items()}
    if want != got:
        moved = {k: (want.get(k), got.get(k))
                 for k in set(want) | set(got) if want.get(k) != got.get(k)}
        return False, ('the Spanish edition marker has changed since this '
                       f'plan was written: {moved}')
    if doc.get('edition_marker_rows') != plan['marker_rows']:
        return False, (
            f'bible_editions_es held {doc.get("edition_marker_rows")} row(s) '
            f'when this plan was written and holds {plan["marker_rows"]} now.')
    return True, ''


# --------------------------------------------------------------------------
# the apply


def apply_plan(db, plan):
    """Do the plan, in one transaction, or raise and write nothing.

    Order is deletes, then updates, then inserts. Deleting first frees the
    collection of everything that is not retained before anything is added,
    so a (category, reference) that moves between two selections cannot
    collide with itself mid-run.
    """
    # Both guards name every column of the row as it stands, with the
    # values exactly as the columns hold them -- not the stripped forms,
    # and with NULL told apart from an empty string. A guard that compares
    # something other than what is in the row is not guarding that row.
    guard = row_guard(db, ROW_COLUMNS, 'old_')

    for r in plan['delete']:
        res = db.execute(
            sql(f'delete from scripture_passages where {guard}'),
            row_params(r, ROW_COLUMNS, 'old_'))
        if res.rowcount != 1:
            raise RuntimeError(
                f'#{r["id"]} {r["category"]} | {r["reference"]}: the delete '
                f'matched {res.rowcount} row(s), not 1. The collection '
                'changed under this run, so all of it is rolled back.')

    written = [c for c in ROW_COLUMNS if c != 'id']
    assignment = ', '.join(f'{c} = :new_{c}' for c in written)
    for r in plan['retain']:
        params = row_params(r, written, 'new_')
        params.update(row_params(r['was'], ROW_COLUMNS, 'old_'))
        res = db.execute(
            sql(f'update scripture_passages set {assignment} where {guard}'),
            params)
        if res.rowcount != 1:
            raise RuntimeError(
                f'#{r["id"]} {r["category"]} | {r["reference"]}: the update '
                f'matched {res.rowcount} row(s), not 1, so the whole run is '
                'rolled back.')

    for r in plan['insert']:
        res = db.execute(sql(
            'insert into scripture_passages '
            '(id, category, book, chapter, verse_start, verse_end, '
            ' reference, text, reference_es, text_es) values '
            '(:id, :cat, :book, :ch, :vs, :ve, :ref, :text, :ref_es, '
            ' :text_es)'),
            {'id': r['id'], 'cat': r['category'], 'book': r['book'],
             'ch': r['chapter'], 'vs': r['verse_start'],
             've': r['verse_end'], 'ref': r['reference'], 'text': r['text'],
             'ref_es': r['reference_es'], 'text_es': r['text_es']})
        if res.rowcount != 1:                     # pragma: no cover - raises
            raise RuntimeError(
                f'#{r["id"]} {r["reference"]}: the insert wrote '
                f'{res.rowcount} row(s), not 1.')

    # English and Spanish went in together, in the statements above, so the
    # collection is never momentarily cached in one language only. The flag
    # says the cached Spanish belongs to this dataset; it is set if it was
    # not already, and never cleared.
    #
    # Scoped to the row this run was authorised against, by everything that
    # row holds, and required to match exactly one. bible_editions_es has
    # no primary key, and an unqualified UPDATE would have set the flag on
    # whatever else the table happened to hold -- including a row
    # describing a dataset this run never read.
    if not plan['seek_migrated_before']:
        res = db.execute(
            sql('update bible_editions_es set seek_migrated = 1 where '
                + row_guard(db, EDITION_COLUMNS, 'old_')),
            row_params(plan['marker'], EDITION_COLUMNS, 'old_'))
        if res.rowcount != 1:
            raise RuntimeError(
                f'setting seek_migrated matched {res.rowcount} row(s) of '
                'bible_editions_es, not 1, so the whole run is rolled back. '
                'The edition marker moved under this run.')

    return advance_sequence(db)


def post_write_check(db, plan):
    """(ok, notes) for the collection as written, inside the transaction.

    Run before the commit, so a failure rolls the whole thing back. This is
    the check that the result is the approved collection, rather than the
    check that each statement did what it said.
    """
    notes = []
    rows = existing_collection(db)

    if len(rows) != plan['selections']:
        return False, [f'the collection now holds {len(rows)} row(s), not '
                       f'{plan["selections"]}']
    notes.append(f'{len(rows)} row(s)')

    want = {(r['category'], r['reference']) for r in plan['resolved']}
    got = {}
    for r in rows:
        key = (r['category'], r['reference'])
        got[key] = got.get(key, 0) + 1
    twice = sorted(k for k, n in got.items() if n > 1)
    if twice:
        return False, [f'{len(twice)} (category, reference) pair(s) appear '
                       f'more than once: {twice[:3]}']
    if set(got) != want:
        return False, [f'the collection is not the approved set. '
                       f'missing: {sorted(want - set(got))[:3]}; '
                       f'unexpected: {sorted(set(got) - want)[:3]}']
    notes.append(f'{len(want)} distinct (category, reference) pair(s), each '
                 'exactly once')

    counts = {}
    for r in rows:
        counts[r['category']] = counts.get(r['category'], 0) + 1
    if counts != plan['category_counts']:
        off = {k: (plan['category_counts'].get(k), counts.get(k))
               for k in set(counts) | set(plan['category_counts'])
               if counts.get(k) != plan['category_counts'].get(k)}
        return False, [f'per-category counts are not the manifest\'s: {off}']
    notes.append(f'{len(counts)} categories, each at the manifest\'s count')

    # Row for row, column for column, against the plan -- the id it was
    # meant to land under, the structured address, the English reference,
    # the Spanish reference and both texts. "The right pairs are present"
    # is a weaker claim than "each of them is the right row", and the
    # weaker one was all this used to check.
    final = plan['final']
    stored = {r['id']: r for r in rows}
    if set(stored) != set(final):
        return False, [
            'the ids in the collection are not the ones the plan assigned. '
            f'missing: {sorted(set(final) - set(stored))[:5]}; '
            f'unexpected: {sorted(set(stored) - set(final))[:5]}']
    notes.append(f'{len(final)} row(s) under exactly the ids the plan '
                 f'assigned, {len(plan["retain"])} of them kept from before')

    for rid, want_row in final.items():
        got_row = stored[rid]
        for c in ROW_COLUMNS:
            if c in ('text', 'text_es'):
                if norm(got_row[c]) != norm(want_row[c]):
                    lang = 'English' if c == 'text' else 'Spanish'
                    return False, [
                        f'#{rid} {want_row["reference"]}: the stored {lang} '
                        'is not the validated text']
            elif got_row[c] != want_row[c]:
                return False, [
                    f'#{rid} {want_row["reference"]}: {c} is '
                    f'{got_row[c]!r} and the plan approved {want_row[c]!r}']
    notes.append('every column of every row is what the plan approved: '
                 'both texts, the structured address, both references')

    # The edition marker. Only seek_migrated may have moved, only to 1.
    marker, marker_rows, _trusted = edition_marker(db)
    if marker_rows != plan['marker_rows']:
        return False, [f'bible_editions_es held {plan["marker_rows"]} row(s) '
                       f'and now holds {marker_rows}']
    changed = {c: (plan['marker'][c], marker[c]) for c in EDITION_COLUMNS
               if plan['marker'][c] != marker[c]}
    if set(changed) - {'seek_migrated'}:
        return False, [f'the edition marker changed in more than '
                       f'seek_migrated: {changed}']
    if not marker['seek_migrated']:
        return False, ['seek_migrated is not set, so the application would '
                       'ignore every Spanish text just written']
    notes.append(f'edition marker: {marker["dataset"]}, checksum unchanged, '
                 f'seek_migrated 1, readings_migrated '
                 f'{marker["readings_migrated"]}')

    # And the id sequence is above every id in the table, or the next
    # ordinary insert collides with a row this run wrote.
    seq, seq_last, seq_top = sequence_state(db)
    if seq is not None:
        if seq_last is None or seq_last < (seq_top or 0):
            return False, [f'{seq} is at {seq_last} and the highest id is '
                           f'{seq_top}, so the next insert would collide']
        notes.append(f'id sequence at {seq_last}, above the highest id '
                     f'{seq_top}')

    blank = [r['id'] for r in rows
             if not (r['text'] or '').strip()
             or not (r['text_es'] or '').strip()
             or not (r['reference_es'] or '').strip()
             or not (r['book'] or '').strip()
             or r['chapter'] is None or r['verse_start'] is None
             or r['verse_end'] is None]
    if blank:
        return False, [f'{len(blank)} row(s) have an empty column: '
                       f'{blank[:5]}']
    notes.append('no row has an empty column, in either language')

    after = table_counts(db)
    moved = {t: (plan['counts_before'][t], after[t])
             for t in UNTOUCHED if plan['counts_before'][t] != after[t]}
    if moved:
        return False, [f'table(s) that must not change did: {moved}']
    present = sum(1 for t in UNTOUCHED if after[t] is not None)
    notes.append(f'{present} of {len(UNTOUCHED)} untouched table(s) present '
                 'and unchanged')

    return True, notes


# --------------------------------------------------------------------------
# the command


def _report(plan, man, done=False, locks=''):
    print('SEEK COLLECTION REPLACEMENT')
    print('=' * 76)
    print(f'  manifest     {os.path.basename(MANIFEST)}')
    print(f'  sha256       {plan["manifest_sha256"]}')
    print(f'  collection   {plan["collection_fingerprint"]}')
    print(f'  edition      {plan["marker"]["dataset"]}  '
          f'seek_migrated={1 if plan["seek_migrated_before"] else 0}  '
          f'readings_migrated={plan["marker"]["readings_migrated"]}')
    if locks:
        print(f'  locks        {locks}')
    if plan['sequence']:
        warn = ('  <-- below the highest id already; the apply raises it'
                if (plan['sequence_last'] or 0) < (plan['sequence_top'] or 0)
                else '')
        print(f'  id sequence  at {plan["sequence_last"]}, highest id '
              f'{plan["sequence_top"]}{warn}')
    print()
    print(f'  {plan["existing_rows"]:5}  row(s) in the collection now')
    print(f'  {plan["selections"]:5}  approved selection(s)')
    print()
    print(f'  {len(plan["retain"]):5}  kept, id and all, and rewritten from '
          'the resolvers')
    print(f'  {len(plan["insert"]):5}  inserted')
    print(f'  {len(plan["delete"]):5}  deleted')
    changed = [r for r in plan['retain']
               if norm(r['text']) != norm(r['was']['text'])]
    changed_es = [r for r in plan['retain']
                  if norm(r['text_es']) != norm(r['was']['text_es'])]
    print()
    print(f'  of the kept rows, {len(changed)} have English text that '
          f'changes and {len(changed_es)} Spanish')
    print(f'  seek_migrated is {1 if plan["seek_migrated_before"] else 0} '
          'and will be 1')
    print()
    print('  Every word of Scripture above was read out of bible_verses and')
    print('  bible_verses_es through the application resolvers and matched')
    print(f'  the manifest exactly, for all {plan["selections"]}, in both '
          'languages, addresses')
    print('  included. No selection resolved to a notice, an edition')
    print('  omission or a short passage, or the run would have stopped.')

    print()
    print('PER CATEGORY')
    print('=' * 76)
    was = {}
    for r in plan['delete'] + [x['was'] for x in plan['retain']]:
        was[r['category']] = was.get(r['category'], 0) + 1
    for c in man['categories']:
        name = c['category']
        print(f'  {name:28} {was.get(name, 0):4} -> '
              f'{plan["category_counts"][name]:4}')

    if changed or changed_es:
        print()
        print('KEPT ROWS WHOSE SCRIPTURE CHANGES')
        print('=' * 76)
        print('  The id and the citation stay; the words are rewritten from')
        print('  the Bible tables. These are the rows whose cached text was')
        print('  not what the resolvers read out of our own Bible.')
        for r in changed:
            print(f'\n  #{r["id"]} {r["category"]} | {r["reference"]}  (English)')
            print(f'      now : {norm(r["was"]["text"])[:150]}')
            print(f'      new : {norm(r["text"])[:150]}')
        for r in changed_es:
            print(f'\n  #{r["id"]} {r["category"]} | {r["reference"]}  (Spanish)')
            print(f'      now : {norm(r["was"]["text_es"])[:150]}')
            print(f'      new : {norm(r["text_es"])[:150]}')

    # Once the collection is the approved one, the ids the manifest claimed
    # are long gone and listing them says only that this already ran.
    if plan['disputed'] and not done:
        print()
        print('MANIFEST ROW IDS THIS RUN DOES NOT REUSE')
        print('=' * 76)
        print('  The manifest records, per selection, the ids it believes')
        print('  hold that exact category and reference. These are the ones')
        print('  this collection does not match on the whole citation')
        print('  string, so the row is deleted and the selection inserted')
        print('  instead of the id being reused. No schema, API or client')
        print('  path refers to these ids.')
        for i, cat, ref, stored, why in plan['disputed']:
            print(f'\n    #{i} {cat}')
            print(f'      selection : {ref}')
            print(f'      stored    : {stored}')
            print(f'      {why}')


def _run(argv):
    plan_path = None
    if '--write-plan' in argv:
        plan_path = argv[argv.index('--write-plan') + 1]
        if '--apply' in argv:
            raise Unchecked('--write-plan is a read-only step. Run it, read '
                            'the plan, then apply it with --approved.')
    manifest_path = MANIFEST
    if '--manifest' in argv:
        manifest_path = argv[argv.index('--manifest') + 1]
    approved_path = argv[argv.index('--approved') + 1] \
        if '--approved' in argv else None
    apply_changes = '--apply' in argv
    timeout_ms = int(argv[argv.index('--lock-timeout-ms') + 1]) \
        if '--lock-timeout-ms' in argv else LOCK_TIMEOUT_MS

    man = load_manifest(manifest_path)
    db = SessionLocal()
    try:
        # Before anything is read. The locks are held to the commit, so the
        # plan, the approval check, the writes and the verification all see
        # one state of the database. A dry run releases them on the way out.
        locks = take_locks(db, timeout_ms)
        plan = build_plan(db, man)
        done = already_done(plan)
        _report(plan, man, done, locks)

        if done:
            print()
            print('NOTHING TO DO')
            print('=' * 76)
            print('  This database already holds the approved collection: '
                  f'{plan["selections"]} rows,')
            print('  every one of them the text the resolvers produce and the')
            print('  manifest approved. Nothing was written.')
            if plan_path:
                write_plan(plan_path, plan)
                print(f'  Wrote {plan_path} anyway, describing no work.')
            return 0

        if plan_path:
            write_plan(plan_path, plan)
            print()
            print(f'Wrote {plan_path}')
            print(f'  {len(plan["retain"])} kept, {len(plan["insert"])} '
                  f'inserted, {len(plan["delete"])} deleted. Read it, then '
                  'apply with --approved.')

        if not apply_changes:
            print()
            print(f'{len(plan["retain"]) + len(plan["insert"])} row(s) would '
                  f'be written and {len(plan["delete"])} deleted. Nothing '
                  'was written; re-run with --approved FILE --apply.')
            return 0

        if not approved_path:
            print()
            print('NOTHING WAS WRITTEN: --apply needs --approved FILE. The '
                  'plan is the approval; write one with --write-plan, read '
                  'it, then pass it here.')
            return 1

        ok, why = load_approval(approved_path, plan)
        if not ok:
            print()
            print(f'NOTHING WAS WRITTEN: {why}')
            return 1

        try:
            seq, seq_before, seq_after = apply_plan(db, plan)
            good, notes = post_write_check(db, plan)
            if not good:
                raise RuntimeError(
                    'the collection as written did not pass its own check, '
                    'so all of it is rolled back: ' + '; '.join(notes))
            db.commit()
        except Exception as e:
            db.rollback()
            print()
            print(f'NOTHING WAS WRITTEN: {e}')
            return 1

        print()
        print('WRITTEN')
        print('=' * 76)
        print(f'  {len(plan["delete"])} deleted, {len(plan["retain"])} '
              f'rewritten in place, {len(plan["insert"])} inserted.')
        for n in notes:
            print(f'  check: {n}')
        if seq:
            print(f'  check: {seq} moved {seq_before} -> {seq_after}, '
                  'forward only')
        print()
        print('  Seek now serves the approved collection in both languages')
        print('  from these rows. The Spanish Bible, the English Bible, the')
        print('  Daily Readings and every user table are untouched.')
        return 0
    finally:
        # Releases the locks on the way out of a dry run, a refusal and a
        # rollback alike. After a commit there is nothing left to undo.
        try:
            db.rollback()
        except Exception:
            pass
        db.close()


def main(argv):
    try:
        return _run(argv)
    except Unchecked as e:
        print()
        print(f'NOTHING WAS WRITTEN: {e}')
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
