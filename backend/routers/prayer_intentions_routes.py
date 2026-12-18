"""Private prayer intentions, scoped to the authenticated account."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import update, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session
from auth import get_current_user
from database import get_db
import models

router = APIRouter(prefix="/auth/prayer-intentions", tags=["prayer-intentions"])

class CreateIntention(BaseModel):
    id: UUID
    text: str = Field(min_length=1, max_length=1000)

class EditIntention(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    answered: bool
    revision: int = Field(ge=0)

def clean(text):
    text = text.strip()
    if not text:
        raise HTTPException(422, "Intention cannot be empty")
    return text

def output(row):
    return {"id": row.id, "text": row.text, "answered": row.answered,
            "revision": row.revision, "created_at": row.created_at.isoformat()}

def scoped(db, user, entry_id):
    return db.query(models.PrayerIntention).filter_by(user_id=user.id, id=str(entry_id))

def private(response):
    response.headers["Cache-Control"] = "private, no-store"

@router.get("")
def list_intentions(response: Response, user: models.User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    private(response)
    rows = db.query(models.PrayerIntention).filter_by(user_id=user.id).order_by(
        models.PrayerIntention.created_at.desc(), models.PrayerIntention.id.desc()).all()
    return {"account_id": str(user.id), "intentions": [output(row) for row in rows]}

@router.post("", status_code=201)
def create_intention(payload: CreateIntention, response: Response,
                     user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    private(response)
    text = clean(payload.text)
    if payload.id.version != 4:
        raise HTTPException(422, "Invalid intention ID")
    dialect = db.get_bind().dialect.name
    insert = {"postgresql": pg_insert, "sqlite": sqlite_insert}.get(dialect)
    if insert is None:
        raise HTTPException(503, "Unsupported database")
    # A retry after a lost response cannot create a second intention.
    db.execute(insert(models.PrayerIntention).values(
        user_id=user.id, id=str(payload.id), text=text, answered=False, revision=0
    ).on_conflict_do_nothing(index_elements=["user_id", "id"]))
    db.commit()
    row = scoped(db, user, payload.id).one()
    return output(row)

@router.put("/{entry_id}")
def edit_intention(entry_id: UUID, payload: EditIntention, response: Response,
                   user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    private(response)
    text = clean(payload.text)
    model = models.PrayerIntention
    result = db.execute(update(model).where(
        model.user_id == user.id, model.id == str(entry_id), model.revision == payload.revision
    ).values(text=text, answered=payload.answered, revision=payload.revision+1))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409 if scoped(db, user, entry_id).first() else 404, "Intention changed or unavailable")
    db.commit()
    return output(scoped(db, user, entry_id).one())

@router.delete("/{entry_id}", status_code=204)
def delete_intention(entry_id: UUID, revision: int, response: Response,
                     user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    private(response)
    model = models.PrayerIntention
    result = db.execute(delete(model).where(
        model.user_id == user.id, model.id == str(entry_id), model.revision == revision))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409 if scoped(db, user, entry_id).first() else 404, "Intention changed or unavailable")
    db.commit()
