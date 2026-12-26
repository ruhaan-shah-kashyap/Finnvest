"""Optional, account-scoped lesson notes. Preview notes never leave the browser."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy.orm import Session
from .. import models, security
from ..database import get_db
from ..write_guard import lock_user_write
from .lessons import _assert_unlocked

router = APIRouter(prefix="/notes", tags=["lesson notes"])

class NotesIn(BaseModel):
    text: str = Field(max_length=4000)
    revision: StrictInt = Field(ge=0, le=2_147_483_647)

def _lesson(db, user, lesson_id):
    lesson = db.get(models.Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    _assert_unlocked(db, user, lesson)

def _view(row):
    return {"text": row.text, "revision": row.revision} if row else {"text": "", "revision": 0}

@router.get("/{lesson_id}")
def get_notes(lesson_id: int, user: models.User = Depends(security.current_user),
              db: Session = Depends(get_db)):
    _lesson(db, user, lesson_id)
    return _view(db.get(models.AssessmentNote, (user.id, lesson_id)))

@router.put("/{lesson_id}")
def put_notes(lesson_id: int, body: NotesIn, user: models.User = Depends(security.current_user),
              db: Session = Depends(get_db)):
    lock_user_write(db, user)
    _lesson(db, user, lesson_id)
    row = db.get(models.AssessmentNote, (user.id, lesson_id))
    current = _view(row)
    if body.revision != current["revision"]:
        raise HTTPException(409, "Saved notes changed on another device. Reload the saved version before editing.")
    if current["revision"] >= 2_147_483_647:
        raise HTTPException(409, "Saved note revision limit reached. Contact the app owner.")
    if row is None:
        row = models.AssessmentNote(user_id=user.id, lesson_id=lesson_id, text="", revision=0)
        db.add(row)
    # Empty text clears the content but retains its revision to prevent stale overwrites.
    row.text = body.text
    row.revision += 1
    result = _view(row)
    db.commit()
    return result
