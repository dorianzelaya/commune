"""Decide what, if anything, is wrong with a stored passage.

The curated rows were seeded in two generations and most of them are fine.
The rest fall into three shapes, and only one can be settled without
judgement:

  psalm hybrid     "Psalms 55:23" holding our 54:23. A modern psalm number
                   carrying a Douay verse number, which nobody writes on
                   purpose, so the citation is the casualty of a half-done
                   conversion and the stored verse is the chosen one.

  literal numbers  "Matthew 5:4" holding our 5:4. The citation is an
                   ordinary modern reference and the text was fetched
                   without converting it -- or the reference was copied off
                   a Douay page and the text is right. Both are possible.

  not ours         the stored words are in no edition we hold.

For the second shape the only thing that separates "the text is wrong" from
"the citation is wrong" is which verse the passage was chosen to say, and
that is a question about meaning. So each category is made to describe
itself: the vocabulary is built from the passages in that category that
already hold the right verses, and the two candidates are scored against
it. Where they score close the row is handed back rather than guessed at.
"""
import collections
import re

STOP = set("""the and of to a in that for is be with not his her he she they them
their it as but or from which who shall will unto thou thee thy ye you your i
me my are was were this these all no so then than when where there have had do
did o lord god upon into up out by on at us our him we been also any more man
men thing things said say saith""".split())

# How close the two candidates may score before the row is left to a person.
MARGIN = 0.15

# How much of its vocabulary a stored passage must share with the verse its
# citation names before it counts as that verse in another edition's words
# rather than a different passage. Set from the rows it has to catch: the
# weakest are James 1:5 and 1 Corinthians 1:25 at 0.50, where Challoner has
# "want wisdom" and "the foolishness of God" against our "lack wisdom" and
# "that which is the foolish of God". Short verses score low because there
# is little vocabulary to share, not because the passage differs.
OTHER_EDITION = 0.45


def words(s):
    return [w for w in re.findall(r"[a-z]+", (s or "").lower())
            if w not in STOP and len(w) > 2]


def norm(s):
    return " ".join(re.sub(r"[^\w\s]", " ", (s or "").lower()).split())


def squash(s):
    """Normalised with the spaces taken out.

    Several stored passages run two words together -- "Acovetous man" --
    which is enough to make an exact comparison fail on text that is
    otherwise character for character ours.
    """
    return norm(s).replace(" ", "")


def build_profile(correct_rows):
    """category -> word counts, from the passages already known good."""
    prof = collections.defaultdict(collections.Counter)
    for category, text in correct_rows:
        prof[category].update(words(text))
    return prof


def affinity(profile, category, text):
    prof = profile.get(category)
    ws = set(words(text))
    if not prof or not ws:
        return 0.0
    return sum(prof.get(w, 0) for w in ws) / len(ws)


def shape(slug, cited_chapter, cited_verse, located):
    if not located:
        return "not ours"
    chapter, verses = located
    if isinstance(cited_chapter, int) and chapter == cited_chapter \
            and verses[0] == cited_verse:
        return "literal numbers"
    if slug == "psalms" and isinstance(cited_chapter, int) \
            and chapter == cited_chapter - 1 and verses[0] == cited_verse:
        return "psalm hybrid"
    return "elsewhere"


def overlap(a, b):
    wa, wb = set(words(a)), set(words(b))
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def verdict(profile, category, stored, citation_text, kind, damaged=False):
    """(verdict, reason) for one row. Never silently prefers either side."""
    # The exact match comes first. A row whose stored words already agree
    # with the verses its citation names has nothing left to settle, and a
    # markup defect somewhere in the verse cannot change that. Asking first
    # whether the verse was ever damaged left row 381 stuck in manual review
    # after the repair had landed.
    if stored and squash(stored) == squash(citation_text):
        return "preserve unchanged", "already holds the verses its citation names"
    if damaged:
        return ("manual review",
                "our own Bible text is missing words in this verse while the "
                "stored passage still has them; settle the markup defect first")
    if not citation_text:
        return "manual review", "the citation resolves to no text we hold"
    if not stored:
        return "correct the text", "nothing is stored"
    if kind == "psalm hybrid":
        return ("correct the citation",
                "the citation carries a modern psalm number with a Douay verse "
                "number, which nobody writes on purpose; the stored verse is the "
                "one that was chosen")
    if kind in ("literal numbers", "elsewhere"):
        a_stored = affinity(profile, category, stored)
        a_cited = affinity(profile, category, citation_text)
        hi = max(a_stored, a_cited)
        if not hi or abs(a_stored - a_cited) / hi < MARGIN:
            return ("manual review",
                    f"the two candidates sound equally like {category} "
                    f"({a_stored:.1f} against {a_cited:.1f}), so the choice is "
                    "not mine to make")
        if a_cited > a_stored:
            return ("correct the text",
                    f"the verses the citation names sound more like {category} "
                    f"than the stored words do ({a_cited:.1f} against "
                    f"{a_stored:.1f})")
        return ("correct the citation",
                f"the stored words sound more like {category} than the verses "
                f"the citation names ({a_stored:.1f} against {a_cited:.1f})")
    # Not found anywhere, but is it the right verse in different words? A
    # block of these rows quote the same passages as their citations in
    # Challoner's wording, where our text has the 1582/1610: "the Lord" for
    # "our Lord", "gives" for "giveth", "thoughts" for "cogitations". Those
    # are not wrong scripture and replacing them is a choice about which
    # Douay the Seek section should quote, not a correction.
    if overlap(stored, citation_text) >= OTHER_EDITION:
        return ("correct the text",
                "the right verse in another edition's words: the same passage as "
                "its citation, reading like Challoner where our own text has the "
                "1582/1610 -- \"gives\" for \"giveth\", \"thoughts\" for "
                "\"cogitations\". Commune quotes the 1582/1610 throughout, so "
                "this is normalised to ours. The reference is already right")
    return ("manual review",
            "the stored words are in no edition we hold and are not the verse "
            "the citation names in other words either")
