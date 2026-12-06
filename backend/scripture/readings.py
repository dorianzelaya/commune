"""Whether a cached reading is the verses its citation names.

The lectionary citation decides the intended passage, so the question for a
cached reading is not "does its wording match our Bible" but "is it the
verses the citation names". Those are different questions and only the
second one justifies a rewrite.

Asking the first produced 106 proposed changes across 66 dates, and most of
them were our own two transcriptions of the 1582/1610 disagreeing: quire
against choir, abundance against aboundance, hungred against hungered,
Marie against Mary, Ægypt against Egypt, & against and. Those are the same
2,450 single-word differences already set aside for printed-edition
verification, and rewriting the readings on them would import the whole
unresolved pile into the Mass readings by the back door. The direction is
not even consistent -- judgment becomes judgement on one date and judgement
becomes judgment on another -- which is what two transcriptions look like
when neither is authoritative.

So the verdict is anchored on verses. Every verse the citation names is
looked for in the cached text, and the cached text is checked for anything
that belongs to no named verse. A reading is rewritten when the set of
verses it holds is wrong, and left alone when it holds the right verses in
the right order and only the spelling differs. Nothing is scored.
"""
import re

LIGATURES = (('æ', 'ae'), ('œ', 'oe'), ('Æ', 'Ae'), ('Œ', 'Oe'))

# The Hebrew letter names that head each octave of Psalm 119, with the
# translator's one-word gloss: "Aleph. Doctrine.", "Gimel. Fullness.".
# These are printed in our Bible as part of the verse and belong in the
# reader, where the psalm is being read as a psalm. A Mass reading of
# Psalm 119:17 is not meant to open with "Gimel. Fullness.".
HEBREW_LETTERS = ('Aleph', 'Beth', 'Gimel', 'Daleth', 'He', 'Vau', 'Zain',
                  'Heth', 'Teth', 'Jod', 'Caph', 'Lamed', 'Mem', 'Nun',
                  'Samech', 'Ain', 'Phe', 'Sade', 'Coph', 'Res', 'Sin', 'Tau')
HEADING = re.compile(r'^((?:Alleluia\.\s+)?)(' + '|'.join(HEBREW_LETTERS) +
                     r')\.\s+[A-Z][a-z]+\.\s+')
# The same thing anywhere in a passage. A cached reading is several verses
# joined, so a heading that opened verse 17 sits in the middle of it.
HEADING_ANYWHERE = re.compile(r'\b(' + '|'.join(HEBREW_LETTERS) +
                              r')\.\s+[A-Z][a-z]+\.\s+')

# Words our Bible holds with the space lost between them. Found by scanning
# the whole text for a pronoun or article fused to a following common word
# and confirmed one by one; the list is explicit so that no proper name
# (Herod, Ithamar, Obed, Osee, Aram) is ever touched. A reading whose fresh
# text contains one of these is held back: the fused word is a defect in our
# Bible, not historical spelling, and serving it would spread the defect.
FUSED_WORDS = ('Isay', 'Isaw', 'Ispake', 'Iwill', 'Ito', 'Iam', 'Ithy',
               'Isubverted', 'Ohow', 'Alie', 'Alion', 'Afire', 'Asmoke')

# A run of fewer words than this is never matched against a verse: short
# runs collide by accident, which is how "neighbouring single-word match"
# became evidence of verse division when it is evidence of nothing.
MIN_RUN = 4


def strip_heading(text):
    """The verse without its Hebrew-letter heading, for a reading."""
    return HEADING.sub(r'\1', text or '', count=1)


def words(s):
    """Normalised words: ligatures opened, & spelled, case and marks gone.

    This is the normalisation under which our two transcriptions of the same
    printed page agree about *which words are there*. It deliberately does
    not reconcile spelling: quire and choir stay different words, because
    they are, and the verdict below never needs them to match.
    """
    s = (s or '')
    for a, b in LIGATURES:
        s = s.replace(a, b)
    s = s.replace('&', ' and ').lower()
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    # One transcription prints Ægypt and Æthiopia, the other Egypt and
    # Ethiopia, so opening the ligature is not enough to make them the same
    # word: "ae" has to fold to "e" as well. This is a comparison only. It
    # never chooses text, and no verse is identified by it alone, so the
    # handful of unrelated words it also folds (Michael) cannot change which
    # passage gets served.
    return [w.replace('ae', 'e') for w in s.split()]


def fused_words_in(text):
    """Which known fused words this text carries."""
    present = set(words(text))
    return [f for f in FUSED_WORDS if f.lower() in present]


def repair_cached(cached):
    """The cached reading with the confirmed defects corrected and nothing else.

    This is the whole of item 4. A lost space or an editorial heading is a
    settled, named defect, and finding one says nothing about the rest of
    the passage. Replacing the reading wholesale on the strength of it would
    carry in every unverified wording difference alongside -- the quire and
    choir pile -- under cover of a repair that was agreed. So the repair is
    made in place, in the cached text, and every other word is left exactly
    as it stands.
    """
    out = cached or ''
    for fused in FUSED_WORDS:
        out = re.sub(r'\b' + fused + r'\b', f'{fused[0]} {fused[1:]}', out)
    out = HEADING_ANYWHERE.sub('', out)
    out = strip_heading(out)
    return re.sub(r'\s{2,}', ' ', out).strip()


def cached_defects(cached):
    """Defects in the cached reading itself, which no wording question excuses.

    Both of these were held back as spelling differences, and neither is
    one. A cached reading carrying "Isay" or "Afire" carries a defect that
    has since been repaired in our Bible, so the cache is now the only place
    it survives. A cached reading carrying "Gimel. Fullness." carries an
    editorial heading that belongs in the reader and not in a Mass reading.
    Both are settled, so both are rewritten regardless of how the rest of
    the wording compares.
    """
    out = []
    fused = fused_words_in(cached)
    if fused:
        out.append('the cached text carries ' + ', '.join(fused) +
                   ', a lost space since repaired in our Bible')
    found = HEADING_ANYWHERE.findall(cached or '')
    if found:
        out.append('the cached text carries the editorial heading(s) ' +
                   ', '.join(sorted(set(found))) +
                   ', which belong in the reader and not in a reading')
    return out


def _find(haystack, needle, start):
    """Where `needle` sits in `haystack` at or after `start`, else None.

    Exact, or with one word differing, which is the width of the known
    disagreement between the two transcriptions. A verse is matched whole:
    there is no partial credit and no score.
    """
    n = len(needle)
    if not n:
        return None
    for i in range(start, len(haystack) - n + 2):
        # one word substituted
        window = haystack[i:i + n]
        if len(window) == n:
            if window == needle or sum(
                    1 for a, b in zip(window, needle) if a != b) <= 1:
                return i, i + n
        # one word present here and not there, either way round
        for m in (n - 1, n + 1):
            if m < 1:
                continue
            w2 = haystack[i:i + m]
            if len(w2) == m and _off_by_one_word(w2, needle):
                return i, i + m
    return None


def _off_by_one_word(a, b):
    """True when a and b differ by exactly one inserted or deleted word."""
    long, short = (a, b) if len(a) > len(b) else (b, a)
    if len(long) - len(short) != 1:
        return False
    for k in range(len(long)):
        if long[:k] + long[k + 1:] == short:
            return True
    return False


def verdict(cached, verses, pool=(), selection_verified=False):
    """('rewrite' | 'leave', reason) for one cached reading.

    `verses` is [((chapter, verse), text), ...] in citation order: the
    verses the citation names, as our Bible holds them. `pool` is every
    verse of the chapters involved, named or not, which is what makes it
    possible to say *why* a long run is there rather than only that it is.

    The reasoning runs on run length, not on a count of differences. Two
    transcriptions of one printed page disagree a word at a time, however
    many times; a wrong verse, a repeated verse or a missing verse shows up
    as a long run of words present on one side and absent on the other. So
    short differences are transcription whatever their number, and every
    long run has to be accounted for by an actual verse.
    """
    have = words(repair_cached(cached))
    if not have:
        return 'rewrite', 'nothing is cached'
    named = [(w, words(strip_heading(t))) for w, t in verses]
    want = [x for _w, ws in named for x in ws]
    if not want:
        return 'rewrite', 'the citation names no text we hold'

    import difflib
    sm = difflib.SequenceMatcher(None, have, want, autojunk=False)
    runs = []
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        if (a2 - a1) >= MIN_RUN:
            runs.append(('cached only', have[a1:a2]))
        if (b2 - b1) >= MIN_RUN:
            runs.append(('ours only', want[b1:b2]))

    if not runs:
        defects = cached_defects(cached)
        if defects:
            # The verses are right, so only the defect is touched. The
            # replacement is the cached text with that one thing corrected.
            return 'repair', '; '.join(defects)
        fused = fused_words_in(' '.join(t for _w, t in verses))
        if fused:
            return ('leave', 'our Bible has lost the space in '
                    + ', '.join(fused) + ', so rewriting would put that into '
                    'the reading; the cached text is already these verses')
        return ('leave', describe_wording(have, want))

    named_set = {w for w, _ in named}
    reasons = []
    for side, run in runs:
        where = _which_verse(run, named) or _which_verse(run, pool)
        if where is None:
            reasons.append((None, f'{side}: a run of {len(run)} words that is '
                            f'no verse of these chapters: '
                            f'{" ".join(run)[:70]!r}'))
        elif side == 'cached only' and where not in named_set:
            reasons.append((True, f'the cached text holds {where[0]}:{where[1]}, '
                            'which the citation does not name'))
        elif side == 'cached only':
            reasons.append((True, f'the cached text says {where[0]}:{where[1]} '
                            'twice or out of the citation order'))
        elif where not in named_set:
            reasons.append((False, f'rewriting would serve {where[0]}:{where[1]}, '
                            'which the citation does not name'))
        else:
            reasons.append((True, f'the cached text is missing '
                            f'{where[0]}:{where[1]}, which the citation names'))

    if any(ok is None for ok, _ in reasons):
        unexplained = '; '.join(why for ok, why in reasons if ok is None)
        if not selection_verified:
            return 'leave', f'held back: {unexplained}'
        # The selection has been checked against the lectionary source, so
        # the mapping is not in doubt. That still does not make every
        # unexplained run a wrong passage: a verified verse number says
        # nothing about whether two transcriptions of that verse differ. So
        # the override has to earn its way, on the verses themselves.
        missing, in_order = _trace(have, named)
        if not missing and in_order:
            return ('leave', 'held back: the selection is confirmed and every '
                    'verse it names is already cached, in order, so what is '
                    'left is wording: ' + describe_wording(have, want))
        if not missing:
            return ('rewrite', 'every verse the citation names is cached but '
                    'not in the order it gives them')
        elsewhere = [w for w, vw in pool
                     if w not in {n for n, _ in named} and _find(have, vw, 0)]
        if elsewhere:
            where = ', '.join(f'{c}:{v}' for c, v in elsewhere[:3])
            return ('rewrite', f'the cached text is missing ' +
                    ', '.join(f'{c}:{v}' for c, v in missing[:3]) +
                    f' and holds {where}, outside the selection, so it is a '
                    'different passage')
        return ('leave', 'held back: the selection is confirmed and ' +
                ', '.join(f'{c}:{v}' for c, v in missing[:3]) +
                ' cannot be found in the cached text, but nothing in it '
                'belongs to another passage either, so this is not settled: '
                + unexplained)
    if any(ok is False for ok, _ in reasons):
        return ('leave', 'held back: ' + '; '.join(
            why for ok, why in reasons if ok is False))
    return 'rewrite', '; '.join(why for _ok, why in reasons)


def _which_verse(run, candidates):
    """The verse this run is, matched whole, or None.

    Whole means whole: the run and the verse are the same words apart from
    at most one, or the run is the verse's opening or closing words. A run
    that merely shares some words with a verse is not that verse, which is
    why a single-word agreement with a neighbour never established anything.
    """
    if len(run) < MIN_RUN:
        return None
    for where, vw in candidates:
        if not vw or len(vw) < MIN_RUN:
            continue
        if _find(run, vw, 0) or _find(vw, run, 0):
            return where
    return None


def describe_wording(cached_words, our_words):
    """How the two transcriptions differ, when they hold the same verses.

    Nothing here is called harmless. A swapped word is usually one of the
    two transcriptions spelling something differently, and sometimes it is
    one of them being wrong; this cannot tell which, so it reports the pair
    and defers. A word present on one side and absent on the other is
    reported separately because it is the shape a real omission takes.
    Neither is acted on.
    """
    import difflib
    sm = difflib.SequenceMatcher(None, cached_words, our_words, autojunk=False)
    swaps, only_cached, only_ours = [], [], []
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        if tag == 'replace':
            swaps.append((' '.join(cached_words[a1:a2]),
                          ' '.join(our_words[b1:b2])))
        elif tag == 'delete':
            only_cached.extend(cached_words[a1:a2])
        else:
            only_ours.extend(our_words[b1:b2])
    bits = []
    if swaps:
        bits.append('word substitutions, undetermined: ' + ', '.join(
            f'{a}/{b}' for a, b in swaps[:4]) +
            (f' and {len(swaps) - 4} more' if len(swaps) > 4 else ''))
    if only_cached:
        bits.append('words only in the cache: ' + ', '.join(only_cached[:6]))
    if only_ours:
        bits.append('words only in ours: ' + ', '.join(only_ours[:6]))
    head = ('already the verses the citation names; '
            if bits else 'already the verses the citation names')
    return head + '; '.join(bits)


def _trace(have, named):
    """(verses not found in the cached text, whether the rest are in order).

    Each verse is looked for on its own rather than after the one before,
    so a transposition shows up as present-but-out-of-order instead of
    missing. This is what keeps a verified selection from authorising a
    wholesale replacement when the only trouble is wording.
    """
    missing, positions = [], []
    for where, vw in named:
        if not vw:
            continue
        hit = _find(have, vw, 0)
        if hit is None:
            missing.append(where)
        else:
            positions.append(hit[0])
    return missing, positions == sorted(positions)
