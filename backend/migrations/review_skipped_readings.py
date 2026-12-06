"""What evidence would settle each lectionary citation we cannot map.

Eleven dates are skipped, and ten of them for the same reason: the book's
chapter has a different number of verses in the two editions, our verse map
for it came from the King James, and nothing has confirmed that the
lectionary's numbering follows it there. The eleventh, Job 42, is a chapter
whose verse division was never established.

The temptation is to map them anyway, because the citation looks ordinary
and a reading is missing. That is exactly what must not happen: a forced
mapping serves the wrong verses at Mass and nothing downstream can tell.

There is better evidence to hand. Each of these dates already has cached
text, fetched from the lectionary source when the reading was first stored.
If that text can be located in our Bible, the verses it sits at are what the
citation means in our numbering, measured rather than assumed. One witness
per date is not proof on its own, but a witness that agrees with the
King-James-derived mapping confirms that chapter for this convention, and
one that disagrees says plainly which verses the mapping has wrong.

So this reads each skipped date, locates its cached text, and prints what
the witness says. It decides nothing and changes nothing:

    python3 migrations/review_skipped_readings.py

Read-only. No mapping is added by running it. Any chapter it confirms has to
be read and then named in mapping.py by hand, which is where
NABRE_FOLLOWS_KJV came from in the first place.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from scripture.citation import parse                      # noqa: E402
from scripture.locate import locate                       # noqa: E402
from scripture.resolver import resolve                    # noqa: E402
from migrations.rebuild_scripture_text import READING_SLOTS, slot_name  # noqa: E402


def main(argv):
    db = SessionLocal()
    try:
        cols = ', '.join(c for slot in READING_SLOTS for c in slot)
        rows = db.execute(sql(
            f'select id, date, {cols} from daily_content order by date')
        ).mappings().all()

        found = []
        for r in rows:
            for ref_col, en_col in READING_SLOTS:
                ref, cached = r[ref_col], (r[en_col] or '').strip()
                if not ref:
                    continue
                try:
                    res = resolve(ref, 'daily_readings')
                except Exception as e:
                    found.append((r['date'], slot_name(en_col), ref, cached,
                                  None, f'unreadable citation: {e}'))
                    continue
                if res.verified:
                    continue
                found.append((r['date'], slot_name(en_col), ref, cached, res,
                              '; '.join(res.notes[:1]) or 'no detail'))

        print('LECTIONARY CITATIONS WE DO NOT MAP, AND WHAT THE CACHE SAYS')
        print('=' * 72)
        print(f'{len(found)} reading(s) across {len({f[0] for f in found})} date(s)')
        print()
        print('The lectionary numbering is the source convention here. Where a')
        print('witness agrees with the unconfirmed mapping, that chapter can be')
        print('named in NABRE_FOLLOWS_KJV after you have read it. Where it')
        print('disagrees, the mapping is wrong for that chapter and must not be')
        print('used. Where there is no witness, there is nothing to go on and')
        print('the reading stays unmapped.')

        agree, disagree, silent = [], [], []
        for date, slot, ref, cached, res, why in found:
            print()
            print('-' * 72)
            print(f'{date}  {slot}  {ref}')
            print(f'  why it is skipped: {why}')
            if res is None:
                silent.append((date, ref, 'the citation cannot be read at all'))
                continue
            print(f'  unconfirmed mapping would read: {res.slug} ' +
                  ', '.join(f'{c}:{vs[0]}-{vs[-1]}' if len(vs) > 1
                            else f'{c}:{vs[0]}' for c, vs in res.segments))
            if not cached:
                print('  nothing is cached for this slot, so there is no witness')
                silent.append((date, ref, 'no cached text'))
                continue
            print(f'  cached text begins: {cached[:110]}')
            hit = locate(db, res.slug, cached)
            if not hit:
                print('  the cached text is not in our Bible as a run of verses,')
                print('  so it cannot say where the citation points')
                silent.append((date, ref, 'cached text does not locate'))
                continue
            chapter, verses = hit
            print(f'  the cached words ARE {res.slug} {chapter}:'
                  f'{verses[0]}-{verses[-1]}')
            would = {(c, v) for c, vs in res.segments for v in vs}
            actually = {(chapter, v) for v in verses}
            if would == actually:
                print('  the witness agrees with the unconfirmed mapping')
                agree.append((date, ref, f'{res.slug} {chapter}'))
            else:
                extra = sorted(actually - would)[:4]
                lost = sorted(would - actually)[:4]
                print('  the witness DISAGREES with the unconfirmed mapping')
                if lost:
                    print(f'      the mapping would serve, wrongly: {lost}')
                if extra:
                    print(f'      the cached text actually sits at: {extra}')
                disagree.append((date, ref, f'{res.slug} {chapter}'))

        print()
        print('=' * 72)
        print('SUMMARY')
        print('=' * 72)
        print(f'  {len(agree):3d}  witness agrees: the chapter can be confirmed '
              'by hand after review')
        for d, ref, where in agree:
            print(f'        {d}  {ref}   ({where})')
        print(f'  {len(disagree):3d}  witness disagrees: the mapping is wrong there, '
              'do not use it')
        for d, ref, where in disagree:
            print(f'        {d}  {ref}   ({where})')
        print(f'  {len(silent):3d}  no witness: nothing to go on')
        for d, ref, why in silent:
            print(f'        {d}  {ref}   ({why})')
        print()
        print('Nothing was changed. No mapping was added.')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
