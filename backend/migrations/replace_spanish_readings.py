"""Re-resolve every cached Spanish reading against the new Spanish Bible.

The Spanish readings are filled in on first request and cached, and the
filling only happens when the slot is empty. So replacing the Spanish Bible
does not touch a reading that already has text: it keeps whatever the old
incomplete set produced, which is the wrong wording where the old set was
short and the wrong verses where the old numbering heuristic guessed. Saying
this needed no migration was wrong.

This re-resolves **every populated Spanish reading**, not only the empty
ones, and shows what would change.

    python3 migrations/replace_spanish_readings.py \\
        --write-manifest migrations/approved-spanish-readings.json

    python3 migrations/replace_spanish_readings.py \\
        --approved migrations/approved-spanish-readings.json --apply

Dry run by default, and --write-manifest refuses to run with --apply. The
apply does only what the manifest says, checks the citation and the existing
text before writing, carries both into the UPDATE, and rolls the whole run
back on any surprise. Same safeguards as the English readings replacement.

The English text columns are never read for substitution and never written.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from services import (spanish_reading_text,                  # noqa: E402
                      spanish_edition_ready)                 # noqa: E402
from scripture import spanish as sp                       # noqa: E402
from migrations import _manifest                          # noqa: E402

SLOTS = (
    ('first_reading_ref', 'first_reading_text_es', 'first reading'),
    ('psalm_ref', 'psalm_text_es', 'psalm'),
    ('second_reading_ref', 'second_reading_text_es', 'second reading'),
    ('gospel_ref', 'gospel_text_es', 'gospel'),
)


def proposed(db, reference):
    """(text, kind, detail) for one citation.

    `kind` is one of: ok, partial, unavailable, incomplete-data,
    unresolvable. The last two are not edition omissions and must never be
    reported as though they were.
    """
    text, absent, missing, notes = spanish_reading_text(db, reference)
    if notes and not text and not absent and not missing:
        return None, 'unresolvable', '; '.join(notes)
    if missing:
        return None, 'incomplete-data', (
            'mapped verse(s) not in bible_verses_es: '
            + ', '.join(f'{c}:{v}' for c, v in missing)
            + '. This is our import, not the edition. Import the Spanish '
              'Bible first.')
    if absent and not text:
        return sp.UNAVAILABLE_ES, 'unavailable', (
            'not in this edition: '
            + ', '.join(f'{c}:{v}' for c, v in absent))
    if absent:
        return f'{text} [{sp.UNAVAILABLE_ES}]', 'partial', (
            'partly in this edition; absent: '
            + ', '.join(f'{c}:{v}' for c, v in absent))
    return text, 'ok', ''


def addresses(db, reference):
    """The native (chapter, verse) rows this citation reads from."""
    from services import resolved_segments, spanish_segments
    try:
        slug, segments = resolved_segments(reference, 'daily_readings')
    except Exception:
        return []
    rows, _absent, _notes = spanish_segments(slug, segments)
    return [f'{slug} {c}:{v}' for c, v in rows]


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

    db = SessionLocal()
    try:
        ready, why = spanish_edition_ready(db)
        if not ready:
            print('NOTHING TO REPORT ON YET')
            print('=' * 76)
            print(f'  {why}')
            print()
            print('  This step reads the new Spanish Bible, so it runs after')
            print('  the import, not before:')
            print()
            print('    python3 migrations/import_spanish_bible.py --apply')
            return 1

        cols = ', '.join(c for slot in SLOTS for c in slot[:2])
        rows = db.execute(sql(
            f'select id, date, {cols} from daily_content order by date')
        ).mappings().all()

        buckets = collections.defaultdict(list)
        entries, writes = [], []
        for r in rows:
            for ref_col, es_col, label in SLOTS:
                ref, had = r[ref_col], (r[es_col] or '').strip()
                if not ref:
                    continue
                text, kind, detail = proposed(db, ref)
                where = f'{r["date"]} {es_col}'
                if text is None:
                    buckets[kind].append((where, label, ref, had, None, detail, []))
                    continue
                if text.strip() == had:
                    buckets['unchanged'].append(
                        (where, label, ref, had, text, detail, []))
                    continue
                used = addresses(db, ref)
                row = (where, label, ref, had, text, detail, used)
                if kind in ('unavailable', 'partial'):
                    buckets[kind].append(row)
                else:
                    buckets['would change' if had else 'would fill'].append(row)
                entries.append({'key': where, 'reference': ref,
                                'expected_current': had, 'replacement': text})
                # `raw` is the stored value exactly as the column holds it,
                # including any trailing space and None-vs-empty. The
                # compare-and-swap has to match on that and not on the
                # stripped form, or the guard passes while the row it meant
                # to protect is a different string.
                writes.append((r['id'], es_col, ref, had, text, where,
                               r[es_col]))

        print('SPANISH DAILY READINGS')
        print('=' * 76)
        print(f'  {len(rows)} cached date(s)')
        for kind in ('would change', 'would fill', 'unchanged', 'unavailable',
                     'partial', 'incomplete-data', 'unresolvable'):
            print(f'  {len(buckets[kind]):5}  {kind}')
        print()
        print('  "would change" is the point of this migration: a reading that')
        print('  already has Spanish text keeps it forever otherwise, because')
        print('  the cache only fills an empty slot.')
        print('  English text columns are not read for substitution and not')
        print('  written.')

        for kind in ('would change', 'would fill', 'unavailable', 'partial',
                     'incomplete-data', 'unresolvable'):
            if not buckets[kind]:
                continue
            print()
            print(kind.upper())
            print('=' * 76)
            for where, label, ref, had, text, detail, used in buckets[kind]:
                print(f'\n  {where}  ({label})  |  {ref}')
                print(f'      now : {had or "(empty)"}')
                print(f'      new : {text if text is not None else "(nothing written)"}')
                if used:
                    print(f'      from: {", ".join(used)}')
                if detail:
                    print(f'      note: {detail}')

        if manifest:
            n = _manifest.write(manifest, entries,
                                'proposed Spanish daily reading replacements')
            print()
            print(f'Wrote {manifest}  ({n} proposed replacement(s))')
            print('  Read it, then apply with --approved.')

        if not apply_changes:
            print()
            print(f'{len(writes)} reading(s) would be written. '
                  'Nothing was written; re-run with --approved FILE --apply.')
            return 0

        blocked, written = [], []
        try:
            for rid, es_col, ref, had, text, where, raw in writes:
                ok, why = _manifest.clear(approved, where, ref, had, text)
                if not ok:
                    blocked.append((where, why))
                    continue
                res = db.execute(sql(
                    f'update daily_content set {es_col} = :new where id = :id '
                    f'and coalesce({es_col}, \'\') = :old '
                    f'and coalesce({ref_col_for(es_col)}, \'\') = :ref'),
                    {'new': text, 'old': raw if raw is not None else '',
                     'ref': ref, 'id': rid})
                if res.rowcount != 1:
                    raise RuntimeError(
                        f'{where}: the update matched {res.rowcount} row(s), '
                        'not 1. The cached text changed under this run, so '
                        'every reading in it has been rolled back.')
                written.append(where)
            if blocked:
                raise RuntimeError(
                    f'{len(blocked)} reading(s) were not cleared by the '
                    'manifest, so nothing is written: this runs whole or not '
                    'at all. ' + '; '.join(f'{w}: {y}' for w, y in blocked[:4]))
            # Inside the same transaction: see the note in
            # spanish_seek_report.py. Until this is set, every Spanish
            # reading resolves live and the cached column is ignored.
            db.execute(sql(
                'update bible_editions_es set readings_migrated = 1'))
            db.commit()
        except Exception as e:
            db.rollback()
            print()
            print(f'NOTHING WAS WRITTEN: {e}')
            return 1

        print()
        print(f'{len(written)} reading(s) written. English untouched.')
        print('  Spanish readings will now serve these cached rows rather')
        print('  than resolving every request live.')
        return 0
    finally:
        db.close()


def ref_col_for(es_col):
    for ref_col, col, _label in SLOTS:
        if col == es_col:
            return ref_col
    raise KeyError(es_col)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
