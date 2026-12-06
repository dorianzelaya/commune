"""Citation syntax. Nothing in this module knows about any Bible edition.

Its only job is to turn the string a source wrote into structure. Which
numbering that string is in, and where those numbers land in our own text,
are separate questions answered by conventions.py and mapping.py.
"""
import re
from dataclasses import dataclass, field


@dataclass
class Segment:
    """One chapter and the verses selected from it.

    A range end of None means "to the end of this chapter", which is what the
    first half of a cross-chapter run selects. This module has no edition to
    ask how long a chapter is, so it says so rather than guessing a ceiling.
    """
    chapter: int | str          # int, or a letter for NABRE's Esther additions
    verses: list[tuple[int, int | None]]    # inclusive ranges
    partial_start: str | None = None  # the "a" of 27a, kept, never acted on
    partial_end: str | None = None


@dataclass
class Citation:
    book: str
    segments: list[Segment] = field(default_factory=list)
    # A lectionary may offer a long form and a short form. They are different
    # readings, so they are kept apart and never merged into one passage.
    alternatives: list["Citation"] = field(default_factory=list)
    raw: str = ""


_BOOK = re.compile(r'^\s*((?:[1-4]|I{1,3}|IV)\s+)?([A-Za-z][A-Za-z\'\s]*?)\s+(?=[\dA-F]+\s*:)')
# Same, for a citation with no chapter at all: "Jude 17, 20b-25". A citation
# without a colon has no chapter to name, so its numbers are verses.
_BOOK_ONLY = re.compile(r'^\s*((?:[1-4]|I{1,3}|IV)\s+)?([A-Za-z][A-Za-z\'\s]*?)\s+(?=\d)')
_DASH = dict.fromkeys(map(ord, '‐‑‒–—―'), '-')


def _clean(tok: str) -> str:
    """Normalise one token's spelling without changing which verses it names.

    The readings feed is inconsistent about three things that carry no
    meaning: a trailing full stop on the last token, capital letter suffixes
    ("15AB" beside "15ab"), and a space before a suffix ("12 cd").
    """
    tok = tok.strip().rstrip('.').strip()
    tok = re.sub(r'(\d)\s+([a-zA-Z]+)', r'\1\2', tok)
    # A suffix is lower case here whatever the source wrote. "15AB", "3Ab"
    # and "3ab" are the same half-verse, and only the digits select it.
    return re.sub(r'(?<=\d)([A-Za-z]+)', lambda m: m.group(1).lower(), tok)


def _verse_token(tok: str):
    """'3', '3-9', '27a', '12cd' -> (start, end, suffix_start, suffix_end)."""
    tok = _clean(tok)
    # "3b4" is a missing hyphen, and "9-10-11-12" is stanzas joined with
    # hyphens instead of commas. Both name a run from the first number to
    # the last, which is what they are read aloud as.
    tok = re.sub(r'^(\d+)([a-z]+)(\d+)$', r'\1\2-\3', tok)
    chain = re.match(r'^(\d+)([a-z]*)(?:\s*-\s*\d+[a-z]*){2,}$', tok)
    if chain:
        nums = re.findall(r'\d+', tok)
        suf = re.findall(r'\d+([a-z]*)', tok)
        return int(nums[0]), int(nums[-1]), suf[0] or None, suf[-1] or None
    m = re.match(r'^(\d+)([a-z]*)(?:\s*-\s*(\d+)([a-z]*))?$', tok)
    if not m:
        raise ValueError(f'unparseable verse token: {tok!r}')
    a, sa, b, sb = m.groups()
    return int(a), int(b or a), sa or None, sb or None


def parse(raw: str) -> Citation:
    """Parse a citation. Raises ValueError rather than guessing."""
    text = raw.translate(_DASH).strip()

    # Alternative readings: "Matthew 4:12-23 or 4:12-17". Split first, so the
    # alternatives never contaminate one another's verse lists.
    if re.search(r'\bor\b', text):
        head, _, tail = text.partition(' or ')
        first = parse(head)
        tail = tail.strip()
        if not _BOOK.match(tail):              # "4:12-17" inherits the book
            tail = f'{first.book} {tail}'
        first.alternatives.append(parse(tail))
        first.raw = raw
        return first

    m = _BOOK.match(text)
    implicit_chapter = False
    if not m:
        # No "chapter:" anywhere. A one-chapter book is cited by verse alone
        # ("Jude 17, 20b-25"), so the chapter is 1.
        m = _BOOK_ONLY.match(text) if ':' not in text else None
        if not m:
            raise ValueError(f'no book in citation: {raw!r}')
        implicit_chapter = True
    book = (m.group(1) or '').strip()
    book = (book + ' ' + m.group(2)).strip()
    rest = text[m.end():]
    if implicit_chapter:
        rest = f'1:{rest}'

    cit = Citation(book=book, raw=raw)
    # ';' starts a new chapter outright. '&' and ',' stay inside one.
    for chunk in rest.split(';'):
        chunk = chunk.replace('&', ',').strip()
        if not chunk:
            continue
        cm = re.match(r'^\s*([\dA-F]+)\s*:\s*(.+)$', chunk)
        if not cm:
            raise ValueError(f'no chapter in segment: {chunk!r}')
        ch_raw, body = cm.group(1), cm.group(2)
        chapter = int(ch_raw) if ch_raw.isdigit() else ch_raw   # Esther A-F
        verses, carry = [], None
        for tok in re.split(r',| and ', body):
            tok = tok.strip()
            if not tok:
                continue
            # a cross-chapter run: "31-5:1" inside this segment. The chapter
            # it runs into may carry a range of its own ("1:1-2:1-2").
            cross = re.match(
                r'^(\d+)([a-z]*)\s*-\s*(\d+)\s*:\s*(\d+)([a-z]*)(?:\s*-\s*(\d+)([a-z]*))?$',
                _clean(tok))
            if cross:
                s, nch = int(cross.group(1)), int(cross.group(3))
                ne = int(cross.group(6) or cross.group(4))
                verses.append((s, None))         # to the end of this chapter
                cit.segments.append(Segment(chapter, verses))
                verses = [(int(cross.group(4)) if cross.group(6) else 1, ne)]
                # Everything after a cross-chapter run belongs to the chapter
                # it ran into: "Matthew 9:35-10:1, 5a, 6-8" is 9:35-38 and
                # then 10:1, 10:5, 10:6-8, not 9:5 and 9:6-8.
                chapter = nch
                continue
            a, b, sa, sb = _verse_token(tok)
            verses.append((a, b))
        if verses:
            cit.segments.append(Segment(chapter, verses))
    if not cit.segments:
        raise ValueError(f'no verses in citation: {raw!r}')
    return cit
