"""Which numbering system a citation arrived in.

Kept apart from parsing and from mapping on purpose. A citation's numbering
is a property of its SOURCE, not of its text, and it cannot be inferred from
whether the verses happen to exist: an incorrect passage usually exists at
the wrong numbers too, which is exactly how Matthew 5:4 went unnoticed.
"""
from enum import Enum


class Convention(str, Enum):
    NABRE = 'nabre'    # USCCB and the daily readings feed
    DOUAY = 'douay'    # our own Bible: reader, saved verses, verse of the day
    SEEK = 'seek'      # the curated Seek citations, hand written


# Default per source. Nothing guesses.
SOURCE_DEFAULT = {
    'daily_readings': Convention.NABRE,
    'seek_curated': Convention.SEEK,
    'bible_reader': Convention.DOUAY,
    'saved_verse': Convention.DOUAY,
    'verse_of_the_day': Convention.DOUAY,
}

# The readings feed is not internally consistent: it carries Joel 4 and
# Malachi 3:23-24 in NABRE numbering and Malachi 4:1-2a in the Vulgate's.
# Overrides are explicit, per citation, and never inferred.
CITATION_OVERRIDES = {
    # A source that is otherwise consistent can still write one citation in
    # the other numbering. These are the ones found in our own data, listed
    # one by one on purpose: the alternative is guessing the convention from
    # whether the verse happens to exist, which silently rewrites a citation
    # whenever a chapter is a verse shorter than expected.
    'Malachi 4:1-2a': Convention.DOUAY,
}


def for_citation(source: str, raw: str) -> Convention:
    if raw in CITATION_OVERRIDES:
        return CITATION_OVERRIDES[raw]
    try:
        return SOURCE_DEFAULT[source]
    except KeyError:
        raise ValueError(
            f'unknown scripture source {source!r}; add it to SOURCE_DEFAULT '
            'rather than letting it default to a convention it may not use')
