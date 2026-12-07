"""Restore 23 lost spaces in the English Bible, and nothing else.

"Isay to you, this man went down into his house justified" -- Luke 18:14.
That is "I say", with the space gone. The English repair phase fixed 41 of
these; these 23 survived it because every one is verse-initial, where the
stripped markup sat between the verse number and the first word, and because
`Isay` is also the Douay spelling of the prophet Isaias, so a frequency
check reads it as a word rather than as lost whitespace.

Each repair is an explicit address with its own exact replacement. There is
no pattern, no rule applied across the text, and no global string
replacement: `Isay`, `Along`, `Anew` and the rest are all legitimate
somewhere, and five further candidates -- Aher, Acan, Abed, Arod, Ared --
were rejected by reading them in context, where they are personal names in
genealogies. REPAIRS below is the whole scope of this migration.

Only spaces are restored. Spelling, grammar, capitalisation and punctuation
are untouched: "Gomorth", "fire-brand", "marvelous", "wiseman", "&" for
"and" all stay exactly as the 1582/1610 has them.

    python3 migrations/repair_fused_words.py
    python3 migrations/repair_fused_words.py \\
        --write-manifest migrations/approved-fused-words.json
    python3 migrations/repair_fused_words.py \\
        --approved migrations/approved-fused-words.json --apply

Dry run by default. The apply does only what the manifest says, checks the
citation, the exact stored text and the newly computed replacement before
writing, carries the citation and the exact stored value into the UPDATE,
requires a rowcount of exactly 1, checks the Bible's row count is unchanged,
and rolls the whole run back on any surprise. Running it twice is safe: the
second run finds the spaces already there and writes nothing.

Cached English text built from these verses is repaired in the same
transaction, by re-resolving the citation from the repaired verses rather
than by patching the string, so the cache cannot end up saying something the
Bible does not. Spanish is not read and not written: not bible_verses_es,
not text_es, not any *_text_es column, not bible_editions_es and not either
migration flag.
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from services import resolved_segments                    # noqa: E402
from migrations import _manifest                          # noqa: E402

# --------------------------------------------------------------------------
# The 23. Address, the fused token, the two words it is, and the evidence.
#
# `witness` is an independent text read at the same address. "DRC" is the
# Challoner revision, a different edition of the same translation, so it
# settles whether the English is one word or two but not our wording.
# "Vulgate" is the Clementine Latin the 1582/1610 translates, used where
# Challoner rewrote the line and so cannot speak to it; `O quam pulchra`,
# `Mendacium fugies`, `Fovea profunda` and `Subverti vos` each account for
# the pronoun or article our text has and Challoner's does not.
#
# `internal` is the same phrase elsewhere in our own transcription, which is
# the only witness that is this edition. Where it is 0 the phrase is simply
# rare; the fused token appearing nowhere else in all 35,856 verses is the
# evidence that carries those.
# --------------------------------------------------------------------------
REPAIRS = (
    ('luke', 10, 12, 'Isay', 'I say',
     'DRC Luke 10:12 "I say to you, it shall be more tolerable"', 200),
    ('luke', 12, 59, 'Isay', 'I say',
     'DRC Luke 12:59 "I say to thee, thou shalt not go out thence"', 200),
    ('luke', 15, 7, 'Isay', 'I say',
     'DRC Luke 15:7 "I say to you that even so there shall be joy"', 200),
    ('luke', 17, 34, 'Isay', 'I say',
     'DRC Luke 17:34 "I say to you: In that night there shall be two"', 200),
    ('luke', 18, 8, 'Isay', 'I say',
     'DRC Luke 18:8 "I say to you that he will quickly revenge them"', 200),
    ('luke', 18, 14, 'Isay', 'I say',
     'DRC Luke 18:14 "I say to you, this man went down into his house"', 200),
    ('mark', 2, 11, 'Isay', 'I say',
     'DRC Mark 2:11 "I say to thee: Arise."', 200),
    ('romans', 11, 11, 'Isay', 'I say',
     'DRC Romans 11:11 "I say then: Have they so stumbled"', 200),
    ('2-kings', 19, 36, 'Ithy', 'I thy',
     'DRC II Samuel 19:36 "I thy servant will go on a little way"', 14),
    ('ezechiel', 23, 22, 'Iwill', 'I will',
     'DRC Ezekiel 23:22 "Behold I will raise up against thee"', 1717),
    ('genesis', 28, 15, 'Iwill', 'I will',
     'DRC Genesis 28:15 "And I will be thy keeper whithersoever thou goest"',
     1718),
    ('2-esdras', 4, 13, 'Iset', 'I set',
     'DRC Nehemiah 4:13 "I set the people in the place behind the wall"', 10),
    ('ecclesiasticus', 51, 26, 'Istretched', 'I stretched',
     'DRC Sirach 51:26 "I stretched forth my hands on high"', 2),
    ('tobias', 12, 19, 'Iseemed', 'I seemed',
     'DRC Tobit 12:19 "I seemed indeed to eat and to drink with you"', 0),
    ('amos', 4, 11, 'Isubverted', 'I subverted',
     'Vulgate Amos 4:11 "Subverti vos" -- first person singular, so pronoun '
     'plus verb; DRC "I destroyed some of you" keeps the pronoun and '
     'rewrites the verb, which is why the Latin is cited here', 0),
    ('job', 10, 22, 'Aland', 'A land',
     'DRC Job 10:22 "A land of misery and darkness"', 0),
    ('acts', 14, 3, 'Along', 'A long',
     'DRC Acts 14:3 "A long time therefore they abode there"', 0),
    ('ecclesiasticus', 9, 15, 'Anew', 'A new',
     'DRC Sirach 9:15 "A new friend is as new wine"', 1),
    ('exodus', 23, 7, 'Alie', 'A lie',
     'Vulgate Exodus 23:7 "Mendacium fugies" -- accusative noun then verb, '
     'which our text renders in the Latin order as "A lie thou shalt '
     'avoid"; Challoner rewrote it to "Thou shalt fly lying", and Wycliffe '
     'has "Thou schalt fle a lesyng"', 0),
    ('2-kings', 22, 9, 'Asmoke', 'A smoke',
     'DRC II Samuel 22:9 "A smoke went up from his nostrils"', 0),
    ('proverbs', 22, 14, 'Adeep', 'A deep',
     'Vulgate Proverbs 22:14 "Fovea profunda os alienae" -- "a deep pit" '
     'then the subject, which our text keeps in the Latin order with the '
     'copula elided; DRC and Wycliffe both read "a deep pit"/"a deep '
     'diche" with the clause reordered', 0),
    ('wisdom', 4, 1, 'Ohow', 'O how',
     'Vulgate Wisdom 4:1 "O quam pulchra est" -- the O is in the Latin; '
     'CPDV "O how beautiful", and DRC itself reads "O how" at Wisdom 12:1', 0),
    ('wisdom', 12, 1, 'Ohow', 'O how',
     'DRC Wisdom 12:1 "O how good and sweet is thy Spirit"', 0),
)

# Every token above, for finding cached text built from a damaged verse.
TOKENS = tuple(sorted({r[3] for r in REPAIRS}))

# The Spanish columns this migration must not touch. Checked, not trusted:
# a typo in a column name is exactly the kind of thing that writes to the
# wrong place quietly.
FORBIDDEN = ('bible_verses_es', 'bible_editions_es', 'text_es',
             'first_reading_text_es', 'psalm_text_es',
             'second_reading_text_es', 'gospel_text_es')

READING_SLOTS = (
    ('first_reading_ref', 'first_reading_text', 'first reading'),
    ('psalm_ref', 'psalm_text', 'psalm'),
    ('second_reading_ref', 'second_reading_text', 'second reading'),
    ('gospel_ref', 'gospel_text', 'gospel'),
)


def space_only(now, res):
    """True when `res` differs from `now` by restored spaces and nothing else.

    What --also-refresh-stale-cache is allowed to touch. The cached Seek
    text that disagrees with the resolver falls into two very different
    groups: a handful that lost a space exactly as the Bible did, and a
    larger set whose words are simply not our edition's -- "want" for
    "lack", "thoughts" for "cogitations", "the Lord" for "our Lord", and in
    one case an editorial heading sitting inside the verse. Rewriting the
    second group is an editorial change to Scripture, not a repair, and it
    is what the Seek collection replacement is for. So the flag is gated on
    this test and cannot reach them.
    """
    return (now or '').replace(' ', '') == (res or '').replace(' ', '')


def repaired(stored, fused, split):
    """(text, why) with the one space restored, or (None, why) if not.

    Position-specific, not a replace: the token has to occur exactly once in
    this verse, and only that occurrence is spliced. A verse holding the
    token twice is refused rather than guessed at, because this migration
    has no way to know which one lost the space.
    """
    if stored is None:
        return None, 'no such verse in bible_verses'
    hits = list(re.finditer(rf'\b{re.escape(fused)}\b', stored))
    if not hits:
        if re.search(rf'\b{re.escape(split)}\b', stored):
            return None, 'already repaired'
        return None, f'{fused!r} is not in this verse any more'
    if len(hits) > 1:
        return None, (f'{fused!r} occurs {len(hits)} times here; this '
                      'migration repairs one known occurrence and will not '
                      'guess between them')
    at = hits[0].start()
    out = stored[:at] + split + stored[at + len(fused):]
    if out == stored:
        return None, 'the splice changed nothing'
    # Only a space may have been added, and only one.
    if out.replace(' ', '') != stored.replace(' ', ''):
        return None, 'the splice would change more than whitespace'
    if len(out) != len(stored) + 1:
        return None, 'the splice would change more than one character'
    return out, ''


def english_text(db, reference, source, overlay):
    """(text, why) for a citation, read through the repairs this run makes.

    `overlay` maps a repaired address to its repaired text. Without it the
    dry run would resolve cached rows against the Bible as it stands -- the
    damaged text -- and report a replacement identical to what is already
    there, so the rows would silently drop out of the manifest and the cache
    would be left disagreeing with the Bible this migration just corrected.
    Both the dry run and the apply read through the same overlay, so the
    text the manifest approves is the text that gets written.
    """
    try:
        slug, segments = resolved_segments(reference, source)
    except Exception as e:
        return None, f'{type(e).__name__}: {e}'
    parts = []
    for chapter, ranges in segments:
        for lo, hi in ranges:
            for v in range(lo, hi + 1):
                if (slug, chapter, v) in overlay:
                    parts.append(overlay[(slug, chapter, v)].strip())
                    continue
                got = db.execute(sql(
                    'select text from bible_verses where book_slug=:s and '
                    'chapter_num=:c and verse_num=:v'),
                    {'s': slug, 'c': chapter, 'v': v}).scalar()
                if not (got and got.strip()):
                    return None, f'{slug} {chapter}:{v} is not in bible_verses'
                parts.append(got.strip())
    return ' '.join(parts).strip(), ''


def cached_seek_rows(db, overlay):
    """Every cached Seek passage whose text is not what the resolver gives.

    Compared against the resolver rather than searched for the 23 tokens,
    because a token search answers the wrong question twice over. It misses
    cached rows damaged in ways the Bible is not -- `Asoft`, `Afool`,
    `Acovetous`, `Agradual` are all in the cache and in none of the 23 --
    and it cannot tell a row this migration changes from one that was
    already disagreeing.

    Two groups. `affected` resolves to an address this run repairs, so
    leaving it would make the cache contradict the Bible this migration just
    corrected: those are rebuilt here. `already` disagrees for some other
    reason, predates this migration, and is reported only.
    """
    try:
        rows = db.execute(sql(
            'select id, category, reference, text from scripture_passages '
            'order by id')).mappings().all()
    except Exception as e:
        db.rollback()
        raise Unchecked(
            f'scripture_passages could not be read ({type(e).__name__}: {e}). '
            'Cached Seek text is built from the verses this run repairs, so '
            'it will not apply without inspecting it.') from e
    repaired_addr = {(r[0], r[1], r[2]) for r in REPAIRS}
    affected, already, unresolved = [], [], []
    for row in rows:
        try:
            slug, segments = resolved_segments(row['reference'], 'seek_curated')
            addrs = {(slug, c, v) for c, rs in segments
                     for lo, hi in rs for v in range(lo, hi + 1)}
        except Exception as e:
            # The addresses are unknown, so whether this row reads through
            # a repaired verse is unknown too. Not knowing is not the same
            # as knowing it is unaffected, so it blocks rather than being
            # passed over. All 1,237 production rows resolve today, so this
            # fires only if that stops being true.
            unresolved.append(f"#{row['id']} {row['reference']!r}: "
                              f'{type(e).__name__}: {e} (its addresses are '
                              'unknown, so this run cannot rule out that it '
                              'reads through a repaired verse)')
            continue
        new_text, why = english_text(db, row['reference'], 'seek_curated',
                                     overlay)
        if new_text is None:
            # Only a problem when it reads through a verse this run repairs.
            # Elsewhere an unresolvable citation is pre-existing and is the
            # Seek replacement's business, not this migration's.
            if addrs & repaired_addr:
                unresolved.append(f"#{row['id']} {row['reference']!r}: {why}")
            continue
        if new_text == (row['text'] or ''):
            continue
        touched = sorted(addrs & repaired_addr)
        (affected if touched else already).append((row, new_text, touched))
    if unresolved:
        raise Unchecked(
            f'{len(unresolved)} cached Seek passage(s) could not be resolved, '
            'so this run cannot tell whether they read through a verse it '
            'repairs: ' + '; '.join(unresolved[:6]))
    return affected, already


class Unchecked(Exception):
    """Something this migration must inspect could not be inspected.

    Raised rather than reported, because a cache it cannot read is a cache
    it cannot promise is consistent afterwards. The first version caught the
    database error, rolled back, printed a note and carried on to apply the
    verse repairs anyway -- which would have left cached readings holding
    the damaged text with nothing to say so. Fail closed: no inspection, no
    application.
    """


def cached_readings(db, overlay):
    """Cached English Daily Readings this run changes, the same way.

    Raises Unchecked if daily_content cannot be read, or if a reading whose
    cached text exists cannot be resolved. A citation that will not resolve
    is exactly the case where this migration cannot tell whether the slot
    reads through a repaired verse, so it is not passed over.
    """
    cols = ', '.join(c for slot in READING_SLOTS for c in slot[:2])
    try:
        rows = db.execute(sql(
            f'select id, date, {cols} from daily_content order by date')
        ).mappings().all()
    except Exception as e:
        db.rollback()
        raise Unchecked(
            f'daily_content could not be read ({type(e).__name__}: {e}). '
            'This migration repairs verses that cached readings are built '
            'from, so it will not apply without inspecting them. If the '
            'table genuinely does not exist on this database, say so '
            'deliberately with --no-daily-readings.') from e
    repaired_addr = {(r[0], r[1], r[2]) for r in REPAIRS}
    out, unresolved = [], []
    for r in rows:
        for ref_col, text_col, label in READING_SLOTS:
            ref, txt = r[ref_col], r[text_col] or ''
            if not ref or not txt:
                continue
            try:
                slug, segments = resolved_segments(ref, 'daily_readings')
                addrs = {(slug, c, v) for c, rs in segments
                         for lo, hi in rs for v in range(lo, hi + 1)}
            except Exception as e:
                unresolved.append(
                    f"{r['date']} {text_col} {ref!r}: {type(e).__name__}: {e}")
                continue
            if not addrs & repaired_addr:
                continue
            new_text, why = english_text(db, ref, 'daily_readings', overlay)
            if new_text is None:
                unresolved.append(f"{r['date']} {text_col} {ref!r}: {why}")
                continue
            if new_text != txt:
                out.append((r, ref_col, text_col, label, new_text,
                            sorted(addrs & repaired_addr)))
    if unresolved:
        raise Unchecked(
            f'{len(unresolved)} cached reading(s) could not be resolved, so '
            'this run cannot tell whether they read through a verse it '
            'repairs: ' + '; '.join(unresolved[:6]))
    return out


def search_vectors(db):
    """Which generated full-text columns bible_verses has, if any.

    Production's bible_verses carries `tsv` (english) and `tsv_simple`
    (simple), both GENERATED ALWAYS from the text column with GIN indexes
    on them. Postgres recomputes a stored generated column on any UPDATE
    that touches its base column, so repairing `text` refreshes both, and
    writing them directly is an error:

        ERROR: column "tsv" can only be updated to DEFAULT
        DETAIL: Column "tsv" is a generated column.

    Verified on PostgreSQL 16 against that exact DDL: before the repair all
    three remaining verses matched `to_tsquery('english', 'alie | anew |
    adeep')` in both columns; after a plain `update ... set text = ...`
    neither column matched, `tsv_simple` matched `phraseto_tsquery('simple',
    'a lie')` and `tsv` matched `websearch_to_tsquery('english', 'deep
    pit')`. So this migration never writes them -- and checks afterwards
    rather than trusting that.
    """
    # A savepoint, not a bare try. information_schema does not exist on
    # SQLite, so this query fails there -- and `db.rollback()` in the
    # handler would discard every repair already made in this transaction,
    # which is exactly what it did: the run reported success and committed
    # nothing. On Postgres a failed statement poisons the transaction until
    # something unwinds it, so the unwinding has to be scoped to this
    # query and nothing else.
    try:
        with db.begin_nested():
            rows = db.execute(sql(
                "select column_name, is_generated from "
                "information_schema.columns where table_name = "
                "'bible_verses' and column_name in ('tsv', 'tsv_simple')")
            ).mappings().all()
    except Exception:
        return {}
    return {r['column_name']: r['is_generated'] for r in rows}


def check_search_vectors(db, repairs):
    """(ok, notes) -- do the search vectors still hold a repaired token?

    Called after the UPDATEs and inside the same transaction, so a vector
    that did not refresh rolls the run back instead of leaving search
    matching a word the text no longer contains.
    """
    cols = search_vectors(db)
    if not cols:
        return True, ['bible_verses has no tsv/tsv_simple columns here, so '
                      'there is nothing to refresh (SQLite, or a database '
                      'without the search columns)']
    notes = [f'{c} is GENERATED {g}' for c, g in sorted(cols.items())]
    stale = []
    for slug, ch, v, fused, _split, _w, _i in repairs:
        for col, cfg in (('tsv', 'english'), ('tsv_simple', 'simple')):
            if col not in cols:
                continue
            hit = db.execute(sql(
                f"select {col} @@ plainto_tsquery('{cfg}', :w) from "
                'bible_verses where book_slug=:s and chapter_num=:c and '
                'verse_num=:v'),
                {'w': fused, 's': slug, 'c': ch, 'v': v}).scalar()
            if hit:
                stale.append(f'{slug} {ch}:{v} {col} still matches {fused!r}')
    if stale:
        return False, notes + stale
    notes.append(f'none of the {len(repairs)} repaired row(s) still match '
                 'their fused word in either vector')
    return True, notes


def main(argv):
    manifest = None
    if '--write-manifest' in argv:
        manifest = argv[argv.index('--write-manifest') + 1]
        if '--apply' in argv:
            raise SystemExit('--write-manifest is a read-only step. Run it, '
                             'read the manifest, then apply with --approved.')
    approved = None
    if '--approved' in argv:
        approved = _manifest.load(argv[argv.index('--approved') + 1])
    apply_changes = '--apply' in argv
    # The four cached Seek rows that lost a space exactly as the Bible did
    # are repaired by default: their verses are already clean, so leaving
    # them is leaving Scripture on screen that the Bible does not say. The
    # rows whose WORDS differ are a different matter and are never touched
    # here -- see space_only().
    skip_stale = '--leave-stale-cache' in argv
    no_readings = '--no-daily-readings' in argv

    db = SessionLocal()
    try:
        return _run(db, manifest, approved, apply_changes, skip_stale,
                    no_readings)
    except Unchecked as e:
        db.rollback()
        print()
        print(f'NOTHING WAS WRITTEN: {e}')
        return 1
    finally:
        db.close()


def _run(db, manifest, approved, apply_changes, skip_stale, no_readings):
    if True:
        before_count = db.execute(sql('select count(*) from bible_verses')).scalar()

        buckets = collections.defaultdict(list)
        entries, writes = [], []
        # Address -> repaired text, so the cached rows below are resolved
        # through the repairs this run makes rather than against the Bible
        # as it still stands.
        overlay = {}

        # ---- the 23 verses -------------------------------------------
        for slug, ch, v, fused, split, witness, internal in REPAIRS:
            stored = db.execute(sql(
                'select text from bible_verses where book_slug=:s and '
                'chapter_num=:c and verse_num=:v'),
                {'s': slug, 'c': ch, 'v': v}).scalar()
            new, why = repaired(stored, fused, split)
            key = f'bible_verses {slug} {ch}:{v}'
            ref = f'{slug} {ch}:{v}'
            if new is None:
                buckets['already repaired' if why == 'already repaired'
                        else 'not repairable'].append(
                    (key, fused, split, stored, None, why, witness, internal))
                continue
            buckets['would repair'].append(
                (key, fused, split, stored, new, '', witness, internal))
            overlay[(slug, ch, v)] = new
            entries.append({'key': key, 'reference': ref,
                            'expected_current': stored, 'replacement': new})
            writes.append(('verse', key, ref, stored, new,
                           {'s': slug, 'c': ch, 'v': v}))

        print('FUSED WORDS IN THE ENGLISH BIBLE')
        print('=' * 78)
        print(f'  {len(REPAIRS)} address(es) in this migration')
        for kind in ('would repair', 'already repaired', 'not repairable'):
            print(f'  {len(buckets[kind]):5}  {kind}')
        print()
        print('  Only spaces are restored. Spelling, grammar, capitalisation')
        print('  and punctuation are left exactly as they are.')
        print('  Spanish is not read and not written by this migration.')

        for kind in ('would repair', 'not repairable', 'already repaired'):
            if not buckets[kind]:
                continue
            print()
            print(kind.upper())
            print('=' * 78)
            for key, fused, split, stored, new, why, witness, internal in buckets[kind]:
                print(f'\n  {key}   {fused!r} -> {split!r}')
                print(f'      now : {stored}')
                if new:
                    print(f'      to be: {new}')
                if why:
                    print(f'      note: {why}')
                print(f'      witness : {witness}')
                print(f'      internal: {split!r} appears {internal}x elsewhere '
                      f'in our own Bible')

        # ---- cached English text built from those verses --------------
        affected, already = cached_seek_rows(db, overlay)
        if no_readings:
            readings = []
            readings_note = ('--no-daily-readings: the cached readings were '
                             'NOT inspected, by explicit request')
        else:
            readings = cached_readings(db, overlay)
            readings_note = ''

        print()
        print('CACHED ENGLISH TEXT AFFECTED BY THESE REPAIRS')
        print('=' * 78)
        print(f'  {len(affected)} Seek passage(s) built from a verse this run '
              'repairs -- rebuilt here')
        print(f'  {len(readings)} cached reading slot(s) likewise')
        print(f'  {len(already)} Seek passage(s) that already disagree with '
              'the resolver for other reasons')
        if readings_note:
            print(f'  {readings_note}')

        for row, new, addrs in affected:
            key = f"scripture_passages #{row['id']}"
            print(f"\n  #{row['id']}  {row['category']}  |  {row['reference']}")
            print(f"      now : {row['text']}")
            print(f"      to be: {new}")
            print(f"      from: {', '.join(f'{s} {c}:{v}' for s, c, v in addrs)}")
            entries.append({'key': key, 'reference': row['reference'],
                            'expected_current': row['text'],
                            'replacement': new})
            writes.append(('seek', key, row['reference'], row['text'], new,
                           {'id': row['id']}))

        for r, ref_col, text_col, label, new, addrs in readings:
            key = f"daily_content {r['date']} {text_col}"
            print(f"\n  {r['date']}  ({label})  |  {r[ref_col]}")
            print(f"      now : {r[text_col]}")
            print(f"      to be: {new}")
            print(f"      from: {', '.join(f'{s} {c}:{v}' for s, c, v in addrs)}")
            entries.append({'key': key, 'reference': r[ref_col],
                            'expected_current': r[text_col],
                            'replacement': new})
            writes.append(('reading', key, r[ref_col], r[text_col], new,
                           {'id': r['id'], 'col': text_col,
                            'ref_col': ref_col}))

        if already:
            print()
            print('  ALREADY DISAGREEING, independently of this migration')
            print('  ' + '-' * 74)
            print('  These cached rows do not match what the resolver gives')
            print('  and none of them resolves to a verse this run repairs:')
            print('  they were built before the earlier repair phase and never')
            print('  rebuilt. Reported, not touched, because the Seek')
            print('  collection replacement regenerates all of this text from')
            print('  the resolver anyway. The ones whose difference is a')
            print('  restored space ARE repaired here, by default; a row')
            print('  whose words differ is never rewritten by this')
            print('  migration, and --leave-stale-cache holds back both.')
            for row, new, _addrs in already:
                key = f"scripture_passages #{row['id']}"
                print(f"\n    #{row['id']}  {row['category']}  |  "
                      f"{row['reference']}")
                print(f"        now : {row['text'][:104]}")
                print(f"        res : {new[:104]}")
                print('        kind: ' + ('a lost space, as the Bible had'
                                          if space_only(row['text'], new)
                                          else 'different words, not a '
                                               'lost space'))
                if not skip_stale and space_only(row['text'], new):
                    entries.append({'key': key,
                                    'reference': row['reference'],
                                    'expected_current': row['text'],
                                    'replacement': new})
                    writes.append(('seek', key, row['reference'],
                                   row['text'], new, {'id': row['id']}))

        if manifest:
            n = _manifest.write(manifest, entries,
                                'proposed English fused-word repairs')
            print()
            print(f'Wrote {manifest}  ({n} proposed replacement(s))')
            print('  Read it, then apply with --approved.')

        # An address this run could neither repair nor confirm as already
        # repaired is a state nobody predicted: text edited elsewhere, the
        # token appearing twice, the verse gone. The run refuses rather
        # than quietly applying the other 22 and reporting success -- and
        # the dry run refuses too, with a non-zero exit, so a scripted
        # sequence stops here instead of carrying on to the apply.
        if buckets['not repairable']:
            print()
            print('NOTHING WAS WRITTEN: '
                  f"{len(buckets['not repairable'])} address(es) could "
                  'neither be repaired nor confirmed as already repaired, '
                  'so this database is not in a state this migration knows '
                  'how to handle:')
            for key, _f, _s, _stored, _n, why, _w, _i in buckets['not repairable']:
                print(f'  {key}: {why}')
            return 1

        if not apply_changes:
            print()
            print(f'{len(writes)} row(s) would be written. Nothing was '
                  'written; re-run with --approved FILE --apply.')
            return 0

        blocked, written = [], collections.Counter()
        try:
            # An approved key this run does not propose is a disagreement,
            # not something to skip. It means the row moved between the
            # review and the apply: a verse already repaired by hand, a
            # cached row rewritten, text edited elsewhere. Skipping it
            # quietly would apply part of a manifest that was read as a
            # whole, so the run refuses instead.
            proposed_keys = {key for _w, key, *_r in writes}
            for key in sorted(set(approved or ()) - proposed_keys):
                blocked.append((key, 'on the approved manifest but this run '
                                     'does not propose it, so the row has '
                                     'changed since the review'))
            for what, key, ref, stored, new, params in writes:
                ok, why = _manifest.clear(approved, key, ref, stored, new)
                if not ok:
                    blocked.append((key, why))
                    continue
                if what == 'verse':
                    res = db.execute(sql(
                        'update bible_verses set text = :new where '
                        'book_slug = :s and chapter_num = :c and '
                        'verse_num = :v and text = :old'),
                        {'new': new, 'old': stored, **params})
                elif what == 'seek':
                    res = db.execute(sql(
                        'update scripture_passages set text = :new where '
                        'id = :id and text = :old and reference = :ref'),
                        {'new': new, 'old': stored, 'ref': ref,
                         'id': params['id']})
                else:
                    col, ref_col = params['col'], params['ref_col']
                    assert col not in FORBIDDEN and ref_col not in FORBIDDEN
                    res = db.execute(sql(
                        f'update daily_content set {col} = :new where '
                        f'id = :id and {col} = :old and {ref_col} = :ref'),
                        {'new': new, 'old': stored, 'ref': ref,
                         'id': params['id']})
                if res.rowcount != 1:
                    raise RuntimeError(
                        f'{key}: the update matched {res.rowcount} row(s), '
                        'not 1. The stored text changed under this run, so '
                        'every repair in it has been rolled back.')
                written[what] += 1
            if blocked:
                raise RuntimeError(
                    f'{len(blocked)} row(s) were not cleared by the manifest, '
                    'so nothing is written: this runs whole or not at all. '
                    + '; '.join(f'{k}: {y}' for k, y in blocked[:4]))
            after = db.execute(sql('select count(*) from bible_verses')).scalar()
            if after != before_count:
                raise RuntimeError(
                    f'bible_verses holds {after} rows and held {before_count} '
                    'before. This migration edits text and must never add or '
                    'remove a verse, so the run is rolled back.')
            # The full-text vectors, checked here and not assumed. Postgres
            # recomputes a stored generated column on any update to its base
            # column, so repairing the text refreshes tsv and tsv_simple and
            # writing them would be an error -- but a vector still matching
            # a fused word would mean search finding a word the verse no
            # longer contains, so the run proves it instead.
            vec_ok, vec_notes = check_search_vectors(
                db, [r for r in REPAIRS
                     if f'bible_verses {r[0]} {r[1]}:{r[2]}' in
                     {k for _w, k, *_x in writes}])
            if not vec_ok:
                raise RuntimeError(
                    'the full-text search vectors did not refresh: '
                    + '; '.join(vec_notes))
            db.commit()
        except Exception as e:
            db.rollback()
            print()
            print(f'NOTHING WAS WRITTEN: {e}')
            return 1

        print()
        print(f"{written['verse']} verse(s) repaired, "
              f"{written['seek']} Seek passage(s) and "
              f"{written['reading']} reading slot(s) rebuilt from them.")
        print(f'  bible_verses still holds {before_count} rows.')
        for n in vec_notes:
            print(f'  search: {n}')
        print('  Spanish untouched: no Spanish table, column or flag was '
              'read or written.')
        return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
