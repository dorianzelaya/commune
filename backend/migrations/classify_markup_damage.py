"""Decide, from the cached raw upstream, which verses lost text to markup.

The full audit found 111 verses whose text is ours with one run of words
taken out. Most are not markup casualties at all: 'the', 'had', 'king',
'our', 'not' are two transcriptions of the same page disagreeing, and seven
are stray annotation letters, 'b' and 'c'. Repairing all 111 would import
2,450 single-word transcription differences by the back door.

The question each one turns on is whether the missing words sat inside a tag
in the raw response, and the cache holds the raw. So this reads it and
answers definitively instead of guessing from the shape of the span:

  markup loss        the span is wholly inside <sc> or <i>: a tag that
                     carries scripture. Isaiah 9:6 lost the words inside
                     <sc>. These are the repairs.
  annotation marker  the span is inside <na> or <cr>, or is a lone letter.
                     Not scripture; our text is right to lack it.
  verse division     the span is the text of a neighbouring verse, so
                     nothing is missing: the two editions divide the verse
                     differently and our numbering stands.
  alternate reading  the verse carries <alt> anywhere in it. Excluded whole,
                     not just where the span falls, because the replacement
                     is built by strip_markup and strip_markup unwraps
                     <alt>: repairing such a verse would fold an editorial
                     variant into scripture. Until those semantics are
                     settled, no verse containing one is repaired.
  transcription      the span is in no tag. Two transcriptions disagree and
                     neither this script nor the upstream can settle it.
                     Deferred to the printed edition.

Coverage matters as much as classification. A repair list drawn from part of
the Bible is not the list, so the chapters in the cache are checked against
the chapters in our text, and a gap marks the list incomplete. The marking
travels inside the file, where the repair migration refuses it, rather than
living in an exit code somebody has to notice.

It writes three files beside the cache:

  reviewed-repairs.json     the markup losses, each with the verse, the text
                            we hold now, the replacement, and the raw line
                            it came from, under a coverage flag. This is the
                            file the repair migration reads. Review it
                            before using it.
  unresolved-differences.txt every difference it did not resolve, in full
                            and untruncated, for the printed-edition task.
  match-report.txt           which verses match exactly and which only after
                            normalising.

    python3 migrations/classify_markup_damage.py

Read-only with respect to the database. It only reads the cache, so run
audit_upstream_text.py first to fill it. Running it twice is the same as
running it once: the files it writes are not chapter files and are never
read back as though they were.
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

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(HERE, '.upstream-cache')

# Tags that carry scripture, and tags that carry apparatus. Established by
# reading the upstream: <sc> holds words set in small capitals, <na> an
# annotation marker such as "(c)", <cr> a cross-reference such as "[1]".
SCRIPTURE_TAGS = ('sc', 'i')
APPARATUS_TAGS = ('na', 'cr')
# <alt> is neither until its semantics are settled. strip_markup unwraps it,
# so its contents end up inside any replacement built from that verse,
# wherever in the verse they sit. So the exclusion is of the whole verse.
UNSETTLED_TAGS = ('alt',)

# How many words a span must carry before its appearance in a neighbouring
# verse counts as evidence of a different verse division. Below this the
# agreement is common wording, not structure.
MIN_DIVISION_RUN = 4

# What this script writes into the cache directory. Named so that a chapter
# file can never be confused with one of them, and skipped by name as well.
OUTPUTS = ('reviewed-repairs.json', 'unresolved-differences.txt',
           'match-report.txt')

# A cached chapter is <slug>-<number>.json and nothing else.
CHAPTER_FILE = re.compile(r'^(?P<slug>[a-z0-9][a-z0-9-]*)-(?P<chapter>\d+)\.json$')


def cached_chapter(name):
    """(slug, chapter) if this filename is a cached chapter, else None."""
    if name in OUTPUTS:
        return None
    m = CHAPTER_FILE.match(name)
    if not m:
        return None
    return m.group('slug'), int(m.group('chapter'))


def chapter_verses(payload):
    """The verses in a cached chapter, or None if this is not one.

    A chapter file is an object whose keys are verse numbers. Anything else
    is some other file that happens to end in .json, and reading it as
    scripture is how a generated report turns into a repair list.
    """
    if not isinstance(payload, dict) or not payload:
        return None
    out = {}
    for k, v in payload.items():
        if not isinstance(k, str) or not k.isdigit() or not isinstance(v, str):
            return None
        out[int(k)] = v
    return out


def tag_spans(raw, names):
    """The normalised contents of every span of these tags in the raw text."""
    out = []
    for name in names:
        for m in re.finditer(rf'<{name}>(.*?)</{name}>', raw or '', re.S):
            out.append(loose(m.group(1)))
    return [s for s in out if s]


def has_tag(raw, names):
    return any(re.search(rf'<{name}\b', raw or '') for name in names)


def loose(s):
    s = (s or '').lower()
    for a, b in (('æ', 'ae'), ('œ', 'oe')):
        s = s.replace(a, b)
    s = s.replace('&', ' and ')
    s = re.sub(r'<[^>]*>', ' ', s)
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    return ' '.join(s.split())


def one_span_missing(ours, theirs):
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


def main(argv):
    if not os.path.isdir(CACHE):
        print(f'No cache at {CACHE}. Run audit_upstream_text.py first.')
        return 1

    db = SessionLocal()
    try:
        stored = collections.defaultdict(dict)
        for r in db.execute(sql(
                'select book_slug, chapter_num, verse_num, text from bible_verses '
                'where verse_num > 0')).mappings():
            stored[(r['book_slug'], r['chapter_num'])][r['verse_num']] = r['text'] or ''
    finally:
        db.close()

    repairs, apparatus, division, transcription = [], [], [], []
    word_letters = []
    unresolved, exact, normalised = [], 0, 0
    alt_excluded, alt_uses = [], []
    ignored, unreadable = [], []
    seen = set()

    for fn in sorted(os.listdir(CACHE)):
        where = cached_chapter(fn)
        if where is None:
            ignored.append(fn)
            continue
        slug, chapter = where
        try:
            with open(os.path.join(CACHE, fn)) as fh:
                payload = json.load(fh)
        except (OSError, ValueError) as e:
            unreadable.append((fn, str(e)))
            continue
        raw_chapter = chapter_verses(payload)
        if raw_chapter is None:
            ignored.append(fn)
            continue
        seen.add((slug, chapter))
        ours = stored.get((slug, chapter), {})
        for verse, raw in sorted(raw_chapter.items()):
            if has_tag(raw, UNSETTLED_TAGS):
                alt_uses.append((slug, chapter, verse, raw))
            theirs = strip_markup(raw)
            if verse not in ours:
                division.append((slug, chapter, verse, 'the upstream numbers a '
                                 'verse we fold into its neighbour', theirs))
                continue
            mine = ours[verse]
            if mine.strip() == theirs.strip():
                exact += 1
                continue
            if loose(mine) == loose(theirs):
                normalised += 1
                continue
            span = one_span_missing(mine, theirs)
            if not span:
                unresolved.append((slug, chapter, verse, mine, theirs, raw))
                continue

            # A lone letter is an annotation marker -- except that "I" and
            # "O" are words. "I say to you", "O Lord": a verse that lost one
            # of those lost scripture, and calling it an annotation marker
            # would discard a real repair without anybody seeing it. Those
            # two go to the deferred list instead, where a person reads them.
            if re.fullmatch(r'[a-z]', span):
                if span in ('i', 'o'):
                    word_letters.append((slug, chapter, verse, span, mine, theirs))
                else:
                    apparatus.append((slug, chapter, verse, span,
                                      'a lone annotation letter'))
                continue
            # A guard, not a live path: strip_markup drops <na> and <cr> with
            # their contents, so an annotation marker never reaches `theirs`
            # and so can never be the missing span. It is here so that a
            # change to how those tags are treated cannot quietly turn an
            # apparatus marker into a scripture repair.
            if span in tag_spans(raw, APPARATUS_TAGS):
                apparatus.append((slug, chapter, verse, span,
                                  'inside an annotation or cross-reference tag'))
                continue

            # The whole verse, not just the span. strip_markup unwraps <alt>,
            # so a replacement built from this verse would carry the
            # alternate reading as though it were scripture no matter where
            # in the verse the missing words fall.
            if has_tag(raw, UNSETTLED_TAGS):
                alt_excluded.append((slug, chapter, verse, span, mine, theirs))
                continue

            # Is it simply a neighbouring verse? Then nothing is missing and
            # our numbering is the thing to leave alone.
            #
            # The span has to be a substantial run for this to mean anything.
            # A one or two word span appears in a neighbouring verse all the
            # time -- "and", "our Lord", "of Israel" -- and that is a
            # coincidence of common wording, not evidence that the editions
            # divide the verse differently. Taking it as evidence quietly
            # buried short candidates under a confident-sounding verdict.
            neighbours = [loose(ours.get(verse - 1, '')), loose(ours.get(verse + 1, ''))]
            if len(span.split()) >= MIN_DIVISION_RUN and any(
                    n and (span in n or n in span) for n in neighbours):
                division.append((slug, chapter, verse, 'the span is the text of a '
                                 'neighbouring verse, so the editions divide this '
                                 'verse differently', theirs))
                continue

            if span in tag_spans(raw, SCRIPTURE_TAGS):
                repairs.append(dict(
                    book=slug, chapter=chapter, verse=verse,
                    missing=span,
                    expected_current=mine,
                    replacement=theirs,
                    evidence=raw,
                ))
            else:
                transcription.append((slug, chapter, verse, span, mine, theirs))

    absent = sorted(set(stored) - seen)
    complete = not absent and not unreadable

    print('THE MISSING-TEXT CANDIDATES, SETTLED FROM THE RAW RESPONSES')
    print('=' * 70)
    print(f'  {len(repairs):4d}  markup loss -- the words sat inside a scripture tag')
    print(f'  {len(apparatus):4d}  annotation marker -- our text is right to lack it')
    print(f'  {len(division):4d}  verse division -- nothing missing, numbering stands')
    print(f'  {len(alt_excluded):4d}  alternate reading -- verse carries <alt>, excluded whole')
    print(f'  {len(word_letters):4d}  a lone "I" or "O" -- a word, not a marker; deferred')
    print(f'  {len(transcription):4d}  transcription -- in no tag; for the printed edition')
    print()
    print(f'  {exact:6d}  verses match exactly')
    print(f'  {normalised:6d}  verses match only after normalising')
    print(f'  {len(unresolved):6d}  differences not of this shape at all')

    print()
    print('COVERAGE')
    print('=' * 70)
    print(f'  {len(seen)} chapter(s) read from the cache, '
          f'{len(stored)} chapter(s) in our text')
    if ignored:
        print(f'  {len(ignored)} file(s) in the cache are not cached chapters '
              'and were not read:')
        for fn in ignored:
            print(f'      {fn}')
    if unreadable:
        print(f'  {len(unreadable)} cached chapter(s) could not be read:')
        for fn, why in unreadable:
            print(f'      {fn}: {why}')
    if absent:
        print(f'  {len(absent)} chapter(s) of our text are not in the cache:')
        for slug, chapter in absent[:20]:
            print(f'      {slug} {chapter}')
        if len(absent) > 20:
            print(f'      ... and {len(absent) - 20} more')
    if complete:
        print('  Complete. The repair list below is the whole list.')
    else:
        print('  INCOMPLETE. A list drawn from part of the Bible is not the')
        print('  list, so it is written marked incomplete and the repair')
        print('  migration will refuse it. Fill the cache and run this again:')
        print('      python3 migrations/audit_upstream_text.py')

    print()
    print('MARKUP LOSS: THE REPAIR LIST')
    print('=' * 70)
    if not repairs:
        print('  none')
    for r in repairs:
        print(f"\n  {r['book']} {r['chapter']}:{r['verse']}   missing {r['missing']!r}")
        print(f"      now  : {r['expected_current']}")
        print(f"      to be: {r['replacement']}")
        print(f"      raw  : {r['evidence']}")

    print()
    print('EXCLUDED: ANNOTATION MARKERS')
    print('=' * 70)
    for slug, chapter, verse, span, why in apparatus:
        print(f'  {slug} {chapter}:{verse}  {span!r}  -- {why}')

    print()
    print('EXCLUDED: VERSE DIVISION')
    print('=' * 70)
    for slug, chapter, verse, why, _theirs in division:
        print(f'  {slug} {chapter}:{verse}  -- {why}')

    print()
    print('EXCLUDED: VERSES CARRYING AN ALTERNATE READING')
    print('=' * 70)
    print('  These are missing a run of words, and some of it may well be')
    print('  scripture, but the replacement would be built by strip_markup,')
    print('  which unwraps <alt>. Repairing them before those semantics are')
    print('  settled would read an editorial variant into the verse.')
    for slug, chapter, verse, span, mine, theirs in alt_excluded:
        print(f'\n  {slug} {chapter}:{verse}   missing {span!r}')
        print(f'      ours     : {mine}')
        print(f'      upstream : {theirs}')

    print()
    print('A LONE "I" OR "O": DEFERRED, NOT EXCLUDED')
    print('=' * 70)
    print('  A single letter is normally an annotation marker. These two are')
    print('  words, so a verse that lost one lost scripture. Not repaired')
    print('  automatically and not discarded either: read them.')
    for slug, chapter, verse, span, mine, theirs in word_letters:
        print(f'\n  {slug} {chapter}:{verse}   missing {span!r}')
        print(f'      ours     : {mine}')
        print(f'      upstream : {theirs}')

    print()
    print('DEFERRED TO THE PRINTED EDITION')
    print('=' * 70)
    print(f'  {len(transcription)} verse(s) whose missing words are in no tag.')
    for slug, chapter, verse, span, _m, _t in transcription:
        print(f'  {slug} {chapter}:{verse}  {span!r}')

    print()
    print('<alt> USAGE')
    print('=' * 70)
    print(f'  {len(alt_uses)} verse(s) use it. Until its meaning is settled no')
    print('  verse carrying one is repaired.')
    for slug, chapter, verse, raw in alt_uses[:10]:
        print(f'\n  {slug} {chapter}:{verse}')
        print(f'      {raw[:220]}')

    # ---- the three files -------------------------------------------------
    out = os.path.join(CACHE, 'reviewed-repairs.json')
    with open(out, 'w') as fh:
        json.dump({
            'coverage': 'complete' if complete else 'incomplete',
            'chapters_read': len(seen),
            'chapters_in_our_text': len(stored),
            'chapters_missing': [f'{s} {c}' for s, c in absent],
            'repairs': repairs,
        }, fh, indent=1)
    print(f'\nWrote {out}')
    if complete:
        print('  Review it, then apply with repair_markup_damage.py.')
    else:
        print('  Marked incomplete. repair_markup_damage.py will refuse it.')

    path = os.path.join(CACHE, 'unresolved-differences.txt')
    with open(path, 'w') as fh:
        fh.write('EVERY DIFFERENCE NOT RESOLVED, IN FULL\n')
        fh.write('=' * 70 + '\n')
        fh.write('For the separate printed-edition verification task. Nothing\n')
        fh.write('here has been acted on.\n\n')
        fh.write(f'-- {len(transcription)} missing words in no tag --\n')
        for slug, chapter, verse, span, mine, theirs in transcription:
            fh.write(f'\n{slug} {chapter}:{verse}   missing {span!r}\n')
            fh.write(f'  ours     : {mine}\n')
            fh.write(f'  upstream : {theirs}\n')
        fh.write(f'\n\n-- {len(alt_excluded)} missing words in a verse carrying '
                 '<alt> --\n')
        for slug, chapter, verse, span, mine, theirs in alt_excluded:
            fh.write(f'\n{slug} {chapter}:{verse}   missing {span!r}\n')
            fh.write(f'  ours     : {mine}\n')
            fh.write(f'  upstream : {theirs}\n')
        fh.write(f'\n\n-- {len(word_letters)} lost a lone "I" or "O", which is '
                 'a word --\n')
        for slug, chapter, verse, span, mine, theirs in word_letters:
            fh.write(f'\n{slug} {chapter}:{verse}   missing {span!r}\n')
            fh.write(f'  ours     : {mine}\n')
            fh.write(f'  upstream : {theirs}\n')
        fh.write(f'\n\n-- {len(unresolved)} differences of another shape --\n')
        for slug, chapter, verse, mine, theirs, raw in unresolved:
            fh.write(f'\n{slug} {chapter}:{verse}\n')
            fh.write(f'  ours     : {mine}\n')
            fh.write(f'  upstream : {theirs}\n')
            fh.write(f'  raw      : {raw}\n')
    print(f'Wrote {path}  '
          f'({len(transcription) + len(alt_excluded) + len(unresolved)} entries, '
          'untruncated)')

    path = os.path.join(CACHE, 'match-report.txt')
    with open(path, 'w') as fh:
        fh.write(f'coverage                             '
                 f'{"complete" if complete else "incomplete"}\n')
        fh.write(f'chapters read from the cache         {len(seen)}\n')
        fh.write(f'chapters in our text                 {len(stored)}\n')
        fh.write(f'chapters missing from the cache      {len(absent)}\n')
        fh.write(f'verses matching exactly              {exact}\n')
        fh.write(f'verses matching after normalising    {normalised}\n')
        fh.write(f'markup losses to repair              {len(repairs)}\n')
        fh.write(f'annotation markers excluded          {len(apparatus)}\n')
        fh.write(f'verse-division places excluded       {len(division)}\n')
        fh.write(f'verses with <alt> excluded           {len(alt_excluded)}\n')
        fh.write(f'lone "I" or "O", deferred            {len(word_letters)}\n')
        fh.write(f'deferred to the printed edition      {len(transcription)}\n')
        fh.write(f'unresolved differences               {len(unresolved)}\n')
    print(f'Wrote {path}')
    return 0 if complete else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
