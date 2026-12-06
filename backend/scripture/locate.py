"""Find where a stored passage actually sits in our Bible.

The curated passages were seeded over a long period and not all of them were
written in the same numbering. Some carry a modern psalm number with a Douay
verse number, which no single convention explains: "Psalms 55:23" with the
text of our 54:23, where reading the citation as modern gives 54:24 and a
verse about bloody men instead of casting your care on the Lord.

Guessing which convention a row used is the wrong way round. The stored text
says where it came from, so this searches for it. When a passage turns out to
be scripture sitting somewhere other than where its citation points, the
citation is what is wrong, and replacing the text would throw away the right
words to satisfy a bad reference.
"""
import re

from sqlalchemy import text as sql

_BOOK_CACHE = {}


def normalise(s):
    """Lower case, no punctuation, and no spaces either.

    Punctuation goes because the same verse is punctuated differently by
    whoever typed it into a seed file than by our own text. Spaces go for
    the same reason one step further: several stored passages have lost a
    space, as in "Acovetous man shall not be filled", and a missing space
    should no more hide a match than a missing comma.
    """
    s = re.sub(r'[^\w\s]', ' ', (s or '').lower())
    return ''.join(s.split())


def book_verses(db, slug):
    """[(chapter, verse, normalised_text)] for a whole book, cached."""
    if slug not in _BOOK_CACHE:
        rows = db.execute(sql(
            'select chapter_num, verse_num, text from bible_verses '
            'where book_slug = :s and verse_num > 0 '
            'order by chapter_num, verse_num'), {'s': slug}).mappings().all()
        _BOOK_CACHE[slug] = [(r['chapter_num'], r['verse_num'],
                              normalise(r['text'])) for r in rows]
    return _BOOK_CACHE[slug]


def locate(db, slug, stored, max_verses=30):
    """Where this text sits in the book, as (chapter, [verses]), or None.

    Matches a contiguous run of verses inside one chapter whose text, run
    together, is the stored passage. The first and last verse may be
    partially quoted, because a citation like 3a takes half a verse, so the
    run has to contain the stored text rather than equal it.
    """
    want = normalise(stored)
    if len(want) < 25:
        return None                     # too short to place with confidence
    verses = book_verses(db, slug)
    if not verses:
        return None

    for i, (ch, v, body) in enumerate(verses):
        # The run may start part way into a verse, or the verse part way
        # into the passage, so either may open the other.
        if not body or (body[:40] not in want and want[:40] not in body):
            continue
        run, joined = [], ''
        for ch2, v2, body2 in verses[i:i + max_verses]:
            if ch2 != ch:
                break
            run.append(v2)
            joined += body2
            if want in joined:
                # Trim verses off the end the passage does not reach.
                while len(run) > 1:
                    shorter = ''.join(
                        b for c, vv, b in verses[i:i + len(run) - 1] if c == ch)
                    if want in shorter:
                        run.pop()
                    else:
                        break
                return ch, run
            if len(joined) > len(want) + 250:
                break
    return None


def citation_for(resolve, book_name, source, chapter, verses):
    """A citation in this source's numbering that resolves to that location.

    Candidates are generated and then checked by resolving them, so the
    answer is never a guess about the numbering: either a candidate lands
    exactly on the verses the text was found at, or none does and the caller
    is told so.
    """
    lo, hi = verses[0], verses[-1]
    want = (chapter, list(range(lo, hi + 1)))
    seen = set()
    for dch in (0, 1, -1):
        for dv in (0, 1, -1, 2, -2):
            a, b = lo + dv, hi + dv
            if a < 1:
                continue
            ref = (f'{book_name} {chapter + dch}:{a}'
                   if a == b else f'{book_name} {chapter + dch}:{a}-{b}')
            if ref in seen:
                continue
            seen.add(ref)
            try:
                r = resolve(ref, source)
            except Exception:
                continue
            if not r.verified:
                continue
            got = [(c, list(vs)) for c, vs in r.segments]
            if got == [want]:
                return ref
    return None
