"""Regression tests for citation resolution.

Every case here is one that was wrong in production, or one that a plausible
change would break. The cases are written as (citation, source, expected
Douay segments) so a failure names the passage rather than a table index.

Run: python -m pytest backend/tests/test_scripture_resolver.py -q
"""
import pytest

from scripture import citation as C
from scripture.conventions import Convention, for_citation
from scripture.resolver import resolve


def douay(ref, source='daily_readings'):
    r = resolve(ref, source)
    assert r.verified, f'{ref} came back unverified: {r.notes}'
    return [(ch, list(vs)) for ch, vs in r.segments]


def chapter_lengths():
    """Last verse of every chapter in our own text, from the verse map."""
    import json
    import os
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, 'scripture', 'verse_map.json')) as fh:
        return json.load(fh)['chapter_lengths']


# --------------------------------------------------------------------------
# Syntax. None of these touch an edition; they are about reading the string.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('raw, chapters, first, last', [
    ('Matthew 5:4', [5], 4, 4),
    ('Mark 9:14-29', [9], 14, 29),
    ('Psalm 23:1-3a, 3b-4, 5, 6', [23], 1, 6),
    # a trailing full stop, which the readings feed adds inconsistently
    ('Psalm 25:4-5, 6-7, 8-9.', [25], 4, 9),
    # capitals and a space before a half-verse suffix
    ('Psalm 71:8-9, 14-15AB, 16-17, 22', [71], 8, 22),
    ('Sirach 51:12 cd-20', [51], 12, 20),
    ('Psalm 146:1B-2, 3-4, 5-6ab', [146], 1, 6),
    # hyphens where the feed meant commas, and a missing hyphen
    ('Psalm 85:9-10-11-12, 13-14', [85], 9, 14),
    ('Psalm 23: 1-3a, 3b4, 5, 6', [23], 1, 6),
    # a one-chapter book cited by verse alone
    ('Jude 17, 20b-25', [1], 17, 25),
    ('Philemon 9-10, 12-17', [1], 9, 17),
    ('2 John 4-9', [1], 4, 9),
])
def test_parses(raw, chapters, first, last):
    cit = C.parse(raw)
    assert [s.chapter for s in cit.segments] == chapters
    assert cit.segments[0].verses[0][0] == first
    assert (cit.segments[-1].verses[-1][1] or first) == last


def test_cross_chapter_run_stops_at_the_chapter_end():
    """The first half of the run goes to the end of its chapter, no further.

    This was the single biggest source of broken readings: the parser had no
    chapter length so it enumerated 400 verses and the passage came back
    empty. Genesis 1 ends at 31.
    """
    assert douay('Genesis 1:1—2:2') == [(1, list(range(1, 32))), (2, [1, 2])]
    assert douay('Exodus 14:15—15:1')[0][1][-1] == 31


def test_tokens_after_a_cross_chapter_run_belong_to_the_new_chapter():
    segs = dict(douay('Matthew 9:35—10:1, 5a, 6-8'))
    assert 1 in segs[10] and 5 in segs[10] and 8 in segs[10]
    assert 5 not in segs[9]


def test_alternative_readings_are_kept_apart():
    r = resolve('Matthew 4:12-23 or 4:12-17', 'daily_readings')
    assert r.alternatives, 'the short form was dropped'
    long_form = {v for _, vs in r.segments for v in vs}
    short_form = {v for _, vs in r.alternatives[0].segments for v in vs}
    assert 23 in long_form and 23 not in short_form


def test_a_partial_verse_suffix_never_changes_which_verse_is_selected():
    assert douay('Malachi 3:19-20a') == douay('Malachi 3:19-20')


# --------------------------------------------------------------------------
# Convention. Which numbering a citation arrived in is a fact about its
# source and is never guessed from whether the verses happen to exist.
# --------------------------------------------------------------------------

def test_an_unknown_source_is_refused_rather_than_defaulted():
    with pytest.raises(ValueError):
        for_citation('some_new_feed', 'John 3:16')


def test_citation_level_override_beats_the_source_default():
    assert for_citation('daily_readings', 'Malachi 4:1-2a') is Convention.DOUAY


def test_our_own_numbering_is_not_converted():
    r = resolve('Psalm 50:3', 'bible_reader')
    assert r.segments == [(50, [3])]


# --------------------------------------------------------------------------
# The Psalter. Two tables, because modern editions disagree with each other:
# NABRE and the lectionary number the Hebrew superscription as a verse, the
# King James tradition does not.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('ref, expected', [
    # the psalm number moves, the verse number does not: both NABRE and our
    # text count the title
    ('Psalm 55:22-23', [(54, [22, 23])]),
    ('Psalm 51:3-4', [(50, [3, 4])]),
    ('Psalm 23:1-3', [(22, [1, 2, 3])]),
    # verses that exist only once the title is counted, so they prove the
    # feed is not in King James numbering
    ('Psalm 52:10, 11', [(51, [10, 11])]),
    ('Psalm 18:31, 47 and 50, 51', [(17, [31, 47, 50, 51])]),
])
def test_lectionary_psalms(ref, expected):
    assert douay(ref) == expected


@pytest.mark.parametrize('ref, expected', [
    # Seek's citations were written off our own pages: the verse numbers are
    # already ours and only the psalm number is modern. Established from the
    # passages themselves. Of 1,216 whose text can be located in our Bible
    # exactly, 1,204 sit at the verse numbers their citation names, and the
    # twelve that do not are citations reaching past the end of their psalm.
    # Converting the verses as well moved 135 of them off their passage.
    ('Psalm 51:1-2', [(50, [1, 2])]),
    ('Psalm 23:1-3', [(22, [1, 2, 3])]),
    ('Psalm 55:22', [(54, [22])]),
    ('Psalm 34:18', [(33, [18])]),
    ('Psalm 73:23-25', [(72, [23, 24, 25])]),
])
def test_seek_psalms(ref, expected):
    assert douay(ref, 'seek_curated') == expected


@pytest.mark.parametrize('ref, expected', [
    # The four psalms our edition joins or splits, where the verse number
    # does move. Each offset was measured from the text: our 9:22 is modern
    # 10:1, and our 113:9 is modern 115:1 word for word.
    ('Psalm 10:1', [(9, [22])]),
    ('Psalm 115:1', [(113, [9])]),
    ('Psalm 116:15-16', [(115, [6, 7])]),
    ('Psalm 147:3-4', [(146, [3, 4])]),
])
def test_seek_psalms_our_edition_joins_or_splits(ref, expected):
    assert douay(ref, 'seek_curated') == expected


def test_the_two_sources_are_numbered_differently():
    """A lectionary citation is converted; a Seek citation is not.

    The lectionary writes NABRE numbering, where the Miserere opens at
    51:3. Seek writes ours, where it opens at 51:1.
    """
    assert douay('Psalm 51:3', 'daily_readings') == [(50, [3])]
    assert douay('Psalm 51:1', 'seek_curated') == [(50, [1])]





def test_a_seek_citation_past_the_end_of_our_psalm():
    """Psalm 111 ends at 10 here, so 111:10-11 reaches past our text.

    The resolver maps it; the migration that corrects these citations is
    what notices, because our own text is the authority on how far a psalm
    goes.
    """
    assert douay('Psalm 111:10-11', 'seek_curated') == [(110, [10, 11])]
    assert chapter_lengths()['psalms']['110'] == 10


# --------------------------------------------------------------------------
# Chapter divisions NABRE does not share with us.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('ref, expected', [
    ('Joel 4:12-13', [(3, [12, 13])]),
    ('Malachi 3:23-24', [(4, [5, 6])]),
    ('Zechariah 2:14-17', [(2, [10, 11, 12, 13])]),
    ('Isaiah 8:23', [(9, [1])]),
    ('Isaiah 9:1-3', [(9, [2, 3, 4])]),
    ('Genesis 32:23', [(32, [22])]),
    ('Genesis 32:1', [(31, [55])]),
])
def test_nabre_chapter_divisions(ref, expected):
    assert douay(ref) == expected


def test_those_rules_are_nabre_s_and_do_not_apply_to_other_sources():
    """Isaiah 9:6 is the child who is born in ordinary English numbering.

    NABRE numbers that verse 9:5, so applying NABRE's rule to a hand written
    citation moved the passage off the verse it was chosen for.
    """
    assert douay('Isaiah 9:6', 'seek_curated') == [(9, [6])]


def test_esther_letter_chapters():
    assert douay('Esther C:12') == [(14, [1])]


def test_a_letter_chapter_from_a_non_nabre_source_is_an_error():
    with pytest.raises(ValueError):
        resolve('Esther C:12', 'seek_curated')


def test_daniel_additions_keep_their_numbering():
    assert douay('Daniel 3:52-56') == [(3, [52, 53, 54, 55, 56])]


# --------------------------------------------------------------------------
# Refusing rather than guessing.
# --------------------------------------------------------------------------

def test_an_unverified_chapter_is_never_mapped_automatically():
    r = resolve('Tobit 2:9-14', 'daily_readings')
    assert not r.verified
    assert not r.segments, 'an unverified chapter must not return a passage'


def test_a_kjv_derived_verse_division_is_not_applied_to_a_lectionary_citation():
    """The King James gives 2 Corinthians 13 fourteen verses; we give it 13.

    Our table was derived against the King James because it is the only
    complete modern text available offline. Applying its division here
    dropped the last verse of the reading, so the chapter falls back to our
    own numbering and says so.
    """
    r = resolve('2 Corinthians 13:11-13', 'daily_readings')
    assert (13, [11, 12, 13]) in [(c, list(v)) for c, v in r.segments]
    assert any('King James' in n for n in r.notes)


# --------------------------------------------------------------------------
# The passages that were wrong in production, by name.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('ref, source, expected', [
    # the Beatitude that was one verse off
    # A Seek citation is read at our own numbering, so these are identity.
    # They were being converted, which moved them off the verses they had
    # been chosen for: Sadness got the meek instead of those who mourn.
    ('Matthew 5:4', 'seek_curated', [(5, [4])]),
    ('Matthew 5:22', 'seek_curated', [(5, [22])]),
    ('Matthew 5:23-24', 'seek_curated', [(5, [23, 24])]),
    ('Mark 9:24', 'seek_curated', [(9, [24])]),
    ('Sirach 37:29-31', 'seek_curated', [(37, [29, 30, 31])]),
    # Ecclesiastes, where the chapter divisions differ
    ('Ecclesiastes 3:1-8', 'seek_curated', [(3, [1, 2, 3, 4, 5, 6, 7, 8])]),
])
def test_passages_that_were_wrong(ref, source, expected):
    assert douay(ref, source) == expected


# --------------------------------------------------------------------------
# verified must mean verified. Both of these reported True while handing
# back a passage the derivation does not actually support.
# --------------------------------------------------------------------------

def test_an_incomplete_lectionary_psalm_is_not_verified():
    """A lectionary citation naming a verse no edition has is not verified.

    Reporting it verified would show a short reading with nothing to
    indicate it had been cut.
    """
    r = resolve('Psalm 52:14', 'daily_readings')
    assert not r.verified
    assert any('no such verse' in n for n in r.notes)


def test_the_kjv_fallback_is_not_verified():
    """Falling back to our own numbering is a fallback, not a confirmation."""
    r = resolve('2 Corinthians 13:11-13', 'daily_readings')
    assert not r.verified
    assert (13, [11, 12, 13]) in [(c, list(v)) for c, v in r.segments]
    assert any('unconfirmed' in n for n in r.notes)


def test_a_chapter_with_no_edition_entry_stays_verified():
    """The guard must not drag down chapters that were genuinely verified."""
    assert resolve('John 3:16', 'daily_readings').verified
    assert resolve('Matthew 5:4', 'seek_curated').verified


def test_the_corrected_seek_citations_now_verify():
    for ref in ('Psalm 111:10', 'Psalm 4:8', 'Psalm 29:11', 'Psalm 33:20-22',
                'Psalm 42:11', 'Psalm 43:5', 'Psalm 27:13-14', 'Psalm 73:28',
                'Psalm 90:17'):
        r = resolve(ref, 'seek_curated')
        assert r.verified, f'{ref}: {r.notes}'


def test_sirach_17_uses_the_reviewed_correspondence():
    """Our Ecclesiasticus 17 is numbered well away from the Greek Sirach.

    NABRE 17:24 is the penitent's way back, which this edition numbers
    17:20. Read as identity the reading started four verses late.
    """
    assert douay('Sirach 17:20-24') == [(17, [17, 18, 19, 20])]


def test_psalm_62_is_read_at_its_own_numbering():
    """The lectionary numbers the title, so 62:6-7 is our 61:6-7.

    Worth pinning because this psalm repeats itself: verses 2-3 and 6-7 are
    nearly the same couplet, so a text comparison will happily argue for the
    wrong one.
    """
    assert douay('Psalm 62:6-7, 9') == [(61, [6, 7, 9])]
    assert douay('Psalm 62:2-3, 6-7, 9') == [(61, [2, 3, 6, 7, 9])]


def test_a_reordering_inside_a_chapter_applies_only_to_the_lectionary():
    """Matthew 5 has the same 48 verses in both, in a different order.

    The Vulgate puts the meek before those who mourn, so the Beatitude the
    lectionary cites as 5:4 is printed here at 5:5. Both editions agree on
    how many verses the chapter has, which is what says the difference is
    order rather than one edition having a verse the other lacks, so the
    mapping holds whichever modern numbering the citation came in.
    """
    assert douay('Matthew 5:4') == [(5, [5])]
    assert resolve('Matthew 5:4', 'daily_readings').verified
    # but a Seek citation of the same string is already in our numbering
    assert douay('Matthew 5:4', 'seek_curated') == [(5, [4])]


# --------------------------------------------------------------------------
# Chapters checked against the source edition by hand, pinned so a later
# change to the derivation cannot quietly move them.
# --------------------------------------------------------------------------

@pytest.mark.parametrize('ref, expected, why', [
    # Verified against USCCB: NABRE Sirach 35:1 is "To keep the law is to
    # make many offerings" and 35:12 "Give to the Most High as he has given
    # to you", which our text numbers the same way. The King James
    # Apocrypha numbers this chapter differently from both, so it cannot
    # settle the deuterocanon and a shift measured against it means nothing
    # here.
    ('Sirach 35:1', [(35, [1])], 'our 35:1 is NABRE 35:1'),
    ('Sirach 35:12', [(35, [12])], 'our 35:12 is NABRE 35:12'),
])
def test_deuterocanon_chapters_checked_by_hand(ref, expected, why):
    from scripture.resolver import resolve
    r = resolve(ref, 'daily_readings')
    assert [(c, list(v)) for c, v in r.segments] == expected, why


@pytest.mark.parametrize('ref, expected', [
    # Isolated one-verse "reorderings" the alignment invented from repeated
    # wording. Each was checked against the text and each is identity. Our
    # Luke 13:18 asks what the kingdom of God is like, and so does modern
    # 13:18; the aligner had matched it to our 13:20, which asks again.
    ('Luke 13:18-21', [(13, [18, 19, 20, 21])]),
    ('Matthew 16:13-19', [(16, [13, 14, 15, 16, 17, 18, 19])]),
    ('Mark 7:14-23', [(7, list(range(14, 24)))]),
])
def test_isolated_crossings_were_removed(ref, expected):
    assert douay(ref) == expected


def test_a_real_reordering_survives():
    """Matthew 5 is a run of 24, not a stray pair, and it stays."""
    assert douay('Matthew 5:17-19') == [(5, [18, 19, 20])]
    # modern 3:31 is our 3:30, and modern 3:32 is split across our 3:31-32
    assert douay('Mark 3:31-35') == [(3, [30, 31, 32, 33, 34, 35])]


@pytest.mark.parametrize('written, corrected', [
    ('Psalm 111:10-11', 'Psalm 111:10'),
    ('Psalm 29:11-12', 'Psalm 29:11'),
    ('Psalm 33:20-23', 'Psalm 33:20-22'),
    ('Psalm 43:5-6', 'Psalm 43:5'),
    ('Psalm 27:13-15', 'Psalm 27:13-14'),
    ('Psalm 27:14-15', 'Psalm 27:14'),
    ('Psalm 73:28-29', 'Psalm 73:28'),
    ('Psalm 90:17-18', 'Psalm 90:17'),
    ('Isaiah 40:31-32', 'Isaiah 40:31'),
])
def test_correcting_a_citation_does_not_move_the_passage(written, corrected):
    """Shortening these changes the citation, never the Scripture.

    Each named a verse past the end of its psalm, so that verse never
    resolved to anything: the passage served before and after is the same.
    Worth pinning, because Psalm 4 and Psalm 42 do have that verse in NABRE
    numbering, and if these had been written that way the correction would
    be silently dropping a verse instead of removing one that was never
    there.
    """
    lengths = chapter_lengths()

    def held(r):
        out = []
        for ch, vs in r.segments:
            last = lengths.get(r.slug, {}).get(str(ch))
            out += [(ch, v) for v in vs if last is None or v <= int(last)]
        return out

    before = resolve(written, 'seek_curated')
    after = resolve(corrected, 'seek_curated')
    assert held(before) == held(after), \
        'the verse we do not have was never served, before or after'
    assert len(held(before)) < sum(len(v) for _, v in before.segments), \
        'this citation should be reaching past the end of our text'


@pytest.mark.parametrize(('reference', 'shared'), [
    ('Matthew 5:13', [13, 14]),
    ('Matthew 5:14-16', [15, 16, 17]),
    ('Matthew 5:17', [18]),
    ('Matthew 5:33', [34]),
    ('Matthew 5:34-35', [35]),
    ('Matthew 5:35', [35]),
    ('Matthew 5:36', [36]),
    ('Matthew 5:1-48', [1, 2, 3, 5, 4, *range(6, 49)]),
])
def test_matthew_5_modern_boundaries(reference, shared):
    assert douay(reference) == [(5, shared)]


@pytest.mark.parametrize('source', ['bible_reader', 'saved_verse', 'seek_curated'])
def test_matthew_5_shared_addresses_stay_stable(source):
    assert douay('Matthew 5:14-16', source) == [(5, [14, 15, 16])]


@pytest.mark.parametrize('reference', ['Judith 13:18bcde, 19', 'Judith 13:18BCDE,19', 'Judith 13:18 bcde, 19.'])
def test_guadalupe_judith_matches_verified_douay_addresses(reference):
    assert douay(reference) == [(13, [23, 24, 25])]
    assert douay(reference, 'bible_reader') == [(13, [18, 19])]


def test_other_judith_selections_do_not_inherit_the_guadalupe_review():
    assert not resolve('Judith 13:17-20', 'daily_readings').verified
