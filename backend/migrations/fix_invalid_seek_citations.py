"""Correct eleven curated Seek citations that name a verse no edition has.

Each of these asks for one verse past the end of its psalm. They were written
from a Douay-numbered source, where the psalm carries an extra verse because
the superscription is counted, but stored as ordinary modern references. The
passage text was always right; the citation under it was not, and the last
verse of each simply resolved to nothing.

Seven of them name a verse that exists in no numbering at all: Psalm 90 ends
at 17 and Psalm 111 at 10 in the King James and in NABRE alike, because
neither counts those psalms' titles as a verse.

Two need more care. Psalm 4 and Psalm 42 do have a numbered superscription
in NABRE, so "Psalm 4:8-9" and "Psalm 42:11-12" are real ranges there, and
shortening them would be wrong if that is how they were written. They were
not. The Seek citations are in ordinary King James numbering throughout --
"Isaiah 9:6" is the child who is born, which NABRE numbers 9:5 -- and read
as NABRE these two would pull in a verse that has nothing to do with the
category they sit under: corn and wine for Peace, enemies taunting for
Sadness.

In any case nothing moves. Under King James numbering the trailing verse
simply does not resolve, so "Psalm 4:8-9" already serves our 4:9-10 and
"Psalm 42:11-12" already serves our 41:12. All nine corrections were
checked this way and every one serves the identical verses before and
after. What changes is that the citation stops naming a verse that is not
there, which is what let it be flagged unverified.

    python3 migrations/fix_invalid_seek_citations.py          # report only
    python3 migrations/fix_invalid_seek_citations.py --apply
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                      # noqa: E402
from database import SessionLocal                       # noqa: E402

# old reference -> (new reference, verse_start, verse_end). The stored
# verse_end carries the same nonexistent verse, so it moves with the string.
CORRECTIONS = {
    # Each names a verse our edition does not have. Recomputed after the
    # Seek citations were found to carry our own verse numbering rather than
    # a modern edition's: three that used to be out of range no longer are,
    # because our psalms do have those verses.
    'Psalm 111:10-11': ('Psalm 111:10', 10, 10),
    'Psalm 29:11-12': ('Psalm 29:11', 11, 11),
    'Psalm 33:20-23': ('Psalm 33:20-22', 20, 22),
    'Psalm 43:5-6': ('Psalm 43:5', 5, 5),
    'Psalm 27:13-15': ('Psalm 27:13-14', 13, 14),
    'Psalm 27:14-15': ('Psalm 27:14', 14, 14),
    'Psalm 73:28-29': ('Psalm 73:28', 28, 28),
    'Psalm 90:17-18': ('Psalm 90:17', 17, 17),
    'Isaiah 40:31-32': ('Isaiah 40:31', 31, 31),
}

TABLE = 'scripture_passages'


def main(apply_changes):
    db = SessionLocal()
    total = 0
    try:
        for old, (new, start, end) in CORRECTIONS.items():
            rows = db.execute(
                sql(f'SELECT id, category, verse_start, verse_end FROM {TABLE} '
                    'WHERE reference = :old'),
                {'old': old},
            ).mappings().all()
            for r in rows:
                print(f'  #{r["id"]:<5} {r["category"]:<26} {old}  ->  {new}'
                      f'   (verses {r["verse_start"]}-{r["verse_end"]} '
                      f'-> {start}-{end})')
                total += 1
            if rows and apply_changes:
                db.execute(
                    sql(f'UPDATE {TABLE} SET reference = :new, '
                        'verse_start = :start, verse_end = :end '
                        'WHERE reference = :old'),
                    {'old': old, 'new': new, 'start': start, 'end': end},
                )
        if apply_changes:
            db.commit()
            print(f'\n{total} citations corrected.')
        else:
            print(f'\n{total} citations would be corrected. '
                  'Re-run with --apply to write them.')
    finally:
        db.close()


if __name__ == '__main__':
    main('--apply' in sys.argv)
