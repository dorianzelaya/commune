"""Superseded. Use the audit, then the classifier, then the repair.

This fetched two known-damaged verses and offered to rewrite them. That was
fine while the damaged list was two verses long and both had been read by
eye. The full audit then found 111 candidates, and settling which of those
actually lost words to markup needs the raw responses for all of them, not
a hand-kept list of the ones already noticed.

So the work split in three, and each part now does one thing:

    python3 migrations/audit_upstream_text.py       # read and cache, compare
    python3 migrations/classify_markup_damage.py    # settle each candidate
    python3 migrations/repair_markup_damage.py      # apply a reviewed list

The classifier reads the cached raw text and decides, for every candidate,
whether the missing words sat inside a tag that carries scripture, inside an
annotation marker, in a neighbouring verse, or in no tag at all. It writes a
reviewed list. The repair script does what that list says and works out
nothing for itself.
"""
import sys

SUPERSEDED = (
    'audit_upstream_text.py',
    'classify_markup_damage.py',
    'repair_markup_damage.py',
)

# Kept so anything importing this still finds them. The real list is no
# longer a constant in a file: it is whatever the classifier establishes
# from the cache, reviewed before use.
KNOWN = [
    ('isaie', 9, 6),            # lost "A little Child is Born" from <sc>
    ('1-machabees', 8, 23),     # lost "Well to The Romans" from <sc>
]


def main(argv):
    print(__doc__.strip())
    print()
    print('Nothing was done. Run these instead, in order:')
    for name in SUPERSEDED:
        print(f'  python3 migrations/{name}')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
