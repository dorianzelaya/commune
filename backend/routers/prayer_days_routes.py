"""Append-only account-scoped prayer dates; no journal or prayer contents."""
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session
from auth import get_current_user
from database import get_db
import models

router = APIRouter(prefix="/auth/prayer-days", tags=["prayer-days"])

class PrayerDaysIn(BaseModel):
    account_id: str
    dates: list[str] = Field(min_length=1, max_length=366)

class PrayerDaysOut(BaseModel):
    account_id: str
    dates: list[str]

def canonical_dates(values):
    # Local dates can be one day ahead of UTC; past dates allow offline uploads.
    upper = datetime.now(timezone.utc).date() + timedelta(days=1)
    dates = set()
    for value in values:
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value or parsed < date(2000, 1, 1) or parsed > upper:
                raise ValueError()
        except (ValueError, TypeError):
            raise HTTPException(status_code=422, detail="Invalid prayer date")
        dates.add(value)
    return sorted(dates)

def history(db, user_id):
    rows = db.query(models.PrayerDay.date).filter(
        models.PrayerDay.user_id == user_id
    ).order_by(models.PrayerDay.date).all()
    return {"account_id": str(user_id), "dates": [row[0] for row in rows]}

@router.get("", response_model=PrayerDaysOut)
def read_prayer_days(response: Response, user: models.User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "private, no-store"
    return history(db, user.id)

@router.post("", response_model=PrayerDaysOut)
def add_prayer_days(payload: PrayerDaysIn, response: Response,
                    user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "private, no-store"
    if payload.account_id != str(user.id):
        raise HTTPException(status_code=403, detail="Account mismatch")
    dates = canonical_dates(payload.dates)
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        insert = pg_insert
    elif dialect == "sqlite":
        insert = sqlite_insert
    else:
        raise HTTPException(status_code=503, detail="Unsupported prayer history database")
    # Atomic conflict-ignore; independent devices cannot erase or duplicate dates.
    statement = insert(models.PrayerDay).values([
        {"user_id": user.id, "date": day} for day in dates
    ]).on_conflict_do_nothing(index_elements=["user_id", "date"])
    db.execute(statement)
    db.commit()
    return history(db, user.id)
