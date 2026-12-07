from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import ScripturePassage, StrugglePrayer, StruggleSaint, StruggleBiblicalFigure
from auth import get_current_user
from services import (resolved_segments, verified_scripture_flags,
                      spanish_scripture)
import models
import random

router = APIRouter(prefix="/struggle", tags=["struggle"])

CRISIS_CATEGORIES = {"Despair"}

CRISIS_NOTE = (
    "If you are in crisis or experiencing thoughts of self-harm, "
    "please reach out to the 988 Suicide and Crisis Lifeline by calling or texting 988. "
    "You may also speak with a priest or trusted person in your life."
)


def passage_location(reference: str) -> dict:
    """Where a curated passage sits in our own Bible.

    Not the stored columns. `book` holds the citation as written — a
    modern book name like "1 Kings", which is 3 Kings in the Douay — and
    `chapter` holds NAB psalm numbering while the text is Vulgate. This
    resolves the citation exactly the way the text was fetched in the
    first place, so the client gets a slug and numbers it can navigate
    to. Returns nulls rather than raising: an unresolvable citation
    should cost the passage its link, not the whole response.
    """
    try:
        slug, segments = resolved_segments(reference, "seek_curated")
        chapter, ranges = segments[0]
        start = ranges[0][0]
        end = ranges[-1][1]
        # 999 is the previous parser's "to the end of the chapter"; as a verse
        # number it would be a nonsense highlight.
        if end >= 999:
            end = start
        return {
            "book_slug": slug,
            "chapter": chapter,
            "verse_start": start,
            "verse_end": end,
        }
    except Exception as e:
        print(f"[struggle] could not locate {reference!r}: "
              f"{type(e).__name__}: {e}", flush=True)
        return {"book_slug": None, "chapter": None,
                "verse_start": None, "verse_end": None}


def pick(row, field, lang):
    """The translated field when there is one, otherwise the English.

    Per FIELD rather than per row, so a saint whose name is the same in
    both languages can carry a translated description without having to
    duplicate the name, and a half-translated row never renders blank.
    """
    if lang and lang != "en":
        value = getattr(row, f"{field}_{lang}", None)
        if value:
            return value
    return getattr(row, field)


@router.post("/search")
def search_struggle(
    payload: dict,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    category = payload.get("category", "").strip()
    lang = (payload.get("lang") or "en").strip().lower()
    if not category:
        raise HTTPException(status_code=400, detail="Category is required")

    passages = db.query(ScripturePassage).filter(
        ScripturePassage.category == category
    ).all()

    if not passages:
        raise HTTPException(status_code=404, detail=f"No passages found for: {category}")

    # Return the whole pool pre-shuffled so the frontend can cycle through
    # every verse without a second round trip.
    shuffled_passages = random.sample(passages, len(passages))

    prayer = db.query(StrugglePrayer).filter(
        StrugglePrayer.category == category
    ).first()

    saint = db.query(StruggleSaint).filter(
        StruggleSaint.category == category
    ).first()

    figure = db.query(StruggleBiblicalFigure).filter(
        StruggleBiblicalFigure.category == category
    ).first()

    # The Spanish Scripture text, decided once per passage by the same
    # function the Bible reader and the Daily Readings use.
    #
    # `pick` would have fallen back to the English column whenever text_es
    # was empty, which is an English sentence under a Spanish heading and
    # reads as though the Spanish Bible says it. Scripture does not fall
    # back. The saint, prayer and figure blurbs still do, because those are
    # our own prose awaiting translation rather than a claim about what a
    # printed Bible contains.
    es_text = {}
    if lang == "es":
        for p in shuffled_passages:
            got, _cacheable = spanish_scripture(
                db, p.reference, "seek_curated", p.text_es, surface='seek')
            es_text[p.id] = got

    # One query for the whole pool: is each passage's mapping confirmed AND
    # are the stored words the ones that mapping points at.
    #
    # Only the English can be checked. A Spanish passage is checked against
    # its native source verses by migrations/spanish_seek_report.py at
    # migration time, not per request, so the flag here says truly that it
    # has not been verified on this path.
    if lang == "es":
        verified = {}
    else:
        verified = verified_scripture_flags(db, [
            (p.id, p.reference, "seek_curated", p.text)
            for p in shuffled_passages
        ])

    return {
        "category": category,
        "passages": [
            {
                "reference": pick(p, "reference", lang),
                "text": es_text[p.id] if lang == "es" else p.text,
                # Where it is, resolved from the English citation. The
                # displayed reference is translated, so the client cannot
                # work this out for itself in Spanish.
                **passage_location(p.reference),
                # False when the mapping could not be confirmed, when our
                # text is missing a verse the citation asks for, or when
                # the stored words are not the ones the mapping points at.
                # The passage is still served; it is just not something to
                # present as checked.
                "scripture_verified": verified.get(p.id, False),
            }
            for p in shuffled_passages
        ],
        "saint": {
            "name": pick(saint, "saint_name", lang),
            "description": pick(saint, "description", lang),
        } if saint else None,
        "figure": {
            "name": pick(figure, "figure_name", lang),
            "description": pick(figure, "description", lang),
            "book_slug": figure.book_slug,
            "chapter": figure.chapter,
        } if figure else None,
        "prayer": {
            "name": pick(prayer, "prayer_name", lang),
            "attribution": pick(prayer, "attribution", lang),
            "text": pick(prayer, "text", lang),
        } if prayer else None,
        "crisis_note": CRISIS_NOTE if category in CRISIS_CATEGORIES else None,
    }