"""Rebuild stored English Scripture text captured under the old resolution.

Correcting the resolver fixes where a citation points. It does not fix text
that was already fetched and stored: the Seek passages keep their words in
scripture_passages.text and the daily readings keep theirs in daily_content,
both filled by the previous parser. A passage whose mapping changed still
shows the old verses under a corrected link. This rewrites that text from
our own bible_verses table.

English only. The Torres Amat text is incomplete, so a Spanish row coming
back non-empty does not mean the passage is whole, and there is no way to
tell a short passage from a complete one without a reference edition to
check against. Rewriting Spanish on that basis could replace a correct
stored passage with a truncated one, so this leaves every _es column alone.

Three things it will not do:

  - overwrite a row whose mapping the resolver cannot confirm,
  - overwrite a row where our own text is missing any verse the citation
    asks for, because the result would be a short passage that reads as a
    complete one,
  - write anything at all without --apply.

Every row it skips is listed, with the reason.

    python3 migrations/rebuild_scripture_text.py                  # report only
    python3 migrations/rebuild_scripture_text.py --apply           # rewrite text
    python3 migrations/rebuild_scripture_text.py --apply-citations # fix references

The two write modes are separate on purpose. --apply only ever rewrites
text that is not scripture of ours at all; --apply-citations only ever
rewrites references, leaving every stored word alone.

Safe to re-run: it compares before writing and reports no change the second
time. Run it after fix_invalid_seek_citations.py, so the corrected citations
are rebuilt too.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from services import resolved_segments
from scripture import mapping
from scripture import readings as rd                    # noqa: E402
from scripture.resolver import resolve                    # noqa: E402
from scripture.locate import locate, citation_for         # noqa: E402
from scripture import classify as cls                     # noqa: E402

# Verses our own text is missing words from, so no passage containing one
# may be rewritten: rebuilding a curated passage out of an incomplete verse
# would put the gap into Seek as well. The words were lost on the way into
# the table, wherever the upstream wrapped verse text in a tag the importer
# dropped whole.
#
# Which verses those are is not a constant any more. It is the reviewed
# repair list, and a verse on it stops being damaged the moment the repair
# has been applied -- so this reads the list and asks the table, by exact
# comparison against the replacement the list names. Nothing is scored.
# Without a list it falls back to the two that were confirmed by eye and by
# the upstream response, so the guard is never simply empty.
# The verse, and the words it lost, so that the fallback can be checked
# against the table instead of asserted. Naming the verses alone made the
# fallback a constant again: it went on reporting a verse as damaged after
# the repair had put the words back.
CONFIRMED_DAMAGED = {
    ('isaie', 9, 6): 'A little Child is Born',
    ('1-machabees', 8, 23): 'Well to The Romans',
}
# Psalm 72:24 and Psalm 129:3 were on this list too and were not damaged at
# all: their text is present and whole, and the gap I measured was my own
# psalm mapping selecting the wrong verses. A witness that disagrees with
# the mapping is evidence about the mapping first.
REVIEWED_LIST = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    '.upstream-cache', 'reviewed-repairs.json')


def _verse(db, book, chapter, verse):
    return db.execute(sql(
        'select text from bible_verses where book_slug = :s '
        'and chapter_num = :c and verse_num = :v'),
        {'s': book, 'c': chapter, 'v': verse}).scalar() or ''


def damaged_verses(db):
    """(book, chapter, verse) for every verse still missing words.

    Asked of the table either way. With a reviewed list, a verse is damaged
    until its text is the replacement the list names. Without one, the two
    verses confirmed by eye are damaged until their text carries the words
    they lost. Neither branch takes a constant's word for the state of the
    database, because the whole point is that the state changes when the
    repair runs.
    """
    try:
        with open(REVIEWED_LIST) as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {where for where, words in CONFIRMED_DAMAGED.items()
                if words.lower() not in _verse(db, *where).lower()}
    repairs = data['repairs'] if isinstance(data, dict) else data
    if not repairs:
        return set()
    return {(r['book'], r['chapter'], r['verse']) for r in repairs
            if _verse(db, r['book'], r['chapter'], r['verse']).strip()
            != r['replacement'].strip()}

def slot_name(col):
    return col.replace('_text', '').replace('_', ' ')


READING_SLOTS = (
    ('first_reading_ref', 'first_reading_text'),
    ('psalm_ref', 'psalm_text'),
    ('second_reading_ref', 'second_reading_text'),
    ('gospel_ref', 'gospel_text'),
)


class Incomplete(Exception):
    """Our text does not carry every verse the citation asks for."""


def english(db, reference, source):
    """The passage, or Incomplete if any verse the citation names is absent.

    The old behaviour was to join whatever came back, which turns a gap in
    our text into a passage that is quietly short: nothing downstream can
    tell the difference between a reading that is three verses long and one
    that lost its last three.
    """
    slug, segments = resolved_segments(reference, source)
    out, missing = [], []
    for chapter, ranges in segments:
        for start, end in ranges:
            want = list(range(start, end + 1))
            rows = db.execute(sql(
                'select verse_num, text from bible_verses where book_slug=:s '
                'and chapter_num=:c and verse_num between :a and :b '
                'and verse_num > 0 order by verse_num'),
                {'s': slug, 'c': chapter, 'a': start, 'b': end}).mappings().all()
            got = {r['verse_num']: (r['text'] or '').strip() for r in rows}
            if source == 'daily_readings':
                # "Aleph. Doctrine.", "Gimel. Fullness." head each octave of
                # Psalm 119 in our Bible and belong in the reader, where the
                # psalm is read as a psalm. A Mass reading of 119:17 is not
                # meant to open with "Gimel. Fullness.", so the heading comes
                # off here and nowhere else: the verse itself is untouched.
                got = {v: rd.strip_heading(x) for v, x in got.items()}
            for v in want:
                if not got.get(v):
                    missing.append(f'{chapter}:{v}')
                else:
                    out.append(got[v])
    if missing:
        raise Incomplete(f'{slug} missing ' + ', '.join(missing))
    return ' '.join(out).strip()


def reading_verses(db, reference):
    """(the verses the citation names, every verse of those chapters).

    The second is what lets a long run be named rather than only noticed:
    a run that is a verse the citation does not name is the proof that the
    cached text was fetched at the wrong mapping.
    """
    slug, segments = resolved_segments(reference, 'daily_readings')
    named, pool = [], []
    for chapter, ranges in segments:
        for a, b in ranges:
            for v in range(a, b + 1):
                named.append(((chapter, v), _verse(db, slug, chapter, v)))
    for chapter in sorted({c for c, _r in segments}):
        for r in db.execute(sql(
                'select verse_num, text from bible_verses where book_slug=:s '
                'and chapter_num=:c and verse_num>0 order by verse_num'),
                {'s': slug, 'c': chapter}).mappings():
            pool.append(((chapter, r['verse_num']),
                         rd.words(rd.strip_heading(r['text'] or ''))))
    return named, pool


def seek_passages(db, apply_changes, report, apply_citations=False,
                  decisions=None, approved=None):
    """Classify every curated passage, and act only where the case is clear.

    Finding the stored words elsewhere in the Bible says where they came
    from, not that they are the words the topic was given them for. Two rows
    can look identical here and want opposite treatment: Sadness cited at
    Matthew 5:4 holding "Blessed are the meek" needs its text replaced,
    while Anxiety cited at Psalms 55:23 holding "Cast thy care upon our
    Lord" needs its citation corrected. So nothing is preserved or rewritten
    because of where the text was found; the verdict decides, and anything
    the evidence does not settle is left alone and listed.
    """
    rows = db.execute(sql(
        'select id, category, reference, text '
        'from scripture_passages order by id')).mappings().all()
    DAMAGED = damaged_verses(db)

    # Each category describes itself from the rows that are already right.
    correct = []
    prepared = []
    for r in rows:
        ref, stored = r['reference'], (r['text'] or '').strip()
        try:
            res = resolve(ref, 'seek_curated')
        except Exception as e:
            prepared.append((r, None, '', False, f'unreadable citation: {e}'))
            continue
        if not res.verified:
            prepared.append((r, res, '', False, 'mapping not confirmed: '
                             + ('; '.join(res.notes[:1]) or 'no detail')))
            continue
        damaged = any((res.slug, c, v) in DAMAGED
                      for c, vs in res.segments for v in vs)
        try:
            cited_text = english(db, ref, 'seek_curated')
        except Incomplete as e:
            prepared.append((r, res, '', damaged, f'our text is {e}'))
            continue
        except Exception as e:
            prepared.append((r, res, '', damaged, f'{type(e).__name__}: {e}'))
            continue
        if stored and cls.squash(stored) == cls.squash(cited_text):
            correct.append((r['category'], stored))
        prepared.append((r, res, cited_text, damaged, None))
    profile = cls.build_profile(correct)

    for r, res, cited_text, damaged, problem in prepared:
        ref, stored = r['reference'], (r['text'] or '').strip()
        if problem:
            report['seek_skipped'].append((ref, r['category'], problem))
            continue
        decided = (decisions or {}).get(str(r['id']))
        if decided:
            verdict, why = decided, 'you decided this one'
        else:
            kind = 'n/a'
            if stored and cls.squash(stored) != cls.squash(cited_text):
                found = locate(db, res.slug, stored)
                cit = __import__('scripture.citation', fromlist=['parse']).parse(ref)
                ch0 = cit.segments[0].chapter if cit.segments else None
                v0 = (cit.segments[0].verses[0][0]
                      if cit.segments and cit.segments[0].verses else None)
                kind = cls.shape(res.slug, ch0, v0, found)
            else:
                found = None
            verdict, why = cls.verdict(profile, r['category'], stored,
                                       cited_text, kind, damaged)

        if verdict == 'preserve unchanged':
            report['seek_unchanged'] += 1
            continue

        if verdict == 'manual review':
            report['seek_manual'].append(
                (r['id'], r['category'], ref, why, stored, cited_text))
            continue

        if verdict == 'correct the citation':
            found = found or locate(db, res.slug, stored)
            if not found:
                report['seek_manual'].append(
                    (r['id'], r['category'], ref,
                     'its words should be kept but they are not in our text, so '
                     'there is no citation to correct it to', stored, cited_text))
                continue
            chapter, verses = found
            better = citation_for(resolve, ref.rsplit(' ', 1)[0],
                                  'seek_curated', chapter, verses)
            report['seek_citation'].append(
                (r['id'], r['category'], ref, better, res.slug, chapter, verses,
                 stored, cited_text, why))
            if apply_citations and better:
                db.execute(sql('update scripture_passages set reference = :ref, '
                               'verse_start = :a, verse_end = :b where id = :id'),
                           {'ref': better, 'a': verses[0], 'b': verses[-1],
                            'id': r['id']})
            continue

        # correct the text
        report['seek_changed'].append(
            (r['id'], r['category'], ref, stored, cited_text, why))
        if not apply_changes:
            continue
        # An approved list is required to write. The classification above is
        # a recommendation; rewriting curated content goes the same way as
        # the Bible repairs, off an explicit list of row ids with the text
        # each is expected to be holding, reviewed before use.
        if approved is None:
            report['seek_blocked'].append(
                (r['id'], ref, 'no approved list was given, so nothing is '
                 'rewritten; see --approved'))
            continue
        if r['id'] not in approved:
            report['seek_blocked'].append(
                (r['id'], ref, 'not on the approved list'))
            continue
        if approved[r['id']].strip() != stored.strip():
            report['seek_blocked'].append(
                (r['id'], ref, 'the stored text is not what the approved list '
                 'expects, so the list was written against different data'))
            continue
        db.execute(sql('update scripture_passages set text = :t where id = :id '
                       'and text = :old'),
                   {'t': cited_text, 'old': stored, 'id': r['id']})
        report['seek_written'].append(r['id'])


def cached_readings(db, apply_changes, report, approved_readings=None):
    DAMAGED = damaged_verses(db)
    cols = ', '.join(c for slot in READING_SLOTS for c in slot)
    rows = db.execute(sql(
        f'select id, date, {cols} from daily_content order by date')).mappings().all()
    for r in rows:
        updates = {}
        # Whether this date produced any outcome at all: a proposal, a
        # hold-back or a skip. `updates` cannot answer that, because it is
        # filled only on an apply, so counting it reported every date in a
        # dry run as needing no change -- including the ones whose proposed
        # replacements were printed underneath.
        touched = False
        for ref_col, en_col in READING_SLOTS:
            ref = r[ref_col]
            if not ref:
                continue
            try:
                res = resolve(ref, 'daily_readings')
            except Exception as e:
                touched = True
                report['readings_skipped'].append((r['date'], ref, f'unreadable citation: {e}'))
                continue
            if not res.verified:
                touched = True
                report['readings_skipped'].append(
                    (r['date'], ref, 'mapping not confirmed: '
                     + ('; '.join(res.notes[:1]) or 'no detail')))
                continue
            if any((res.slug, c, v) in DAMAGED for c, vs in res.segments for v in vs):
                touched = True
                report['readings_skipped'].append(
                    (r['date'], ref, 'our own text is missing words in one of these '
                     'verses; repair it first with classify_markup_damage.py '
                     'and repair_markup_damage.py'))
                continue
            try:
                fresh = english(db, ref, 'daily_readings')
            except Incomplete as e:
                touched = True
                report['readings_skipped'].append((r['date'], ref, f'our text is {e}'))
                continue
            except Exception as e:
                touched = True
                report['readings_skipped'].append((r['date'], ref, f'{type(e).__name__}: {e}'))
                continue
            stored = (r[en_col] or '').strip()
            if not fresh or fresh == stored:
                continue
            # The lectionary citation states which passage the day calls
            # for, so a cached reading is wrong when it holds the wrong
            # verses. It is not wrong because its spelling differs from
            # ours: that is our own two transcriptions of the 1582/1610
            # disagreeing, and rewriting on it would import the 2,450
            # unresolved single-word differences into the Mass readings.
            # scripture/readings.py decides which of the two it is, by
            # measuring every long run against an actual verse.
            verses, pool = reading_verses(db, ref)
            verified_selection = (
                f'nabre|{mapping.citation_key(ref)}'
                in mapping.REVIEWED_CITATIONS)
            call, why = rd.verdict(stored, verses, pool, verified_selection)
            if call == 'leave':
                touched = True
                report['readings_held'].append(
                    (r['date'], slot_name(en_col), ref, why, stored, fresh))
                continue
            # 'repair' touches only the confirmed defect in the cached text.
            # 'rewrite' replaces the passage, because the verses are wrong.
            proposed = rd.repair_cached(stored) if call == 'repair' else fresh
            touched = True
            report['readings_detail'].append(
                (r['date'], slot_name(en_col), en_col, ref, stored, proposed,
                 f'{call}: {why}'))
            if not apply_changes:
                continue
            # An approved manifest is required to write, the same way the
            # Bible repairs and the Seek corrections are.
            key = (str(r['date']), en_col)
            if approved_readings is None:
                report['readings_blocked'].append(
                    (r['date'], slot_name(en_col), 'no approved manifest was '
                     'given, so nothing is rewritten; see --approved-readings'))
                continue
            if key not in approved_readings:
                report['readings_blocked'].append(
                    (r['date'], slot_name(en_col), 'not on the approved manifest'))
                continue
            want_before, want_after, want_ref = approved_readings[key]
            if want_ref.strip() != (ref or '').strip():
                report['readings_blocked'].append(
                    (r['date'], slot_name(en_col), f'the manifest was reviewed '
                     f'under {want_ref!r} and this row now cites {ref!r}, so '
                     'the passage it approved is not the passage here'))
                continue
            if want_before.strip() != stored.strip():
                report['readings_blocked'].append(
                    (r['date'], slot_name(en_col), 'the cached text is not what '
                     'the manifest expects, so it was written against other data'))
                continue
            updates[en_col] = want_after
        if not touched:
            report['readings_unchanged'] += 1
        if not updates:
            continue
        report['readings_changed'].append((r['date'], sorted(updates)))
        if not apply_changes:
            continue
        for col, after in updates.items():
            before, _rep, want_ref = approved_readings[(str(r['date']), col)]
            ref_col = next(rc for rc, ec in READING_SLOTS if ec == col)
            res = db.execute(sql(
                f'update daily_content set {col} = :after where id = :id '
                f'and coalesce({col}, \'\') = :before '
                f'and coalesce({ref_col}, \'\') = :ref'),
                {'after': after, 'before': before, 'ref': want_ref,
                 'id': r['id']})
            if res.rowcount != 1:
                raise RuntimeError(
                    f"{r['date']} {col}: the update matched {res.rowcount} "
                    'row(s), not 1. The cached text changed under this run, so '
                    'every reading in it has been rolled back.')
            report['readings_written'].append((str(r['date']), col))


APPROVED_SEEK = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'migrations', 'approved-seek-text.json')


def load_approved(path):
    """{row id: expected existing text} for the rows cleared to be rewritten.

    A text correction is a rewrite of curated content, so it goes the same
    way as the Bible repairs: an explicit list of row ids with the text each
    row is expected to be holding right now. A row missing from the list is
    reported and left alone, and a row whose stored text has moved since the
    list was written is reported and left alone, so the list cannot be
    applied to a database it was not reviewed against.
    """
    with open(path) as fh:
        data = json.load(fh)
    rows = data['rows'] if isinstance(data, dict) else data
    out = {}
    for i, r in enumerate(rows):
        for k in ('id', 'expected_current'):
            if not str(r.get(k, '')).strip():
                raise SystemExit(f'{path}: entry {i} is missing {k}. Every row '
                                 'needs its id and the text it expects to find.')
        out[int(r['id'])] = r['expected_current']
    return out


APPROVED_READINGS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'migrations', 'approved-readings.json')

READING_REQUIRED = ('date', 'field', 'reference', 'replacement')
READING_FIELDS = frozenset(c for slot in READING_SLOTS for c in slot)
# expected_current is required to be present but may be empty, because a
# reading that has never been cached is legitimately empty and there is then
# nothing for it to be expected to hold.


def load_approved_readings(path):
    """{(date, field): (expected text, replacement)} for the cleared readings.

    Same shape as the Bible repairs and the Seek corrections: the date, the
    column, the citation it was reviewed under, the text the row is expected
    to be holding, and the exact text to put there. A reading missing from
    the list is left alone, and a reading whose cached text has moved since
    the list was written is left alone, so a manifest cannot be applied to a
    database it was not reviewed against.
    """
    try:
        with open(path) as fh:
            data = json.load(fh)
    except OSError as e:
        raise SystemExit(f'{path}: {e.strerror}. Write a manifest with '
                         '--write-manifest, read it, then pass it here.')
    except ValueError as e:
        raise SystemExit(f'{path} is not a readings manifest: {e}. Write one '
                         'with --write-manifest, read it, then pass it here.')
    if isinstance(data, dict) and 'readings' not in data:
        raise SystemExit(f'{path} has no "readings" list. Write one with '
                         '--write-manifest.')
    rows = data['readings'] if isinstance(data, dict) else data
    out = {}
    for i, r in enumerate(rows):
        missing = [k for k in READING_REQUIRED if not str(r.get(k, '')).strip()]
        if 'expected_current' not in r:
            missing.append('expected_current')
        if missing:
            raise SystemExit(
                f'{path}: entry {i} is missing {", ".join(missing)}. Every '
                'reading needs its date, field, reference, the text it '
                'expects to find and the exact replacement.')
        if r['expected_current'].strip() == r['replacement'].strip():
            raise SystemExit(f'{path}: entry {i} ({r["date"]} {r["field"]}) '
                             'replaces the text with itself.')
        if r['field'] not in READING_FIELDS:
            raise SystemExit(f'{path}: entry {i} names the field '
                             f'{r["field"]!r}, which is not a reading column. '
                             f'One of: {", ".join(sorted(READING_FIELDS))}.')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(r['date'])):
            raise SystemExit(f'{path}: entry {i} has the date {r["date"]!r}, '
                             'which is not YYYY-MM-DD.')
        key = (str(r['date']), r['field'])
        if key in out:
            raise SystemExit(f'{path}: {key[0]} {key[1]} appears twice. Two '
                             'entries for one reading means one of them was '
                             'not reviewed against the other.')
        out[key] = (r['expected_current'] or '', r['replacement'],
                    r['reference'])
    return out


def write_manifest(path, report):
    """Turn this run's proposed reading changes into a reviewable manifest."""
    rows = [dict(date=str(d), field=field, reference=ref,
                 expected_current=before, replacement=after, why=why)
            for d, slot, field, ref, before, after, why in report['readings_detail']]
    with open(path, 'w') as fh:
        json.dump({'reviewed': 'proposed cached-reading replacements',
                   'note': 'read every entry before passing this to --approved-readings',
                   'readings': rows}, fh, indent=1)
    return len(rows)


def main(apply_changes, apply_citations=False, decisions=None,
         do_seek=True, do_readings=True, approved=None,
         approved_readings=None, manifest=None):
    db = SessionLocal()
    report = {
        'seek_changed': [], 'seek_unchanged': 0, 'seek_skipped': [],
        'seek_citation': [], 'seek_manual': [],
        'readings_changed': [], 'readings_unchanged': 0, 'readings_skipped': [],
        'readings_citation': [], 'readings_detail': [], 'readings_held': [],
        'seek_blocked': [], 'seek_written': [],
        'readings_blocked': [], 'readings_written': [],
    }
    try:
        if do_seek:
            seek_passages(db, apply_changes, report, apply_citations,
                          decisions, approved)
        if do_readings:
            cached_readings(db, apply_changes, report, approved_readings)
        if apply_changes or apply_citations:
            db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    if not do_seek:
        print('Seek passages were not looked at (--readings-only).')
    if not do_readings:
        print('Cached readings were not looked at (--seek-only).')
    if manifest and do_readings:
        n = write_manifest(manifest, report)
        print(f'Wrote {manifest}  ({n} proposed replacement(s))')
        print('  Read it, then apply with:')
        print(f'    --readings-only --approved-readings {manifest} --apply')

    if do_seek:
        print('Seek passages')
        print(f'  preserve unchanged     {report["seek_unchanged"]}')
        print(f'  correct the citation   {len(report["seek_citation"])}')
        print(f'  correct the text       {len(report["seek_changed"])}')
        print(f'  manual review          {len(report["seek_manual"])}')
        print(f'  skipped                {len(report["seek_skipped"])}')

    if do_seek and report['seek_blocked']:
        print('\n  --------------------------------------------------------')
        print('  NOT REWRITTEN: NOT CLEARED BY THE APPROVED LIST')
        print('  --------------------------------------------------------')
        print(f'  {len(report["seek_blocked"])} row(s). A text correction rewrites')
        print('  curated content, so it needs an explicit list of row ids and')
        print('  the text each row is expected to be holding. Write the list,')
        print('  review it, then pass --approved FILE.')
        for pid, ref, why in report['seek_blocked']:
            print(f'      #{pid}  {ref}: {why}')
    if do_seek and report['seek_written']:
        print(f'\n  rewritten from the approved list: '
              f'{len(report["seek_written"])} row(s) '
              f'{report["seek_written"]}')

    if do_seek and report['seek_manual']:
        print('\n  --------------------------------------------------------')
        print('  MANUAL REVIEW: nothing was done to these')
        print('  --------------------------------------------------------')
        for pid, cat, ref, why, stored, cited in report['seek_manual']:
            print(f'\n  #{pid}  {cat}  |  {ref}')
            print(f'      {why}')
            print(f'      STORED  : {stored}')
            print(f'      CITATION: {cited or "(nothing)"}')

    if do_seek and report['seek_citation']:
        print('\n  --------------------------------------------------------')
        print('  PASSAGES WHOSE CITATION IS WRONG, NOT THEIR TEXT')
        print('  --------------------------------------------------------')
        print('  The words stored here are scripture, found elsewhere in the')
        print('  same book. Nothing was rewritten. Each needs its reference')
        print('  corrected instead; where a corrected reference is given it')
        print('  has been checked by resolving it back to these verses.')
        for (pid, cat, ref, better, slug, chapter, verses,
             stored, would, why) in report['seek_citation']:
            span = (f'{verses[0]}-{verses[-1]}' if len(verses) > 1
                    else f'{verses[0]}')
            print(f'\n  #{pid}  {cat}')
            print(f'      citation says     {ref}')
            print(f'      text actually is  {slug} {chapter}:{span}')
            print(f'      corrected citation'
                  f'{"":2}{better if better else "(none found; needs a human)"}')
            print(f'      text kept:        {stored}')
            print(f'      would have become: {would}')
    if do_seek and report['seek_changed']:
        print('\n  --------------------------------------------------------')
        print('  CORRECT THE TEXT')
        print('  --------------------------------------------------------')
    for pid, cat, ref, before, after, why in report['seek_changed']:
        print(f'\n  #{pid}  {cat}  |  {ref}')
        print(f'      {why}')
        print(f'      was: {before or "(empty)"}')
        print(f'      now: {after}')
    if do_seek and report['seek_skipped']:
        print('\n  every skipped Seek passage:')
        for ref, cat, why in report['seek_skipped']:
            print(f'    {ref:<26} {cat:<24} {why}')

    if do_readings:
        print('\nCached daily readings')
        proposed = report['readings_detail']
        rewrites = [p for p in proposed if p[6].startswith('rewrite')]
        repairs = [p for p in proposed if p[6].startswith('repair')]
        print(f'  readings proposed          {len(proposed)}'
              f'   across {len({p[0] for p in proposed})} date(s)')
        print(f'      of which rewritten     {len(rewrites)}'
              '   (the verses served are wrong)')
        print(f'      of which repaired      {len(repairs)}'
              '   (right verses, one confirmed defect)')
        print(f'  readings written           {len(report["readings_written"])}'
              + ('' if apply_changes else '   (nothing is written without --apply)'))
        print(f'  readings not cleared       {len(report["readings_blocked"])}')
        print(f'  readings held back         {len(report["readings_held"])}'
              '   (right verses, wording undetermined)')
        print(f'  dates needing no change    {report["readings_unchanged"]}')
        print(f'  citations skipped          {len(report["readings_skipped"])}')
        print()
        print('  A citation like "Matthew 5:1-12a" is served as whole verses:')
        print('  the letter suffix says where the lectionary stops mid-verse,')
        print('  and we serve verse 12 entire. That is unchanged, and the')
        print('  USCCB and NABRE were used here only to check which verses a')
        print('  reading is and how they are numbered, never as the text.')

    if do_readings and report['readings_detail']:
        print('\n  --------------------------------------------------------')
        print('  EVERY CACHED READING THAT WOULD CHANGE, IN FULL')
        print('  --------------------------------------------------------')
        print('  Each one holds the wrong verses: a verse the citation does')
        print('  not name, a verse said twice, or a verse missing. The reason')
        print('  names the verse it turns on.')
        for d, slot, _col, ref, before, after, why in report['readings_detail']:
            print(f'\n  {d}  {slot}  {ref}')
            print(f'      why: {why}')
            print(f'      was: {before or "(empty)"}')
            print(f'      now: {after}')

    if do_readings and report['readings_blocked']:
        print('\n  --------------------------------------------------------')
        print('  NOT REWRITTEN: NOT CLEARED BY THE APPROVED MANIFEST')
        print('  --------------------------------------------------------')
        print(f'  {len(report["readings_blocked"])} reading(s). Write the')
        print('  manifest with --write-manifest, read it, then pass it to')
        print('  --approved-readings along with --apply.')
        for d, slot, why in report['readings_blocked']:
            print(f'      {d}  {slot}: {why}')
    if do_readings and report['readings_written']:
        print(f'\n  rewritten from the manifest: '
              f'{len(report["readings_written"])} reading(s)')

    if do_readings and report['readings_held']:
        print('\n  --------------------------------------------------------')
        print('  HELD BACK: THE RIGHT VERSES ARE ALREADY CACHED')
        print('  --------------------------------------------------------')
        print('  Our Bible and the cached text are two transcriptions of the')
        print('  same printed page and they disagree a word at a time: quire')
        print('  against choir, Marie against Mary, Aegypt against Egypt, &')
        print('  against and. The direction is not consistent either, so')
        print('  neither side is the authority. These are the same')
        print('  differences already set aside for printed-edition')
        print('  verification, and rewriting readings on them would bring the')
        print('  whole unresolved pile into the Mass readings.')
        for d, slot, ref, why, before, after in report['readings_held']:
            print(f'\n  {d}  {slot}  {ref}')
            print(f'      {why}')
            print(f'      cached: {before}')
            print(f'      ours  : {after}')

    if False:
        print('\n  --------------------------------------------------------')
        print('  CACHED READINGS WHOSE CITATION IS WRONG, NOT THEIR TEXT')
        print('  --------------------------------------------------------')
        for (d, slot, ref, better, slug, chapter, verses,
             stored, would) in report['readings_citation']:
            span = (f'{verses[0]}-{verses[-1]}' if len(verses) > 1
                    else f'{verses[0]}')
            print(f'\n  {d}  {slot}')
            print(f'      citation says     {ref}')
            print(f'      text actually is  {slug} {chapter}:{span}')
            print(f'      corrected citation  '
                  f'{better if better else "(none found; needs a human)"}')
            print(f'      text kept:        {stored}')
            print(f'      would have become: {would}')
    if do_readings and report['readings_skipped']:
        print('\n  every skipped reading citation:')
        for d, ref, why in report['readings_skipped']:
            print(f'    {d}  {ref:<42} {why}')

    print('\nSpanish text was not touched: the Torres Amat set is incomplete, '
          'so a non-empty row is not evidence the passage is whole.')
    if not apply_changes and not apply_citations:
        print('Nothing was written. Re-run with --apply to rewrite text, or')
        print('--apply-citations to correct the references of passages whose')
        print('text is right but whose citation points elsewhere.')


def _decisions(argv):
    """--decisions FILE: your verdicts, one "id verdict" per line.

    Overrides what this script worked out, for the rows where it was wrong
    or where it declined to choose.
    """
    if '--decisions' not in argv:
        return None
    path = argv[argv.index('--decisions') + 1]
    out = {}
    for line in open(path):
        line = line.split('#')[0].strip()
        if not line:
            continue
        rid, _, verdict = line.partition(' ')
        verdict = verdict.strip()
        if verdict in ('preserve unchanged', 'correct the text',
                       'correct the citation', 'manual review'):
            out[rid.strip()] = verdict
        else:
            raise SystemExit(f'{path}: {verdict!r} is not a verdict')
    return out


def _cli(argv):
    """The two halves run on their own so either can be applied alone."""
    seek = '--readings-only' not in argv
    readings = '--seek-only' not in argv
    if '--seek-only' in argv and '--readings-only' in argv:
        raise SystemExit('--seek-only and --readings-only are opposites.')
    approved = None
    if '--approved' in argv:
        approved = load_approved(argv[argv.index('--approved') + 1])
    elif os.path.exists(APPROVED_SEEK):
        approved = load_approved(APPROVED_SEEK)
    approved_readings = None
    if '--approved-readings' in argv:
        approved_readings = load_approved_readings(
            argv[argv.index('--approved-readings') + 1])
    elif os.path.exists(APPROVED_READINGS):
        approved_readings = load_approved_readings(APPROVED_READINGS)
    manifest = None
    if '--write-manifest' in argv:
        manifest = argv[argv.index('--write-manifest') + 1]
        if '--apply' in argv:
            raise SystemExit('--write-manifest is a read-only step. Run it, '
                             'read the manifest, then apply with '
                             '--approved-readings.')
    return dict(apply_changes='--apply' in argv,
                apply_citations='--apply-citations' in argv,
                decisions=_decisions(argv),
                do_seek=seek, do_readings=readings, approved=approved,
                approved_readings=approved_readings, manifest=manifest)


if __name__ == '__main__':
    main(**_cli(sys.argv[1:]))
