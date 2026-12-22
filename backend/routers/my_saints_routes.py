"""Account-scoped favorites and personal patrons; approved catalog only."""
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, StrictBool, ValidationError
from sqlalchemy import delete, text, bindparam, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from auth import get_current_user
from database import get_db
from saints_feasts import publication as published
from saints_feasts.calendar import Profile, SUNDAY
from routers.saints_feasts_routes import read_active_release, primary_biographies
import models

router = APIRouter(prefix="/auth/my-saints", tags=["my-saints"])
RecordType = Literal["celebration", "identity"]
Membership = Literal["favorite", "patron"]

class Change(BaseModel):
    account_id: str
    membership: Membership
    selected: StrictBool

def guard(response, user, account_id=None):
    response.headers["Cache-Control"] = "private, no-store"
    if account_id is not None and account_id != str(user.id):
        raise HTTPException(403, "Account mismatch")

def approved_directory(db):
    try:
        release = read_active_release(db)
        if release:
            return release, published.load_directory(db, release)
    except (DBAPIError, ValidationError):
        pass
    raise HTTPException(503, "Approved saints catalog unavailable")

def eligible(directory, kind, record_id):
    if kind == "celebration":
        record = directory.celebrations.get(record_id)
        if (record and record.kind in {"individual_saint", "blessed"}
                and not primary_biographies(record_id, record, directory, "en")):
            return record
    else:
        record = directory.identities.get(record_id)
        # Identity-only records may be saved, but not a group or a second
        # copy of a saint whose approved biography already exists.
        if (record and record.kind in {"saint", "individual_saint", "blessed", "archangel"}
                and not record.roster_status and not record.members
                and record.biography_id not in directory.celebrations):
            return record
    return None

def preference(row):
    if row is None:
        return "none"
    favorite = not row.patron if row.favorite is None else row.favorite
    if favorite and row.patron:
        return "both"
    return "favorite" if favorite else "patron" if row.patron else "none"

def scoped(db, user, kind, record_id):
    return db.query(models.SavedSaint).filter_by(user_id=user.id, record_type=kind, record_id=record_id)

def feast_dates(db, release, profile, lang, ids):
    if not ids:
        return {}
    # One approved-calendar query, rather than a request per favorite.
    query = text("""
        SELECT occurrence ->> 'celebration_id' AS record_id, day
        FROM saints_feasts_publication.calendar_day
        CROSS JOIN LATERAL jsonb_array_elements(payload -> 'occurrences') AS occurrence
        WHERE release_id = :release AND profile = :profile AND lang = :lang
          AND occurrence ->> 'celebration_id' IN :ids
        ORDER BY day
    """).bindparams(bindparam("ids", expanding=True))
    dates = {}
    for key, day in db.execute(query, dict(release=release, profile=profile, lang=lang, ids=ids)):
        dates.setdefault(key, []).append(day)
    today = date.today()
    return {key: next((day for day in days if day >= today), days[-1]).isoformat()
            for key, days in dates.items()}

@router.get("")
def list_saved(response: Response, lang: published.Lang = "en", profile: Profile = SUNDAY,
               user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    guard(response, user)
    rows = db.query(models.SavedSaint).filter_by(user_id=user.id).order_by(
        models.SavedSaint.record_type, models.SavedSaint.record_id).all()
    if not rows:
        return {"account_id": str(user.id), "items": []}
    release, directory = approved_directory(db)
    records = [(row, eligible(directory, row.record_type, row.record_id)) for row in rows]
    try:
        dates = feast_dates(db, release, profile, lang, [row.record_id for row, record in records
                            if record is not None and row.record_type == "celebration"])
    except DBAPIError:
        raise HTTPException(503, "Approved calendar unavailable") from None
    items = []
    for row, record in records:
        state = preference(row)
        if state == "none":
            continue
        item = {"id": row.record_id, "type": row.record_type, "preference": state,
                "available": record is not None}
        if record is not None:
            item["meta"] = published.Meta(release_id=release, lang=lang).model_dump()
            if row.record_type == "celebration":
                item.update(name=record.text.at(lang).name, kind=record.kind,
                            artwork=(record.artwork.at(lang) if record.artwork else published.Placeholder()).model_dump(),
                            feast_date=dates.get(row.record_id))
            else:
                item.update(name=record.names.at(lang), kind=record.kind, artwork=None, feast_date=None)
        items.append(item)
    return {"account_id": str(user.id), "items": items}

@router.get("/{kind}/{record_id}")
def read_saved(kind: RecordType, record_id: published.RecordId, response: Response,
               user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    guard(response, user)
    return {"account_id": str(user.id), "preference": preference(scoped(db, user, kind, record_id).first())}

@router.put("/{kind}/{record_id}")
def change_saved(kind: RecordType, record_id: published.RecordId, payload: Change, response: Response,
                 user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    guard(response, user, payload.account_id)
    model = models.SavedSaint
    if payload.selected:
        _, directory = approved_directory(db)
        if eligible(directory, kind, record_id) is None:
            raise HTTPException(422, "Not an eligible individual saint profile")
    # Atomic per-membership upsert: concurrent changes to different flags
    # do not overwrite one another. Materialize the legacy favorite value
    # before changing a legacy patron flag. Removal does not require the
    # record to remain in the approved catalog.
    insert = {"postgresql": pg_insert, "sqlite": sqlite_insert}.get(db.get_bind().dialect.name)
    if insert is None:
        raise HTTPException(503, "Unsupported database")
    changes = {payload.membership: payload.selected}
    if payload.membership == "patron":
        changes["favorite"] = func.coalesce(model.favorite, ~model.patron)
    db.execute(insert(model).values(
        user_id=user.id, record_type=kind, record_id=record_id,
        favorite=payload.selected if payload.membership == "favorite" else False,
        patron=payload.selected if payload.membership == "patron" else False
    ).on_conflict_do_update(
        index_elements=["user_id", "record_type", "record_id"], set_=changes))
    db.execute(delete(model).where(
        model.user_id == user.id, model.record_type == kind, model.record_id == record_id,
        model.favorite.is_(False), model.patron.is_(False)))
    db.commit()
    return {"account_id": str(user.id), "preference": preference(scoped(db, user, kind, record_id).first())}
