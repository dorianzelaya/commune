"""Composition. Parse, establish the convention, map, and report.

Retrieval and display formatting are deliberately NOT here.
"""
from dataclasses import dataclass
from . import citation as _citation
from . import conventions as _conventions
from . import mapping as _mapping
from book_mapper import get_slug


@dataclass
class Resolution:
    slug: str
    segments: list          # [(chapter, [verses])] in Douay numbers
    verified: bool
    convention: str
    notes: list
    alternatives: list      # further Resolutions; never merged into this one


def resolve(raw: str, source: str) -> Resolution:
    cit = _citation.parse(raw)
    conv = _conventions.for_citation(source, raw)
    slug = get_slug(cit.book)

    # A citation checked by hand against the source edition. Used where a
    # whole-chapter rule would claim more than was actually verified:
    # Ecclesiasticus 17 is numbered quite differently from the Greek Sirach,
    # and only the range the lectionary cites has been confirmed.
    reviewed = _mapping.REVIEWED_CITATIONS.get(
        f'{conv.value}|{_mapping.citation_key(raw)}')
    if reviewed:
        return Resolution(slug, [(c, list(v)) for c, v in reviewed['segments']],
                          True, conv.value, [reviewed['note']], [])
    segments, notes, verified = [], [], True
    for seg in cit.segments:
        verses = []
        for a, b in seg.verses:
            if b is None:
                # "to the end of this chapter", from a cross-chapter run. The
                # end has to come from the text; a guessed ceiling asks for
                # verses that do not exist and the whole citation then reads
                # as broken.
                end = _mapping.last_verse(slug, seg.chapter, conv.value)
                if end is None:
                    notes.append(f'no verse count for {slug} {seg.chapter}; '
                                 'cannot tell where the chapter ends')
                    verified = False
                    continue
                b = end
            verses.extend(range(a, b + 1))
        r = _mapping.to_douay(slug, seg.chapter, verses, conv.value)
        notes.extend(r.notes)
        if not r.verified:
            verified = False
        segments.extend(r.segments)
    alts = [resolve(a.raw or raw, source) for a in cit.alternatives]
    return Resolution(slug, segments, verified, conv.value, notes, alts)
