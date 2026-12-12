"""Translation-specific verse mapping.

Loads the derived table and answers one question: given a book, a chapter and
verse numbers in some convention, which verses of OUR Douay are those?

It will refuse rather than guess. A chapter whose derivation was not verified
is never mapped automatically; callers get `verified=False` and decide.
"""
import json
import os
import re
from dataclasses import dataclass

_HERE = os.path.dirname(__file__)
with open(os.path.join(_HERE, 'verse_map.json')) as fh:
    TABLE = json.load(fh)

CONVENTION_LAYER = TABLE['convention_layer']
EDITION_LAYER = TABLE['edition_layer']
# Two Psalters, because modern editions disagree with each other about them.
# NABRE and the lectionary number the Hebrew superscription as a verse, as the
# Vulgate and our own text do; the King James tradition leaves it unnumbered
# and so runs one or two verses low in 61 psalms.
PSALM_TABLES = {
    'nabre': TABLE['psalm_table_nabre'],
    'seek': TABLE['psalm_table_kjv'],
}
CHAPTER_LENGTHS = TABLE['chapter_lengths']          # slug -> {"chapter": last_verse}
NABRE_LENGTHS = TABLE['nabre_chapter_lengths']
NABRE_FOLLOWS_KJV = TABLE.get('nabre_follows_kjv', {})

UNVERIFIED = set(TABLE['unverified_chapters'])      # "book chapter"


def last_verse(slug, chapter, convention='nabre'):
    """Last verse of a chapter, or None if unknown.

    A citation that runs from one chapter into the next ("Genesis 1:1-2:2")
    has to stop the first chapter somewhere, and guessing a ceiling enumerates
    verses that do not exist. Measure it in the numbering the citation is
    written in: for the Psalter, the modern chapter 55 and our chapter 55 are
    not the same psalm, so reaching for the wrong one is worse than not
    answering.
    """
    table = CHAPTER_LENGTHS if convention == 'douay' else NABRE_LENGTHS
    got = table.get(slug, {}).get(str(chapter))
    if got is None and convention != 'douay':
        # Daniel and Esther have no single modern counterpart; their own
        # lengths are the best available and the convention layer has already
        # accounted for the additions.
        got = CHAPTER_LENGTHS.get(slug, {}).get(str(chapter))
    return got

VERIFIED_CLASSES = {
    'verified direct correspondence',
    'verified numbering difference',
    'verified superscription offset',
    'combined or divided verses',
    'reordered verses',
}


@dataclass
class Resolved:
    segments: list          # [(chapter, [verse, ...]), ...] in Douay numbers
    verified: bool
    notes: list


def _apply_convention(slug, chapter, verses, notes, convention='nabre'):
    """NABRE chapter divisions that our Douay does not share.

    These rules are NABRE's, not every modern edition's. Where NABRE follows
    the Hebrew and splits a chapter, the King James tradition follows the
    Vulgate and does not: Joel, Malachi, Zechariah 2, Isaiah 8/9 and Genesis
    32 all differ between the two. The Seek citations are hand written from
    ordinary English references, so applying NABRE's rules to them moved
    Isaiah 9:6 a verse off the child who is born.
    """
    if convention != 'nabre':
        if isinstance(chapter, str):
            # A letter chapter is NABRE's way of numbering the Greek
            # additions to Esther. No other convention writes one, so this is
            # a mislabelled source rather than something to map.
            raise ValueError(f'{slug} chapter {chapter!r} is NABRE notation but the '
                             f'citation was read as {convention}')
        return [(chapter, verses)]
    rules = CONVENTION_LAYER.get(slug)
    if not rules:
        return [(chapter, verses)]
    if isinstance(rules, dict) and 'letters' in rules and isinstance(chapter, str):
        spec = rules['letters'].get(chapter)
        if not spec:
            raise ValueError(f'no mapping for {slug} letter chapter {chapter!r}')
        spans = spec.get('douay_spans') or [[spec['douay_chapter'], spec['douay_verses']]]
        flat = []
        for ch, (a, b) in spans:
            flat.extend((ch, v) for v in range(a, b + 1))
        out = {}
        for v in verses:
            if v - 1 >= len(flat):
                raise ValueError(f'{slug} {chapter}:{v} is past the end of that addition')
            ch, dv = flat[v - 1]
            out.setdefault(ch, []).append(dv)
        if spec.get('uncertain'):
            notes.append(f'{slug} {chapter}: {spec["uncertain"]}')
        return sorted(out.items())
    out = {}
    for v in verses:
        hit = None
        for r in (rules if isinstance(rules, list) else rules.get('rules', [])):
            if r['nabre_chapter'] == chapter and r['nabre_verses'][0] <= v <= r['nabre_verses'][1]:
                hit = r
                break
        if hit:
            off = hit['douay_verses'][0] - hit['nabre_verses'][0]
            out.setdefault(hit['douay_chapter'], []).append(v + off)
        else:
            out.setdefault(chapter, []).append(v)
    return sorted(out.items())


def _apply_edition(slug, chapter, verses, notes, convention='nabre'):
    """Verse-level differences inside a chapter.

    Returns (verses, confirmed). `confirmed` is False when the verses came
    back by a route the derivation does not actually cover, so that the
    caller cannot report the result as verified without deciding what to do
    about it.
    """
    key = f'{slug} {chapter}'
    entry = EDITION_LAYER.get(key)
    if entry is None:
        return verses, True                # identity, and it is a verified identity
    if entry['class'] not in VERIFIED_CLASSES:
        raise Unverified(key, entry['class'])
    if convention == 'nabre':
        # This mapping was derived against the King James, the only complete
        # modern text available offline, and it does not automatically hold
        # for NABRE. Which way it falls is decided by the verse counts.
        #
        # Same count in both: the editions put the same verses in a
        # different order, or break them in a different place, and every
        # modern edition follows the Greek here. Matthew 5 is the case that
        # matters — the Vulgate has the meek before those who mourn, so the
        # Beatitude cited as 5:4 is printed at 5:5 — and the mapping is as
        # right for the lectionary as for anything else. Apply it.
        #
        # Different counts: one edition has verses the other does not, and
        # NABRE may side with either. The King James gives 2 Corinthians 13
        # fourteen verses where NABRE and our own text give it thirteen, so
        # applying its division to a lectionary citation drops the last
        # verse of the reading. Read at our own numbering and say the
        # chapter is unconfirmed rather than move the passage on evidence
        # that does not cover this edition.
        ours = CHAPTER_LENGTHS.get(slug, {}).get(str(chapter))
        theirs = NABRE_LENGTHS.get(slug, {}).get(str(chapter))
        if key in NABRE_FOLLOWS_KJV:
            # Settled by the citations themselves: the lectionary names a
            # verse this chapter does not have in our text, so NABRE numbers
            # it the way the King James does and the map applies as derived.
            notes.append(f'{key}: {NABRE_FOLLOWS_KJV[key]}')
        elif ours is None or theirs is None or ours != theirs:
            if ours is not None and all(v <= ours for v in verses):
                notes.append(f'{key}: the editions number a different count of verses '
                             'and ours was derived from the King James; read at our '
                             'own numbering, unconfirmed for this convention')
                return verses, False
            raise Unverified(key, 'verse division not established for this convention')
    lookup = {}
    for douay, modern in entry['mapping']:
        for m in modern:
            lookup.setdefault(m, []).extend(douay)
    out = []
    for v in verses:
        out.extend(lookup.get(v, [v]))
    seen, uniq = set(), []
    for v in out:
        if v not in seen:
            seen.add(v); uniq.append(v)
    return uniq, True


class Unverified(Exception):
    def __init__(self, key, cls):
        super().__init__(f'{key} is classified {cls!r} and has not been verified; '
                         'it is not mapped automatically')
        self.key, self.cls = key, cls


def _psalms(chapter, verses, notes, convention) -> Resolved:
    """The Psalter, straight from its own table.

    It does not go through the two layers. The Vulgate both renumbers whole
    psalms and counts the Hebrew superscription as a verse, and those two
    differences interact: 59 psalms sit one verse later than their modern
    numbering, five sit two later, and several run two psalms together or
    split one in half. Composing a chapter layer with a verse layer got this
    wrong in both directions, so every verse of the Psalter is mapped
    explicitly instead.
    """
    table = PSALM_TABLES.get(convention)
    if table is None:
        return Resolved([], False, notes + [
            f'no Psalter table for {convention!r}; the psalm numbering of that source '
            'has not been established, and reading it with the wrong one shifts the '
            'passage by a verse'])
    out = {}
    missing = []
    for v in verses:
        hit = table.get(f'{chapter}:{v}')
        if hit is None:
            missing.append(f'{chapter}:{v}')
            continue
        ch, dv = hit
        out.setdefault(ch, []).extend(dv if isinstance(dv, list) else [dv])
    if not out:
        return Resolved([], False, notes + ['no such verse in the Psalter: '
                                            + ', '.join(missing)] if missing else notes)
    final = []
    for ch in sorted(out):
        seen, uniq = set(), []
        for v in out[ch]:
            if v not in seen:
                seen.add(v); uniq.append(v)
        final.append((ch, uniq))
    if missing:
        # Part of the citation has nowhere to go. The verses that did resolve
        # are returned so the caller can say which ones are missing, but a
        # passage short of what was asked for is not a verified passage: the
        # reader would simply see a short reading and have no way to know.
        notes.append('no such verse in the Psalter: ' + ', '.join(missing))
        return Resolved(final, False, notes)
    return Resolved(final, True, notes)


# Citations checked verse by verse against the lectionary source, kept here
# rather than in the generated map so the evidence sits where it is read and
# survives the map being rebuilt. The per-verse anchors are the point: a
# chapter-wide rule would claim far more than was looked at, and an opening
# phrase on its own only shows where a passage starts.
CHECKED_AGAINST_THE_LECTIONARY = {
    # https://bible.usccb.org/bible/readings/121226.cfm
    # https://scriptura.fsspx.org/en/challoner/jdt/13
    # The blessing of Judith in NABRE 13:18 corresponds to Douay 13:23-24;
    # NABRE 13:19 corresponds to Douay 13:25. This confirms the generated
    # table's anchors for these two verses, not the remainder of Judith.
    # As elsewhere, the selection uses complete shared Douay verse addresses,
    # not a newly composed liturgical text or an invented subverse boundary.
    'nabre|Judith 13:18bcde, 19': {
        'segments': [[13, [23, 24, 25]]],
        'note': 'Guadalupe: USCCB 2026-12-12 selection checked against '
                'Douay Judith 13:23-25. Only this selection is verified.',
    },
    # https://bible.usccb.org/bible/readings/110826.cfm
    # NABRE 6:12 "Resplendent and unfading" is our 6:13; 6:13 "She hastens
    # to make herself known" is our 6:14 ("She preventeth them that covet
    # her"); 6:14 "whoever watches for her at dawn will find her waiting at
    # the gate" is our 6:15; 6:15 "For taking thought of her is perfect
    # understanding" is our 6:16, word for word; 6:16 "she makes her own
    # rounds, seeking those worthy of her" is our 6:17. All five cited
    # verses anchored. The rest of Wisdom 6 stays unconfirmed.
    'nabre|Wisdom 6:12-16': {
        'segments': [[6, [13, 14, 15, 16, 17]]],
        'note': 'Wisdom 6:12-16 checked verse by verse against the USCCB '
                'page for 2026-11-08; our numbering runs one ahead through '
                'this range. Only this range is verified.',
    },
    # https://bible.usccb.org/bible/readings/071826.cfm
    # NABRE 10:1 "Why, O LORD, do you stand aloof / Why hide in times of
    # trouble" is our 9:22; 10:2 "Proudly the wicked ... who are caught" is
    # our 9:23; 10:3 "For the wicked ... and the covetous" is our 9:24;
    # 10:4 "The wicked man ... There is no" is our 9:25; 10:7 "His mouth is
    # ... under his tongue" is our 9:28, word for word; 10:8 "He lurks in
    # ... his eyes spy" is our 9:29; 10:14 "You do see ... taking them in"
    # is our 9:35. All seven cited verses anchored. This is the psalm our
    # edition joins to 9, which the psalm mapping already handles; the entry
    # records that the whole selection was checked, not only its opening.
    'nabre|Psalm 10:1-2, 3-4, 7-8, 14': {
        'segments': [[9, [22, 23, 24, 25, 28, 29, 35]]],
        'note': 'Psalm 10:1-2, 3-4, 7-8, 14 checked verse by verse against '
                'the USCCB page for 2026-07-18; modern psalm 10 is the '
                'second half of our psalm 9. Only this selection is verified.',
    },
    # https://bible.usccb.org/bible/readings/071026.cfm
    # Identity across the whole citation: NABRE 14:2 "Return, O Israel" is
    # our 14:2, 14:3 "Take with you" our 14:3, 14:4 "Assyria will not" our
    # 14:4, 14:5 "I will heal" our 14:5, 14:6 "I will be" our 14:6, 14:7
    # "His splendor shall" our 14:7, 14:8 "Again they shall" our 14:8, 14:9
    # "Ephraim! What more" our 14:9, 14:10 "Let him who / Straight are the"
    # our 14:10. The chapters differ in length because NABRE puts our 14:1
    # at 13:16, which is outside this citation.
    'nabre|Hosea 14:2-10': {
        'segments': [[14, [2, 3, 4, 5, 6, 7, 8, 9, 10]]],
        'note': 'Hosea 14:2-10 checked verse by verse against the USCCB page '
                'for 2026-07-10: identity through this range. Only this '
                'range is verified.',
    },
    # https://bible.usccb.org/bible/readings/072926.cfm
    # Identity: 11:19 "Many of the" our 11:19, 11:20 "When Martha heard" our
    # 11:20, 11:21 our 11:21, 11:22 "But even now" our 11:22, 11:23 "Your
    # brother will" our 11:23, 11:24 "I know he" our 11:24, 11:25 "I am the"
    # our 11:25, 11:26 "Do you believe" our 11:26, 11:27 "Yes, Lord" our
    # 11:27. John 11 differs in length elsewhere, not here.
    'nabre|John 11:19-27': {
        'segments': [[11, [19, 20, 21, 22, 23, 24, 25, 26, 27]]],
        'note': 'John 11:19-27 checked verse by verse against the USCCB page '
                'for 2026-07-29: identity through this range. Only this '
                'range is verified.',
    },
    # https://bible.usccb.org/bible/readings/081526-Day
    # The page numbers these itself. 11:19A "God\'s temple in" is our 11:19;
    # 12:1 "A great sign" our 12:1; 12:2 "She was with" our 12:2; 12:3 "Then
    # another sign" our 12:3; 12:4 "Its tail swept / Then the dragon" our
    # 12:4; 12:5 "She gave birth / Her child was" our 12:5; 12:6A "The woman
    # herself" our 12:6; 12:10A "Then I heard" and 12:10B "Now have
    # salvation" our 12:10. Identity, and the letter suffixes are served as
    # whole verses as everywhere else.
    'nabre|Revelation 11:19A; 12:1-6A, 10AB': {
        'segments': [[11, [19]], [12, [1, 2, 3, 4, 5, 6, 10]]],
        'note': 'Revelation 11:19a; 12:1-6a, 10ab checked verse by verse '
                'against the USCCB page for 2026-08-15: identity through '
                'this selection. Only this selection is verified.',
    },
    # https://bible.usccb.org/bible/readings/091326.cfm
    # NABRE 27:30 "Wrath and anger" is our 27:33; 28:1 "The vengeful will"
    # our 28:1; 28:2 "Forgive your neighbor\'s" our 28:2; 28:3 "Could anyone
    # nourish" our 28:3; 28:4 "Could anyone refuse" our 28:4; 28:5 "If one
    # who" our 28:5; 28:6 "Remember your last" our 28:6; 28:7 "Think of the"
    # covers our 28:7 and 28:8. A cross-chapter citation, so the first
    # segment moves and the second does not.
    'nabre|Sirach 27:30-28:7': {
        'segments': [[27, [33]], [28, [1, 2, 3, 4, 5, 6, 7, 8]]],
        'note': 'Sirach 27:30-28:7 checked verse by verse against the USCCB '
                'page for 2026-09-13; our 27:33 opens it and NABRE 28:7 '
                'covers our 28:7-8. Only this selection is verified.',
    },
    # https://bible.usccb.org/bible/readings/100226.cfm
    # 38:1 "The LORD addressed" our 38:1; 38:12 "Have you ever" our 38:12;
    # 38:13 "For taking hold" our 38:13; 38:14 "The earth is" our 38:14;
    # 38:15 "But from the" our 38:15; 38:16 "Have you entered" our 38:16;
    # 38:17 "Have the gates" our 38:17 word for word; 38:18 "Have you
    # comprehended / Tell me, if" our 38:18; 38:19 "Which is the" our 38:19;
    # 38:21 "You know, because" our 38:21. Then the chapter break: NABRE
    # 40:3 "Then Job answered" is our 39:33, 40:4 "Behold, I am / I put my"
    # our 39:34, 40:5 "Though I have" our 39:35. Our chapter 40 begins at
    # what NABRE numbers 40:6.
    'nabre|Job 38:1, 12-21; 40:3-5': {
        'segments': [[38, [1, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]],
                     [39, [33, 34, 35]]],
        'note': 'Job 38:1, 12-21; 40:3-5 checked verse by verse against the '
                'USCCB page for 2026-10-02; the second segment falls in our '
                'chapter 39, which is where the editions divide Job '
                'differently. Only this selection is verified.',
    },
    # https://bible.usccb.org/bible/readings/112626-Thanksgiving
    # NABRE 50:22 "And now, bless / Who fosters people\'s" is our 50:24;
    # 50:23 "May he grant" our 50:25; 50:24 "May his goodness" our 50:26.
    'nabre|Sirach 50:22-24': {
        'segments': [[50, [24, 25, 26]]],
        'note': 'Sirach 50:22-24 checked verse by verse against the USCCB '
                'page for 2026-11-26; our numbering runs two ahead through '
                'this range. Only this range is verified.',
    },
    # https://bible.usccb.org/bible/readings/121726.cfm
    # NABRE 49:2 "Assemble and listen" is our 49:2, with the page printing
    # the 49:1 narrative lead-in before it as lectionaries do; 49:8 "You,
    # Judah, shall" our 49:8; 49:9 "Judah, like a / He crouches like" our
    # 49:9; 49:10 "The scepter shall" our 49:10. Identity.
    'nabre|Genesis 49:2, 8-10': {
        'segments': [[49, [2, 8, 9, 10]]],
        'note': 'Genesis 49:2, 8-10 checked verse by verse against the USCCB '
                'page for 2026-12-17: identity through this selection. Only '
                'this selection is verified.',
    },
    # https://bible.usccb.org/bible/readings/070626.cfm
    # NABRE 2:16 "I will allure / I will lead / and speak to" is our 2:14;
    # 2:17c "She shall respond / when she came" our 2:15; 2:18 "On that day
    # / She shall call" our 2:16; 2:21 and 2:22, the three "I will espouse"
    # lines and "and you shall", our 2:19 and 2:20. Our numbering runs two
    # behind through this range.
    #
    # Our 2:17 is correctly outside the selection. The chapter text at
    # https://bible.usccb.org/bible/hosea/2 separates the two statements:
    # NABRE 2:18 is calling God her husband and no longer Baal, which is our
    # 2:16, and NABRE 2:19 is the removal of the names of the Baals, which
    # is our 2:17 and is not cited.
    'nabre|Hosea 2:16, 17c-18, 21-22': {
        'segments': [[2, [14, 15, 16, 19, 20]]],
        'note': 'Hosea 2:16, 17c-18, 21-22 checked verse by verse against '
                'the USCCB readings page for 2026-07-06 and the chapter '
                'text; our numbering runs two behind, and our 2:17 is NABRE '
                '2:19, which the lectionary does not select. Only this '
                'selection is verified.',
    },
    # https://bible.usccb.org/bible/micah/5 and
    # https://thedouayrheims.com/vul/micheas/5
    # NABRE 5:1 Bethlehem is our 5:2; 5:2 the woman giving birth is our 5:3;
    # 5:3 the shepherd who stands and feeds is our 5:4; 5:4a the promise of
    # peace is our 5:5. All four confirmed against our own text: our 5:1 is
    # the siege verse, which the reading does not use. Served as whole
    # verses, so 5:4a is our 5:5 entire.
    'nabre|Micah 5:1-4a': {
        'segments': [[5, [2, 3, 4, 5]]],
        'note': 'Micah 5:1-4a checked verse by verse against the USCCB '
                'chapter text and ours; our numbering runs one ahead through '
                'this range. Only this range is verified.',
    },
    # https://bible.usccb.org/bible/job/42 and
    # https://thedouayrheims.com/odr/job/42
    # NABRE 42:1-3 is our 42:1-3, 42:5-6 our 42:5-6 and 42:12-15 our
    # 42:12-15, all identity. NABRE 42:16 and 42:17 are one verse in ours:
    # our 42:16 carries both the hundred and forty years and the death, "and
    # he died an old man, and full of days", which is why our chapter has
    # sixteen verses where NABRE has seventeen. So the tail of the citation
    # is our 42:16 once, not twice, and the gaps at 4 and 7-11 stand.
    'nabre|Job 42:1-3, 5-6, 12-17': {
        'segments': [[42, [1, 2, 3, 5, 6, 12, 13, 14, 15, 16]]],
        'note': 'Job 42:1-3, 5-6, 12-17 checked verse by verse against the '
                'USCCB chapter text and ours; our 42:16 is NABRE 42:16 and '
                '42:17 together, so it is served once. Only this selection '
                'is verified.',
    },
    # Matthew 5:1-12a. The Vulgate prints the meek at 5:4 and those who
    # mourn at 5:5; the lectionary reads poor in spirit, those who mourn,
    # then the meek. The edition layer already transposes the pair, so this
    # entry adds no mapping: it records that the order was checked, which is
    # what lets a cached gospel in our own order be corrected.
    'nabre|Matthew 5:1-12a': {
        'segments': [[5, [1, 2, 3, 5, 4, 6, 7, 8, 9, 10, 11, 12]]],
        'note': 'Matthew 5:1-12a: the lectionary order is poor in spirit, '
                'those who mourn, then the meek, which is our 5:3, 5:5, 5:4. '
                'The reader is unaffected; it converts nothing.',
    },
}

def guadalupe_judith_selection(raw):
    """Exact lectionary selection, allowing only typographic variants."""
    return bool(re.fullmatch(r'Judith\s+13\s*:\s*18\s*bcde\s*,\s*19\.?', (raw or '').strip(), re.IGNORECASE))


def citation_key(raw):
    """A citation as written, with only the dash and the spacing settled.

    The lectionary prints a cross-chapter span with an em dash, "Sirach
    27:30-28:7", and a table keyed on a hyphen then silently fails to match
    the very citation it was written for. Nothing else about the string is
    touched: the book name, the numbers and the letter suffixes all have to
    agree, because this table is the one place a citation is taken on trust.
    """
    if guadalupe_judith_selection(raw):
        return 'judith 13:18bcde, 19'
    s = (raw or '')
    for dash in ('\u2014', '\u2013', '\u2212'):
        s = s.replace(dash, '-')
    # The letter suffix is printed "11:19A" on one page and "11:19a" on
    # another, which is formatting and not a different passage. Case is
    # settled here; nothing else is.
    return ' '.join(s.split()).lower()


REVIEWED_CITATIONS = {citation_key(k): v
                      for k, v in TABLE.get('reviewed_citations', {}).items()}
REVIEWED_CITATIONS.update(
    {citation_key(k): v for k, v in CHECKED_AGAINST_THE_LECTIONARY.items()})

# Where a modern psalm number lands in our Psalter, and by how much its
# verse numbers shift. Verses do not shift at all except in the four psalms
# our edition joins or splits, where the offsets below were measured from
# the text: modern 10:1 is our 9:22, modern 115:1 is our 113:9 word for
# word, modern 116:10 is our 115:1 and modern 147:12 is our 147:1.
#
# This is for citations written off our own pages, which is what the curated
# Seek passages turned out to be. Of 1,216 whose text can be located in our
# Bible exactly, 1,196 sit at the verse numbers their citation names; the
# twenty that do not are the citations naming a verse past the end of their
# psalm, and these four joins and splits. Converting their verses as though
# they were NABRE's moved 135 of them off the passage they were chosen for.
def seek_psalm(chapter, verse):
    """(our chapter, our verse) for a psalm cited in our own verse numbering."""
    if chapter <= 8:
        return chapter, verse
    if chapter == 9:
        return 9, verse
    if chapter == 10:
        return 9, verse + 21
    if chapter <= 113:
        return chapter - 1, verse
    if chapter == 114:
        return 113, verse
    if chapter == 115:
        return 113, verse + 8
    if chapter == 116:
        return (114, verse) if verse <= 9 else (115, verse - 9)
    if chapter <= 146:
        return chapter - 1, verse
    if chapter == 147:
        return (146, verse) if verse <= 11 else (147, verse - 11)
    return chapter, verse


def to_douay(slug, chapter, verses, convention) -> Resolved:
    notes = []
    if convention == 'douay':
        return Resolved([(chapter, list(verses))], True, ['native numbering, not converted'])
    if convention == 'seek':
        # Citations written off our own pages: the verse numbers are already
        # ours, so nothing is converted but the psalm number.
        if slug == 'psalms' and isinstance(chapter, int):
            out = {}
            for v in verses:
                ch, nv = seek_psalm(chapter, v)
                out.setdefault(ch, []).append(nv)
            notes.append('read at our own verse numbering, psalm number aside')
            return Resolved([(c, out[c]) for c in sorted(out)], True, notes)
        if isinstance(chapter, str):
            raise ValueError(f'{slug} chapter {chapter!r} is NABRE notation but '
                             f'the citation was read as {convention}')
        notes.append('read at our own verse numbering')
        return Resolved([(chapter, list(verses))], True, notes)
    if slug == 'psalms' and isinstance(chapter, int):
        return _psalms(chapter, list(verses), notes, convention)
    if f'{slug} {chapter}' in UNVERIFIED:
        return Resolved([], False, [f'{slug} {chapter} is not verified'])
    try:
        after_convention = _apply_convention(slug, chapter, list(verses), notes, convention)
        out, confirmed = [], True
        for ch, vs in after_convention:
            mapped, ok = _apply_edition(slug, ch, vs, notes, convention)
            out.append((ch, mapped))
            confirmed = confirmed and ok
        return Resolved(out, confirmed, notes)
    except Unverified as e:
        return Resolved([], False, notes + [str(e)])
