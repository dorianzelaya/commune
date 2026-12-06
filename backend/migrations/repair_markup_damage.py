"""Repair the verses on a reviewed list, all of them or none.

This takes a file and does what the file says. It works out nothing for
itself: no similarity score, no shape of the missing span, no guess about
which tag the words came from. Those questions were settled by
classify_markup_damage.py reading the cached raw responses, and the answers
were reviewed by a person before they reached this script.

Each entry must carry the verse, the text we are expected to be holding
right now, the replacement, and the raw upstream line it came from. Every
entry is checked against the table before anything is written, and one
failure stops the whole run: a list where some entries have gone stale is a
list that no longer describes this database, and applying the half of it
that still fits leaves the Bible in a state nobody reviewed. So a stale or
absent entry means no writes at all, and the report says which.

The check is made twice over, once up front so the report can show it and
again inside the UPDATE itself, whose WHERE clause carries the expected
text. Between the two the only thing that can have changed the row is
something else writing to it, and then the UPDATE matches nothing, the
rowcount says so, and the transaction is rolled back whole.

A list the classifier marked incomplete is refused outright. Coverage drawn
from part of the Bible is not coverage, and the marking travels in the file
so that it cannot be missed.

    python3 migrations/repair_markup_damage.py                     # report
    python3 migrations/repair_markup_damage.py --apply
    python3 migrations/repair_markup_damage.py --list FILE

The default list is .upstream-cache/reviewed-repairs.json. Idempotent: once
a verse is repaired its text is the replacement, which the run recognises as
already done rather than as a mismatch.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LIST = os.path.join(HERE, '.upstream-cache', 'reviewed-repairs.json')

REQUIRED = ('book', 'chapter', 'verse', 'expected_current', 'replacement', 'evidence')


def load(path):
    """The repairs on the list, or SystemExit if the list cannot be trusted."""
    with open(path) as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        coverage = data.get('coverage')
        if coverage != 'complete':
            missing = data.get('chapters_missing') or []
            raise SystemExit(
                f'{path}: coverage is {coverage!r}, not "complete". '
                f'{len(missing)} chapter(s) of our text were not in the cache '
                'when this list was made, so it is not the whole list. Fill '
                'the cache with audit_upstream_text.py, run '
                'classify_markup_damage.py again, and review the result.')
        repairs = data['repairs']
    else:
        repairs = data
    for i, r in enumerate(repairs):
        missing = [k for k in REQUIRED if not str(r.get(k, '')).strip()]
        if missing:
            raise SystemExit(
                f'{path}: entry {i} is missing {", ".join(missing)}. Every entry '
                'needs the verse, the text it expects to find, the replacement '
                'and the raw line that justifies it.')
        if r['expected_current'].strip() == r['replacement'].strip():
            raise SystemExit(
                f'{path}: entry {i} ({r["book"]} {r["chapter"]}:{r["verse"]}) '
                'replaces the text with itself.')
    return repairs


def main(argv):
    path = DEFAULT_LIST
    if '--list' in argv:
        path = argv[argv.index('--list') + 1]
    if not os.path.exists(path):
        print(f'No reviewed list at {path}.')
        print('Run audit_upstream_text.py, then classify_markup_damage.py,')
        print('then read what it wrote before coming back here.')
        return 1

    repairs = load(path)
    print(f'{len(repairs)} reviewed repair(s) from {path}\n')

    db = SessionLocal()
    to_write, stale, absent, done = [], [], [], []
    try:
        for r in repairs:
            row = db.execute(sql(
                'select text from bible_verses where book_slug = :s '
                'and chapter_num = :c and verse_num = :v'),
                {'s': r['book'], 'c': r['chapter'], 'v': r['verse']}).scalar()
            where = f"{r['book']} {r['chapter']}:{r['verse']}"
            if row is None:
                absent.append((where, 'no such verse in our text'))
            elif row.strip() == r['replacement'].strip():
                done.append(where)
            elif row.strip() != r['expected_current'].strip():
                stale.append((where, row, r['expected_current']))
            else:
                to_write.append((where, r))

        for where, r in to_write:
            print(f'  {where}')
            print(f"      now  : {r['expected_current']}")
            print(f"      to be: {r['replacement']}")
            print(f"      why  : the words {r['missing']!r} sat inside a scripture "
                  f"tag in the upstream response")
        if done:
            print(f'\n  already repaired, nothing to do: {len(done)}')
            for where in done:
                print(f'      {where}')
        if absent:
            print(f'\n  NOT IN OUR TEXT: {len(absent)}')
            for where, why in absent:
                print(f'      {where}: {why}')
        if stale:
            print(f'\n  OUR TEXT IS NOT WHAT THE LIST EXPECTS: {len(stale)}')
            for where, have, want in stale:
                print(f'\n      {where}')
                print(f'          we hold : {have}')
                print(f'          expected: {want}')

        if stale or absent:
            print()
            print('=' * 66)
            print(f'NOTHING WAS WRITTEN. {len(stale) + len(absent)} entr(ies) do not '
                  'describe this database,')
            print('and this runs whole or not at all: applying the rest would leave')
            print(f'the Bible in a state nobody reviewed. The {len(to_write)} entr(ies)')
            print('that still fit are listed above and are untouched.')
            print('Re-run classify_markup_damage.py and review the new list.')
            return 1

        if not to_write:
            print('\nNothing to write.')
            return 0

        if '--apply' not in argv:
            print(f'\n{len(to_write)} verse(s) would be repaired. '
                  'Nothing was written; re-run with --apply.')
            return 0

        # The expected text goes into the WHERE clause, so a row that changed
        # between the check above and this write matches nothing and says so.
        # One transaction: any surprise rolls back every repair in the run.
        try:
            for where, r in to_write:
                result = db.execute(sql(
                    'update bible_verses set text = :new where book_slug = :s '
                    'and chapter_num = :c and verse_num = :v and text = :old'),
                    {'new': r['replacement'], 'old': r['expected_current'],
                     's': r['book'], 'c': r['chapter'], 'v': r['verse']})
                if result.rowcount != 1:
                    raise RuntimeError(
                        f'{where}: the update matched {result.rowcount} row(s), '
                        'not 1. Our text changed under this run, so every repair '
                        'in it has been rolled back.')
            db.commit()
        except Exception as e:
            db.rollback()
            print(f'\nNOTHING WAS WRITTEN: {e}')
            return 1

        print(f'\n{len(to_write)} verse(s) repaired.')
        print('Re-run rebuild_scripture_text.py afterwards: the Seek rows that '
              'were waiting on these will now simply match.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
