"""Find where our Bible lost the space between two words, and confirm it.

"And Isay to you, it shall be more tolerable for Tyre" -- Luke 10:12. That
is "I say", with the space gone. It is not historical spelling: the 1582/1610
prints "I say", and the cached Mass readings, fetched from elsewhere, have
the space. Eight verses read "Isay", twelve read "Isaw", four "Ispake".

They were almost certainly made by the same import that dropped the tagged
spans: a tag boundary between two words, unwrapped without putting the space
back. So they are confirmed the same way, from the cached raw responses,
and they produce entries in the same reviewed-list format that
repair_markup_damage.py already reads. Nothing here writes.

The hard part is not finding candidates, it is not touching proper names.
"Herod", "Ithamar", "Obed", "Osee", "Aram", "Theman", "Aran" all look like a
pronoun fused to a word and none of them is. So a candidate has to clear
two hurdles: the fused form is not itself a word our Bible uses, and the
upstream, read from the cache, has the space where we do not. Only the
second is proof, and no entry is written without it. "Herod" and "Ithamar"
are rejected by the first; "Aran" and "Oboth" survive it and are then
rejected by the upstream, which prints them exactly as we do.

    python3 migrations/classify_fused_words.py

Writes .upstream-cache/fused-word-repairs.json, in the format
repair_markup_damage.py takes, and fused-word-candidates.txt with everything
it rejected and why. Read-only with respect to the database.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from reference_parser import strip_markup                 # noqa: E402
from migrations.classify_markup_damage import (           # noqa: E402
    CACHE, cached_chapter, chapter_verses, loose)

# The heads worth looking at: a pronoun, article or conjunction that stands
# as its own word and could be run into the next one.
HEADS = ('I', 'O', 'A', 'He', 'She', 'We', 'They', 'Thou', 'Ye', 'And', 'But',
         'For', 'That', 'Not', 'The')
FUSE = re.compile(r'\b(' + '|'.join(HEADS) + r')([a-z]{2,})\b')

# Above this the fused form is simply a word our Bible uses: "Therefore",
# "Notwithstanding". It is the only pre-filter, and it is there to keep the
# candidate list readable, not to make the result safe. What makes it safe
# is the upstream: a candidate becomes a repair only where the cached raw
# response has the space and we do not. An earlier version also required the
# tail to be a common word, which rejected nothing the upstream would have
# confirmed and did reject real candidates in small samples, so it is gone.
WHOLE_MAX = 40


def main(argv):
    if not os.path.isdir(CACHE):
        print(f'No cache at {CACHE}. Run audit_upstream_text.py first.')
        return 1

    db = SessionLocal()
    try:
        rows = db.execute(sql(
            'select book_slug, chapter_num, verse_num, text from bible_verses '
            'where verse_num > 0')).mappings().all()
        rows = [(r['book_slug'], r['chapter_num'], r['verse_num'], r['text'] or '')
                for r in rows]
    finally:
        db.close()

    # A vocabulary from our own Bible, so a candidate is judged against the
    # words this text actually uses and not against a modern dictionary.
    vocab = collections.Counter()
    for _b, _c, _v, t in rows:
        for w in re.findall(r"[A-Za-z][a-z']+", t):
            vocab[w.lower()] += 1

    candidates, rejected = {}, []
    for b, c, v, t in rows:
        for m in FUSE.finditer(t):
            whole = m.group(0)
            if vocab[whole.lower()] > WHOLE_MAX:
                rejected.append((b, c, v, whole, f'our Bible uses {whole!r} '
                                 f'{vocab[whole.lower()]} times, so it is a word'))
                continue
            candidates.setdefault((b, c, v), []).append(whole)

    # Now the only thing that settles it: does the upstream have the space?
    confirmed, unconfirmed = [], []
    raws = {}
    for fn in sorted(os.listdir(CACHE)):
        where = cached_chapter(fn)
        if where is None:
            continue
        try:
            with open(os.path.join(CACHE, fn)) as fh:
                payload = json.load(fh)
        except (OSError, ValueError):
            continue
        verses = chapter_verses(payload)
        if verses is None:
            continue
        for verse, raw in verses.items():
            raws[(where[0], where[1], verse)] = raw

    stored = {(b, c, v): t for b, c, v, t in rows}
    for key, fused in sorted(candidates.items()):
        mine = stored[key]
        raw = raws.get(key)
        if raw is None:
            unconfirmed.append((key, fused, 'this chapter is not in the cache'))
            continue
        theirs = strip_markup(raw)
        want = mine
        ok = []
        for whole in fused:
            head = next(h for h in HEADS if whole.startswith(h))
            split = f'{head} {whole[len(head):]}'
            if re.search(r'\b' + re.escape(split) + r'\b', theirs):
                want = re.sub(r'\b' + re.escape(whole) + r'\b', split, want)
                ok.append(whole)
        if not ok:
            unconfirmed.append((key, fused, 'the upstream has no space here '
                                'either, so this may be how it is printed'))
            continue
        if loose(want) == loose(mine):
            unconfirmed.append((key, fused, 'the replacement came out the same'))
            continue
        b, c, v = key
        confirmed.append(dict(
            book=b, chapter=c, verse=v,
            missing=' '.join(ok),
            expected_current=mine,
            replacement=want,
            evidence=raw,
        ))

    print('FUSED WORDS IN OUR BIBLE')
    print('=' * 70)
    print(f'  {len(candidates):4d}  verse(s) carry a candidate')
    print(f'  {len(confirmed):4d}  confirmed against the upstream: the space is there')
    print(f'  {len(unconfirmed):4d}  not confirmed, left alone')
    print(f'  {len(rejected):4d}  rejected before the upstream was consulted')

    print()
    print('CONFIRMED: THE REPAIR LIST')
    print('=' * 70)
    for r in confirmed:
        print(f"\n  {r['book']} {r['chapter']}:{r['verse']}   {r['missing']}")
        print(f"      now  : {r['expected_current']}")
        print(f"      to be: {r['replacement']}")

    print()
    print('NOT CONFIRMED')
    print('=' * 70)
    for (b, c, v), fused, why in unconfirmed:
        print(f'  {b} {c}:{v}  {",".join(fused)}  -- {why}')

    complete = all('not in the cache' not in why for _k, _f, why in unconfirmed)
    out = os.path.join(CACHE, 'fused-word-repairs.json')
    with open(out, 'w') as fh:
        json.dump({'coverage': 'complete' if complete else 'incomplete',
                   'chapters_missing': [f'{b} {c}' for (b, c, _v), _f, why
                                        in unconfirmed
                                        if 'not in the cache' in why],
                   'repairs': confirmed}, fh, indent=1)
    print(f'\nWrote {out}')
    print('  Review it, then apply with:')
    print(f'    python3 migrations/repair_markup_damage.py --list {out} --apply')

    path = os.path.join(CACHE, 'fused-word-candidates.txt')
    with open(path, 'w') as fh:
        fh.write('EVERY CANDIDATE AND WHAT BECAME OF IT\n')
        fh.write('=' * 70 + '\n\n')
        fh.write(f'-- {len(confirmed)} confirmed --\n')
        for r in confirmed:
            fh.write(f"\n{r['book']} {r['chapter']}:{r['verse']}  {r['missing']}\n")
            fh.write(f"  ours     : {r['expected_current']}\n")
            fh.write(f"  upstream : {r['replacement']}\n")
        fh.write(f'\n\n-- {len(unconfirmed)} not confirmed --\n')
        for (b, c, v), fused, why in unconfirmed:
            fh.write(f'{b} {c}:{v}  {",".join(fused)}: {why}\n')
        fh.write(f'\n\n-- {len(rejected)} rejected, with the reason --\n')
        by_word = collections.Counter(
            (whole, why) for _b, _c, _v, whole, why in rejected)
        for (whole, why), n in by_word.most_common():
            fh.write(f'{whole:16} x{n:<4} {why}\n')
    print(f'Wrote {path}')
    return 0 if complete else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
