"""Account-scoped routine and civil-weekday schedules; no reminders or streak side effects."""
from datetime import date, datetime, timedelta, timezone
from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy import update, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session
from auth import get_current_user
from database import get_db
import models

router = APIRouter(prefix="/auth/daily-routine", tags=["daily-routine"])
PRESETS = frozenset(["morning-prayer","evening-prayer","scripture","mass-readings","rosary","divine-mercy","examination","charity","mass","adoration","spiritual-reading","angelus","hours"])
MAX_PRACTICES = 30

class Schedule(BaseModel):
    frequency: Literal["daily", "weekly", "flexible"] = "daily"
    days: list[StrictInt] = Field(default_factory=list, max_length=7)

class Practice(BaseModel):
    id: str = Field(min_length=1, max_length=48)
    label: str | None = Field(default=None, max_length=120)
    schedule: Schedule | None = None

class RoutineEdit(BaseModel):
    account_id: str
    revision: int = Field(ge=0)
    practices: list[Practice] = Field(max_length=MAX_PRACTICES)

class CompletionEdit(BaseModel):
    account_id: str
    practice_id: str = Field(min_length=1, max_length=48)
    completed: bool

def validate_day(value):
    # The UI uses the device's local calendar date. Accept the three
    # possible UTC-adjacent dates, including a request crossing midnight.
    try:
        day = date.fromisoformat(value)
        if day.isoformat() != value or abs((day - datetime.now(timezone.utc).date()).days) > 1:
            raise ValueError()
    except (ValueError, TypeError):
        raise HTTPException(422, "Invalid routine date")
    return value

def canonical_schedule(schedule):
    frequency = schedule.frequency
    days = schedule.days
    if (any(day < 0 or day > 6 for day in days) or len(set(days)) != len(days)
            or (frequency == "weekly" and not days)
            or (frequency != "weekly" and days)):
        raise HTTPException(422, "Invalid practice schedule")
    return {"frequency": frequency, "days": sorted(days)}

def stored_schedule(practice):
    # Legacy rows have no schedule; they were all daily.
    return practice.get("schedule") or {"frequency": "daily", "days": []}

def available_on(practice, day):
    schedule = stored_schedule(practice)
    return schedule["frequency"] != "weekly" or date.fromisoformat(day).weekday() in schedule["days"]

def validate_practices(practices, existing=()):
    previous = {p["id"]: p for p in existing}
    ids, labels, result = set(), set(), []
    for item in practices:
        if item.id in ids:
            raise HTTPException(422, "Duplicate practice")
        ids.add(item.id)
        # Older clients that omit a schedule must not silently reset one.
        schedule = canonical_schedule(item.schedule) if item.schedule is not None else stored_schedule(previous.get(item.id, {}))
        if item.id in PRESETS:
            if item.label is not None:
                raise HTTPException(422, "Preset labels are localized by the app")
            result.append({"id": item.id, "label": None, "schedule": schedule})
            continue
        try:
            if not item.id.startswith("custom-"):
                raise ValueError()
            uid = UUID(item.id[7:])
            if uid.version != 4 or str(uid) != item.id[7:]:
                raise ValueError()
        except ValueError:
            raise HTTPException(422, "Invalid custom practice ID")
        label = (item.label or "").strip()
        if not label or any(ord(c) < 32 for c in label) or label.casefold() in labels:
            raise HTTPException(422, "Invalid or duplicate custom practice")
        labels.add(label.casefold())
        result.append({"id": item.id, "label": label, "schedule": schedule})
    return result

def insert_for(db, model):
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        return pg_insert(model)
    if dialect == "sqlite":
        return sqlite_insert(model)
    raise HTTPException(503, "Unsupported routine database")

def ensure_row(db, uid):
    db.execute(insert_for(db, models.DailyRoutine).values(
        user_id=uid, revision=0, practices=[]
    ).on_conflict_do_nothing(index_elements=["user_id"]))

def snapshot(db, uid, day):
    row = db.get(models.DailyRoutine, uid)
    completed = db.query(models.RoutineCompletion.practice_id).filter_by(
        user_id=uid, date=day
    ).all()
    return {"account_id": str(uid), "date": day, "revision": row.revision if row else 0,
            "schedule_version": 1,
            "practices": [{**p, "schedule": stored_schedule(p)} for p in row.practices] if row else [],
            "completed": sorted(x[0] for x in completed)}

def guard(response, user, account_id=None):
    response.headers["Cache-Control"] = "private, no-store"
    if account_id is not None and account_id != str(user.id):
        raise HTTPException(403, "Account mismatch")

@router.get("")
def read_routine(day: str, response: Response, user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    guard(response, user)
    return snapshot(db, user.id, validate_day(day))

@router.put("")
def edit_routine(day: str, payload: RoutineEdit, response: Response,
                 user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    guard(response, user, payload.account_id)
    day = validate_day(day)
    ensure_row(db, user.id)
    row = db.get(models.DailyRoutine, user.id)
    practices = validate_practices(payload.practices, row.practices)
    # Compare-and-swap protects against stale editors on other devices.
    result = db.execute(update(models.DailyRoutine).where(
        models.DailyRoutine.user_id == user.id,
        models.DailyRoutine.revision == payload.revision
    ).values(practices=practices, revision=payload.revision + 1))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Routine changed on another device")
    db.commit()
    return snapshot(db, user.id, day)

@router.put("/completion")
def edit_completion(day: str, payload: CompletionEdit, response: Response,
                    user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    guard(response, user, payload.account_id)
    day = validate_day(day)
    ensure_row(db, user.id)
    # Acquire the same row's write lock as the editor, including on SQLite.
    # Independent completion changes never replace the entire checklist.
    db.execute(update(models.DailyRoutine).where(
        models.DailyRoutine.user_id == user.id
    ).values(revision=models.DailyRoutine.revision))
    row = db.get(models.DailyRoutine, user.id)
    practice = next((p for p in row.practices if p["id"] == payload.practice_id), None)
    if practice is None:
        db.rollback()
        raise HTTPException(409, "Practice no longer in routine")
    if payload.completed and not available_on(practice, day):
        db.rollback()
        raise HTTPException(409, "Practice is not scheduled for this day")
    if payload.completed:
        db.execute(insert_for(db, models.RoutineCompletion).values(
            user_id=user.id, date=day, practice_id=practice["id"], custom_label=practice["label"]
        ).on_conflict_do_nothing(index_elements=["user_id", "date", "practice_id"]))
    else:
        db.execute(delete(models.RoutineCompletion).where(
            models.RoutineCompletion.user_id == user.id,
            models.RoutineCompletion.date == day,
            models.RoutineCompletion.practice_id == practice["id"]
        ))
    db.commit()
    return snapshot(db, user.id, day)
