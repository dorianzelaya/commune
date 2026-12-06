"""Compare our stored text against the upstream, and sort the differences.

Read-only. There is no --apply and no way to make this write to the Bible:
an earlier version offered one, and over Isaiah and the Psalter alone it
would have rewritten 778 verses, 436 of which differ only in capitalisation,
punctuation, spacing, ampersands and ligatures. It would also have inserted
"missing" verses that are not missing at all, only divided differently --
Psalm 5:14 is inside our 5:13 -- and that would have broken the numbering
the resolver, the saved verses and reading navigation all rest on.

So this sorts differences into kinds and produces a short list worth acting
on, which a person then acts on:

  normalisation only      the same words, spelled or punctuated differently.
                          Our transcription is its own edition of the
                          1582/1610 and this is what that looks like. Ignored.
  text we are missing     our verse is the upstream's with one run of words
                          taken out of the middle or the end. This is the
                          markup casualty: Isaiah 9:6 lost the scripture
                          inside an <sc> tag. Worth repairing.
  one word differs        ashes against isles, Memphis against Nemphis,
                          render against tender. One of the two
                          transcriptions is wrong and this cannot say which.
                          Needs the printed edition.
  verse division          the upstream numbers a verse we fold into its
                          neighbour, or the reverse. Never a repair: our
                          numbering is what everything else is built on.
  unclassified            anything else.

    python3 migrations/audit_upstream_text.py --books isaie,psalms
    python3 migrations/audit_upstream_text.py                 # whole Bible
    python3 migrations/audit_upstream_text.py --cache-only    # no network

Responses are cached under backend/.upstream-cache/, so a second run costs
nothing and the classification can be changed without fetching again.
"""
import collections
import difflib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx                                              # noqa: E402
from sqlalchemy import text as sql                        # noqa: E402
from database import SessionLocal                         # noqa: E402
from reference_parser import strip_markup                 # noqa: E402

API = 'https://thedouayrheims.com/api/chapter'
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     '.upstream-cache')
TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)>')

# The tags whose treatment has been established by reading the upstream.
# Anything else is unknown markup, and unknown markup blocks the repair list
# rather than being guessed at.
KNOWN_TAGS = {'sc', 'na', 'cr', 'i', 'alt'}

LIGATURES = (('æ', 'ae'), ('œ', 'oe'), ('Æ', 'Ae'), ('Œ', 'Oe'))


def loose(s):
    """Down to the words alone: no case, no punctuation, & is and."""
    s = (s or '').lower()
    for a, b in LIGATURES:
        s = s.replace(a.lower(), b)
    s = s.replace('&', ' and ')
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    return ' '.join(s.split())


def one_span_missing(ours, theirs):
    """The run of words the upstream has and we do not, if there is just one."""
    o, t = loose(ours).split(), loose(theirs).split()
    if len(t) <= len(o):
        return None
    p = 0
    while p < len(o) and o[p] == t[p]:
        p += 1
    q = 0
    while q < len(o) - p and o[len(o) - 1 - q] == t[len(t) - 1 - q]:
        q += 1
    if p + q == len(o):
        return ' '.join(t[p:len(t) - q])
    return None


def single_word(ours, theirs):
    """(ours, theirs) when exactly one word differs, else None."""
    o, t = loose(ours).split(), loose(theirs).split()
    if len(o) != len(t):
        return None
    diff = [(a, b) for a, b in zip(o, t) if a != b]
    return diff[0] if len(diff) == 1 else None


def fetch(slug, chapter, cache_only=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f'{slug}-{chapter}.json')
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    if cache_only:
        raise RuntimeError('not cached and --cache-only was given')
    r = httpx.get(f'{API}/{slug}/{chapter}', timeout=30, follow_redirects=True)
    r.raise_for_status()
    verses = {str(v['verse']): v['text'] for v in r.json().get('verses', [])}
    with open(path, 'w') as fh:
        json.dump(verses, fh)
    return verses


def main(argv):
    only = None
    if '--books' in argv:
        only = {b.strip() for b in argv[argv.index('--books') + 1].split(',')}
    cache_only = '--cache-only' in argv
    if '--apply' in argv:
        print('There is no --apply. This script does not write to the Bible:')
        print('most differences are spelling, and the rest need a person.')
        return 2

    db = SessionLocal()
    try:
        rows = db.execute(sql(
            'select book_slug, chapter_num, verse_num, text from bible_verses '
            'where verse_num > 0 order by book_slug, chapter_num, verse_num'
        )).mappings().all()
        stored = collections.defaultdict(dict)
        for r in rows:
            stored[(r['book_slug'], r['chapter_num'])][r['verse_num']] = r['text'] or ''
        chapters = sorted(stored)
        if only:
            chapters = [c for c in chapters if c[0] in only]

        print(f'Comparing {len(chapters)} chapter(s).')
        kinds = collections.Counter()
        missing_text, word_diffs, division, unclassified = [], [], [], []
        tags = collections.Counter()
        tag_example = {}
        failures = []

        for i, (slug, chapter) in enumerate(chapters, 1):
            if i % 100 == 0 or i == len(chapters):
                print(f'  {i}/{len(chapters)}', flush=True)
            try:
                raw = fetch(slug, chapter, cache_only)
            except Exception as e:
                failures.append((slug, chapter, str(e).strip().splitlines()[0]))
                continue
            if not os.path.exists(os.path.join(CACHE, f'{slug}-{chapter}.json')):
                time.sleep(0.05)
            ours = stored[(slug, chapter)]
            for verse_s, body in raw.items():
                verse = int(verse_s)
                for _, name in TAG.findall(body or ''):
                    tags[name] += 1
                    tag_example.setdefault(name, (slug, chapter, verse, body))
                theirs = strip_markup(body)
                if verse not in ours:
                    division.append((slug, chapter, verse, theirs))
                    kinds['verse division'] += 1
                    continue
                mine = ours[verse]
                if loose(mine) == loose(theirs):
                    kinds['normalisation only'] += 1
                    continue
                span = one_span_missing(mine, theirs)
                if span:
                    missing_text.append((slug, chapter, verse, mine, theirs, span))
                    kinds['text we are missing'] += 1
                    continue
                pair = single_word(mine, theirs)
                if pair:
                    word_diffs.append((slug, chapter, verse, pair[0], pair[1], mine))
                    kinds['one word differs'] += 1
                    continue
                unclassified.append((slug, chapter, verse, mine, theirs))
                kinds['unclassified'] += 1
            for verse in ours:
                if str(verse) not in raw:
                    division.append((slug, chapter, verse, None))
                    kinds['verse division'] += 1

        print()
        print('DIFFERENCES BY KIND')
        print('=' * 66)
        for k in ('normalisation only', 'text we are missing', 'one word differs',
                  'verse division', 'unclassified'):
            print(f'  {kinds.get(k, 0):6d}  {k}')

        print()
        print('TAGS THE UPSTREAM USES')
        print('=' * 66)
        unknown = []
        for name, n in tags.most_common():
            slug, chapter, verse, body = tag_example[name]
            mark = '' if name in KNOWN_TAGS else '   <-- UNKNOWN'
            if name not in KNOWN_TAGS:
                unknown.append(name)
            print(f'  <{name}>  {n} times, e.g. {slug} {chapter}:{verse}{mark}')
            if name not in KNOWN_TAGS:
                print(f'      {body[:150]}')

        print()
        print('WORTH REPAIRING: TEXT WE ARE MISSING')
        print('=' * 66)
        if not missing_text:
            print('  none')
        for slug, chapter, verse, mine, theirs, span in missing_text:
            print(f'\n  {slug} {chapter}:{verse}   missing: {span!r}')
            print(f'      we store : {mine}')
            print(f'      upstream : {theirs}')

        print()
        print('NEEDS THE PRINTED EDITION: ONE WORD DIFFERS')
        print('=' * 66)
        print('  Neither transcription is authoritative over the other here.')
        for slug, chapter, verse, a, b, mine in word_diffs:
            print(f'  {slug} {chapter}:{verse}   ours {a!r} / theirs {b!r}')

        print()
        print('VERSE DIVISION: NOT REPAIRS')
        print('=' * 66)
        print(f'  {len(division)} place(s) where the two editions divide verses')
        print('  differently. Our numbering stands: the resolver, saved verses')
        print('  and reading navigation are all built on it.')
        for slug, chapter, verse, theirs in division[:20]:
            where = 'upstream only' if theirs is not None else 'ours only'
            print(f'  {slug} {chapter}:{verse}  ({where})')
        if len(division) > 20:
            print(f'  ... and {len(division) - 20} more')

        if unclassified:
            print()
            print('UNCLASSIFIED')
            print('=' * 66)
            for slug, chapter, verse, mine, theirs in unclassified[:20]:
                print(f'\n  {slug} {chapter}:{verse}')
                for line in difflib.unified_diff(
                        [mine], [theirs], 'ours', 'upstream', lineterm='', n=0):
                    print(f'      {line[:160]}')
            if len(unclassified) > 20:
                print(f'\n  ... and {len(unclassified) - 20} more')

        print()
        print('=' * 66)
        if failures:
            print(f'{len(failures)} chapter(s) could not be read:')
            for slug, chapter, why in failures:
                print(f'  {slug} {chapter}: {why}')
            print('Coverage is incomplete, so the repair list above is not the')
            print('whole list. Settle these before acting on it.')
        if unknown:
            print(f'Unknown markup: {", ".join(sorted(set(unknown)))}. Until it is')
            print('established what those hold, any verse carrying one may be')
            print('misread by the comparison above.')
        if failures or unknown:
            return 1
        print('Coverage complete and all markup known.')
        print(f'{len(missing_text)} verse(s) are missing a run of words. Which of')
        print('those lost it to markup is not visible from the shape of the gap,')
        print('so it is settled from the raw responses this run cached:')
        print('  python3 migrations/classify_markup_damage.py   # settle each one')
        print('  python3 migrations/repair_markup_damage.py     # apply the list')
        return 0
    finally:
        db.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
