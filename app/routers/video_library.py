"""Discover lesson videos installed locally by the owner.

Video media stays outside the source ZIP so the project remains portable.
Only recognized, numbered videos 1–50 are displayed.
"""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.orm import Session
from ..database import get_db
from .. import security, models, audience
from .lessons import _assert_unlocked
from ..media_files import EXTENSIONS, MEDIA_TYPES, find_video

router = APIRouter(prefix="/videos", tags=["lesson videos"])
VIDEO_DIRECTORY = Path(__file__).resolve().parents[2] / "lesson_videos"
ADULT_VIDEO_DIRECTORY = VIDEO_DIRECTORY.parent / "adult_lesson_videos"


@router.get("/manifest")
def video_manifest(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    videos = {}
    adult=audience.verified_adult(db,user)
    directory=ADULT_VIDEO_DIRECTORY if adult else VIDEO_DIRECTORY
    for lesson in db.query(models.Lesson).filter(models.Lesson.global_order>100 if adult else models.Lesson.global_order<100):
        lesson_id=lesson.id
        ordinal=lesson.global_order % 100
        candidate = find_video(directory, ordinal, 75 if adult else 50)
        if candidate:
            videos[str(lesson_id)] = {
                "url": f"/videos/media/{lesson_id}",
                "filename": candidate.name,
            }
    return JSONResponse(
        {"videos": videos, "installed": len(videos), "expected": 75 if adult else 50},
        headers={"Cache-Control": "no-store"},
    )


@router.get('/media/{lesson_id}')
def lesson_media(lesson_id: int, user: models.User = Depends(security.current_user),
                 db: Session = Depends(get_db)):
    """Serve each lesson video only to approved, authenticated, unlocked accounts."""
    lesson = db.get(models.Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, 'Lesson not found')
    _assert_unlocked(db, user, lesson)
    adult = lesson.global_order > 100
    candidate = find_video(ADULT_VIDEO_DIRECTORY if adult else VIDEO_DIRECTORY,
                           lesson.global_order % 100, 75 if adult else 50)
    if candidate:
        return FileResponse(candidate, media_type=MEDIA_TYPES[candidate.suffix],
                            headers={'Cache-Control': 'private, no-store'})
    raise HTTPException(404, 'Video not installed')
