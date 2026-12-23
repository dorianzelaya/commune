"""Staged API. Not registered in main.py. Default catalog is closed."""
from datetime import date, datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StrictInt, StrictBool
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session
from auth import get_current_user
from database import get_db
from models import User, PrayerDay
from novena_models import NovenaRun

class AccountEdit(BaseModel):
    account_id: str = Field(min_length=1, max_length=32)

class Start(AccountEdit):
    id: UUID
    catalog_id: str = Field(min_length=1, max_length=64)
    catalog_revision: str = Field(min_length=1, max_length=64)
    date: str

class Completion(AccountEdit):
    date: str
    day: StrictInt = Field(ge=1, le=9)
    revision: StrictInt = Field(ge=0)
    continue_after_gap: StrictBool = False

class Abandon(AccountEdit):
    revision: StrictInt = Field(ge=0)

class Restart(Abandon):
    id: UUID
    date: str

def guard(response, user, account_id=None):
    response.headers["Cache-Control"] = "private, no-store"
    if account_id is not None and account_id != str(user.id):
        raise HTTPException(403, "Account mismatch")

def validate_date(value):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value or abs((parsed - datetime.now(timezone.utc).date()).days) > 1:
            raise ValueError()
        return parsed
    except (ValueError, TypeError):
        raise HTTPException(422, "Invalid novena date")

def validate_id(value):
    if value.version != 4:
        raise HTTPException(422, "Invalid run ID")
    return str(value)

def insert_for(db, table):
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        return sqlite_insert(table)
    if dialect == "postgresql":
        return pg_insert(table)
    raise HTTPException(503, "Unsupported novena database")

def lookup(db, uid, rid):
    return db.get(NovenaRun, (uid, rid), populate_existing=True)

def require_run(db, uid, rid):
    row = lookup(db, uid, rid)
    if row is None:
        raise HTTPException(404, "Run not found")
    return row

def snapshot(row):
    return {"id": row.id, "catalogId": row.catalog_id,
            "catalogRevision": row.catalog_revision, "startDate": row.start_date,
            "completedDates": list(row.completed_dates), "status": row.status,
            "revision": row.revision, "restartedFrom": row.restarted_from}

def fail(db, detail):
    db.rollback()
    raise HTTPException(409, detail)

def matches_start(row, cid, rev, day, predecessor=None):
    return row is not None and (row.catalog_id, row.catalog_revision, row.start_date,
                                row.restarted_from) == (cid, rev, day, predecessor)

def insert_run(db, uid, rid, cid, rev, day, predecessor=None):
    return db.execute(insert_for(db, NovenaRun).values(
        user_id=uid, id=rid, catalog_id=cid, catalog_revision=rev, start_date=day,
        completed_dates=[], status="active", revision=0, restarted_from=predecessor
    ).on_conflict_do_nothing()).rowcount == 1

def compare_and_swap(db, uid, rid, revision, **values):
    return db.execute(update(NovenaRun).where(
        NovenaRun.user_id == uid, NovenaRun.id == rid,
        NovenaRun.status == "active", NovenaRun.revision == revision
    ).values(revision=revision+1, **values).execution_options(synchronize_session=False)).rowcount == 1

def make_router(approved_catalog=()):
    # Explicit server-owned (catalog_id, catalog_revision) pairs only.
    # Never load candidates.json or accept approval from a client.
    approved = frozenset(approved_catalog)
    router = APIRouter(prefix="/auth/novenas", tags=["novenas"])

    def require_approved(cid, rev):
        if (cid, rev) not in approved:
            raise HTTPException(409, "Novena edition unavailable")

    @router.get("")
    def list_runs(response: Response, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
        guard(response, user)
        base = db.query(NovenaRun).filter_by(user_id=user.id)
        active = base.filter_by(status="active").order_by(NovenaRun.created_at.desc(), NovenaRun.id).all()
        recent = base.filter(NovenaRun.status != "active").order_by(
            NovenaRun.created_at.desc(), NovenaRun.id).limit(50).all()
        return {"account_id": str(user.id), "active": [snapshot(x) for x in active],
                "recent": [snapshot(x) for x in recent]}

    @router.post("")
    def start(payload: Start, response: Response, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
        guard(response, user, payload.account_id)
        validate_date(payload.date)
        rid = validate_id(payload.id)
        uid = user.id
        row = lookup(db, uid, rid)
        if matches_start(row, payload.catalog_id, payload.catalog_revision, payload.date):
            return snapshot(row)
        require_approved(payload.catalog_id, payload.catalog_revision)
        if insert_run(db, uid, rid, payload.catalog_id, payload.catalog_revision, payload.date):
            db.commit()
            return snapshot(require_run(db, uid, rid))
        db.rollback()
        row = lookup(db, uid, rid)
        if matches_start(row, payload.catalog_id, payload.catalog_revision, payload.date):
            return snapshot(row)
        fail(db, "Run already exists or novena already active")

    @router.put("/{run_id}/completion")
    def complete(run_id: UUID, payload: Completion, response: Response,
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        guard(response, user, payload.account_id)
        today = validate_date(payload.date)
        uid, rid = user.id, validate_id(run_id)
        row = require_run(db, uid, rid)
        dates = list(row.completed_dates)
        # Idempotent retry, including a stale revision after success.
        if len(dates) >= payload.day and dates[payload.day-1] == payload.date:
            return snapshot(row)
        require_approved(row.catalog_id, row.catalog_revision)
        if row.status != "active" or row.revision != payload.revision or payload.day != len(dates)+1:
            fail(db, "Day not available or revision conflict")
        first = date.fromisoformat(row.start_date)
        previous = date.fromisoformat(dates[-1]) if dates else None
        if today < first or (previous is not None and today <= previous):
            fail(db, "Day not available")
        gap = (today-previous).days-1 if previous is not None else (today-first).days
        if gap > 0 and not payload.continue_after_gap:
            fail(db, "Gap confirmation required")
        dates.append(payload.date)
        if not compare_and_swap(db, uid, rid, payload.revision, completed_dates=dates,
                                status="completed" if len(dates)==9 else "active"):
            db.rollback()
            row = require_run(db, uid, rid)
            if len(row.completed_dates) >= payload.day and row.completed_dates[payload.day-1] == payload.date:
                return snapshot(row)
            fail(db, "Revision conflict")
        # One recorded prayer day per account/date, in the same transaction.
        db.execute(insert_for(db, PrayerDay).values(user_id=uid, date=payload.date)
                   .on_conflict_do_nothing(index_elements=["user_id", "date"]))
        db.commit()
        return snapshot(require_run(db, uid, rid))

    @router.put("/{run_id}/abandon")
    def abandon(run_id: UUID, payload: Abandon, response: Response,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        guard(response, user, payload.account_id)
        uid, rid = user.id, validate_id(run_id)
        row = require_run(db, uid, rid)
        if row.status == "abandoned":
            return snapshot(row)
        if not compare_and_swap(db, uid, rid, payload.revision, status="abandoned"):
            db.rollback()
            row = require_run(db, uid, rid)
            if row.status == "abandoned":
                return snapshot(row)
            fail(db, "Revision conflict or inactive run")
        db.commit()
        return snapshot(require_run(db, uid, rid))

    @router.post("/{run_id}/restart")
    def restart(run_id: UUID, payload: Restart, response: Response,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        guard(response, user, payload.account_id)
        today = validate_date(payload.date)
        uid, rid, new_id = user.id, validate_id(run_id), validate_id(payload.id)
        row = require_run(db, uid, rid)
        cid, rev = row.catalog_id, row.catalog_revision
        if rid == new_id:
            fail(db, "Restart needs a new ID")
        child = lookup(db, uid, new_id)
        if row.status == "abandoned" and matches_start(child, cid, rev, payload.date, rid):
            return {"previous": snapshot(row), "next": snapshot(child)}
        require_approved(cid, rev)
        if today < date.fromisoformat(row.start_date) or (row.completed_dates and
                today < date.fromisoformat(row.completed_dates[-1])):
            fail(db, "Restart date precedes progress")
        if not compare_and_swap(db, uid, rid, payload.revision, status="abandoned"):
            db.rollback()
            row = require_run(db, uid, rid)
            child = lookup(db, uid, new_id)
            if row.status == "abandoned" and matches_start(child, cid, rev, payload.date, rid):
                return {"previous": snapshot(row), "next": snapshot(child)}
            fail(db, "Revision conflict or inactive run")
        if not insert_run(db, uid, new_id, cid, rev, payload.date, rid):
            fail(db, "Restart ID already exists")
        db.commit()
        return {"previous": snapshot(require_run(db, uid, rid)),
                "next": snapshot(require_run(db, uid, new_id))}

    return router
