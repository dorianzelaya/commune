from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import ScripturePassage, StrugglePrayer, StruggleSaint, StruggleBiblicalFigure
from auth import get_current_user
from services import reading_segments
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
        slug, segments = reading_segments(reference)
        chapter, ranges = segments[0]
        start = ranges[0][0]
        end = ranges[-1][1]
        # 999 is reading_segments' "to the end of the chapter"; as a verse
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

    return {
        "category": category,
        "passages": [
            {
                "reference": pick(p, "reference", lang),
                "text": pick(p, "text", lang),
                # Where it is, resolved from the English citation. The
                # displayed reference is translated, so the client cannot
                # work this out for itself in Spanish.
                **passage_location(p.reference),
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