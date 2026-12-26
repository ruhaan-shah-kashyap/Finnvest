"""Two public lesson previews. Never grant account progress or expose other lessons."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from .. import models
from ..database import get_db
from ..lesson_content import public_view, questions_of
from .lessons import CheckAnswerIn
from .video_library import VIDEO_DIRECTORY, ADULT_VIDEO_DIRECTORY
from ..media_files import MEDIA_TYPES, find_video

router = APIRouter(prefix='/preview', tags=['preview'])


def preview_lesson(number, db, track="child"):
    if track not in ("child", "adult"): raise HTTPException(404,"Unknown track")
    if number not in (1, 2):
        raise HTTPException(404, 'Only the first two lessons are available as previews')
    lesson = db.query(models.Lesson).filter_by(global_order=number+(100 if track=="adult" else 0)).first()
    if not lesson:
        raise HTTPException(404, 'Preview not found')
    return lesson


@router.get('/{number}')
def lesson(number: int, track: str = "child", db: Session = Depends(get_db)):
    item = preview_lesson(number, db, track)
    video = find_video(ADULT_VIDEO_DIRECTORY if track=="adult" else VIDEO_DIRECTORY, number, 2)
    return {'number': number, 'lesson_id':item.id, 'title': item.title, **({'passing_score': 80} if track == 'adult' else {}), 'content': public_view(item.content),
            'video': f'/preview/{number}/video?track={track}' if video else None}


@router.get('/{number}/video')
def video(number: int, track: str = "child", db: Session = Depends(get_db)):
    preview_lesson(number, db, track)
    candidate = find_video(ADULT_VIDEO_DIRECTORY if track=="adult" else VIDEO_DIRECTORY, number, 2)
    if candidate:
        return FileResponse(candidate, media_type=MEDIA_TYPES[candidate.suffix],
                            headers={"Cache-Control": "no-store"})
    raise HTTPException(404, 'Video not installed')


@router.post('/{number}/check')
def check(number: int, body: CheckAnswerIn, track: str = "child", db: Session = Depends(get_db)):
    item = preview_lesson(number, db, track)
    question = next((q for q in questions_of(item.content) if q['id'] == body.question_id), None)
    if not question:
        raise HTTPException(404, 'Question not found')
    if body.choice >= len(question['choices']):
        raise HTTPException(422, 'Choice out of range')
    return {'correct': body.choice == question['answer'], 'explanation': question.get('explanation', ''), 'correct_answer': question['answer']}
