"""What the new Spanish Bible would do to the curated Seek passages.

Read-only. Every Seek row's citation is resolved to shared Douay addresses
the same way the English side resolves it, then translated into this
edition's numbering by scripture/spanish.py and read out of
bible_verses_es. The report shows, per row, the existing Spanish text, the
proposed text, the native verse addresses it came from, and anything the
edition does not contain.

    python3 migrations/spanish_seek_report.py                  # report
    python3 migrations/spanish_seek_report.py --apply          # write text_es

Three outcomes per row:

    missing       no Spanish text now, and the edition has the passage.
                  These are the rows the old incomplete set could not fill.
    partial       the edition has some of the cited verses and not others.
                  The text is served with the Spanish notice appended, so a
                  short passage is never passed off as whole.
    unavailable   the edition has none of it. The notice is the text.

English `text` is never read or written by this script.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from services import (resolved_segments, spanish_segments,   # noqa: E402
                      spanish_edition_ready)                 # noqa: E402
from scripture import spanish as sp                       # noqa: E402
from migrations import _manifest                          # noqa: E402

# Seek citations are written in our own verse numbers, which the English
# work established from 1,196 of 1,216 witnesses. So they resolve through
# the seek convention, not the lectionary one.
SOURCE = 'seek_curated'


def spanish_for(db, reference):
    """(text, addresses used, absent, missing, notes).

    `absent` is what this edition does not contain. `missing` is what the
    mapping says exists and bible_verses_es does not have, which is our
    import being incomplete rather than a fact about an 1884 printing. They
    were one list before, which would have reported a broken import as an
    edition omission.
    """
    try:
        slug, segments = resolved_segments(reference, SOURCE)
    except Exception as e:
        return None, [], [], [], [f'{type(e).__name__}: {e}']
    rows, absent, notes = spanish_segments(slug, segments)
    parts, used, missing = [], [], []
    for chapter, verse in rows:
        got = db.execute(sql(
            'select text from bible_verses_es where book_slug=:s '
            'and chapter_num=:c and verse_num=:v'),
            {'s': slug, 'c': chapter, 'v': verse}).scalar()
        if got and got.strip():
            parts.append(got.strip())
            used.append(f'{slug} {chapter}:{verse}')
        else:
            missing.append((chapter, verse))
            notes.append(f'{slug} {chapter}:{verse} is mapped but not in '
                         'bible_verses_es: import the Spanish Bible first')
    return ' '.join(parts).strip(), used, absent, missing, notes


def main(argv):
    apply_changes = '--apply' in argv
    manifest = None
    if '--write-manifest' in argv:
        manifest = argv[argv.index('--write-manifest') + 1]
        if apply_changes:
            raise SystemExit('--write-manifest is a read-only step. Run it, '
                             'read the manifest, then apply with --approved.')
    approved = None
    if '--approved' in argv:
        approved = _manifest.load(argv[argv.index('--approved') + 1])
    db = SessionLocal()
    try:
        ready, why = spanish_edition_ready(db)
        if not ready:
            print('NOTHING TO REPORT ON YET')
            print('=' * 74)
            print(f'  {why}')
            print()
            print('  This step reads the new Spanish Bible, so it runs after')
            print('  the import, not before:')
            print()
            print('    python3 migrations/import_spanish_bible.py --apply')
            return 1

        rows = db.execute(sql(
            'select id, category, reference, text, text_es from '
            'scripture_passages order by id')).mappings().all()

        buckets = collections.defaultdict(list)
        for r in rows:
            text_es, used, absent, missing, notes = spanish_for(db, r['reference'])
            had = (r['text_es'] or '').strip()
            if text_es is None:
                buckets['citation unresolvable'].append(
                    (r, had, None, [], absent, notes))
                continue
            if missing:
                # Our data, not the edition. Never written and never
                # described as an edition omission.
                buckets['incomplete data'].append(
                    (r, had, None, used, missing, notes))
                continue
            if absent and not text_es:
                proposed = sp.UNAVAILABLE_ES
                kind = 'unavailable'
            elif absent:
                proposed = f'{text_es} [{sp.UNAVAILABLE_ES}]'
                kind = 'partial'
            else:
                proposed = text_es
                kind = 'missing' if not had else (
                    'unchanged' if had == proposed else 'would change')
            if kind == 'missing' and had:
                kind = 'unchanged' if had == proposed else 'would change'
            buckets[kind].append((r, had, proposed, used, absent, notes))

        print('SPANISH SEEK PASSAGES')
        print('=' * 74)
        print(f'  {len(rows)} curated passage(s)')
        for kind in ('missing', 'partial', 'unavailable', 'would change',
                     'unchanged', 'incomplete data', 'citation unresolvable'):
            print(f'  {len(buckets[kind]):5}  {kind}')
        print()
        print('  The English text column is not read or written here.')

        for kind in ('missing', 'partial', 'unavailable', 'would change',
                     'incomplete data', 'citation unresolvable'):
            if not buckets[kind]:
                continue
            print()
            print(kind.upper())
            print('=' * 74)
            for r, had, proposed, used, absent, notes in buckets[kind]:
                print(f'\n  #{r["id"]}  {r["category"]}  |  {r["reference"]}')
                print(f'      now : {had or "(empty)"}')
                print(f'      new : {proposed if proposed is not None else "(none)"}')
                if used:
                    print(f'      from: {", ".join(used)}')
                if absent:
                    print('      not in this edition: ' +
                          ', '.join(f'{c}:{v}' for c, v in absent))
                for n in notes:
                    print(f'      note: {n}')

        writable = [b for k in ('missing', 'partial', 'unavailable',
                                'would change') for b in buckets[k]]
        if manifest:
            n = _manifest.write(
                manifest,
                [{'key': str(r['id']), 'reference': r['reference'],
                  'expected_current': had, 'replacement': prop}
                 for r, had, prop, _u, _a, _n in writable],
                'proposed Spanish Seek replacements')
            print()
            print(f'Wrote {manifest}  ({n} proposed replacement(s))')
            print('  Read it, then apply with --approved.')

        if not apply_changes:
            print()
            print(f'{len(writable)} row(s) would have text_es written. '
                  'Nothing was written; re-run with --approved FILE --apply.')
            return 0

        blocked, written = [], []
        try:
            for r, had, prop, _u, _a, _n in writable:
                ok, why = _manifest.clear(approved, r['id'], r['reference'],
                                          had, prop)
                if not ok:
                    blocked.append((r['id'], why))
                    continue
                res = db.execute(sql(
                    'update scripture_passages set text_es = :t where '
                    'id = :id and coalesce(text_es, \'\') = :old '
                    'and reference = :ref'),
                    {'t': prop,
                     # the stored value exactly as the column holds it
                     'old': r['text_es'] if r['text_es'] is not None else '',
                     'ref': r['reference'], 'id': r['id']})
                if res.rowcount != 1:
                    raise RuntimeError(
                        f'#{r["id"]}: the update matched {res.rowcount} '
                        'row(s), not 1, so the whole run is rolled back.')
                written.append(r['id'])
            if blocked:
                raise RuntimeError(
                    f'{len(blocked)} row(s) were not cleared by the manifest, '
                    'so nothing is written: this runs whole or not at all. '
                    + '; '.join(f'#{i}: {y}' for i, y in blocked[:4]))
            # Inside the same transaction: this surface's cached Spanish
            # is now the current dataset's, so it may be served. Until
            # this is set, every Seek response resolves live and ignores
            # the column, because the column held text written against the
            # dataset this one replaced.
            db.execute(sql('update bible_editions_es set seek_migrated = 1'))
            db.commit()
        except Exception as e:
            db.rollback()
            print()
            print(f'NOTHING WAS WRITTEN: {e}')
            return 1

        print()
        print(f'{len(written)} row(s) written. English untouched.')
        print('  Spanish Seek will now serve these cached rows rather than')
        print('  resolving every request live.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
