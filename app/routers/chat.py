"""Local Finny coach with private, durable, per-user conversation feedback.

Chat history is read from the database and never trusted from client-submitted
history.  Failed model calls are not stored as fictional assistant answers.
"""
import asyncio
from typing import Literal, Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from ..database import get_db
from .lessons import _assert_unlocked, _practice_data
from .. import audience
from ..finny_context import screen_context
from ..academy_reference import reference_context
from ..conversation_guard import guard
from ..write_guard import lock_user_write
from .. import models, security, chatbot, finny_access

router = APIRouter(prefix='/chat', tags=['Finny AI'])
finny_throttle = security.Throttle(limit=8, window_s=60)


class ChatTurn(BaseModel):
    role: Literal['user', 'assistant']
    content: str = Field(min_length=1, max_length=1800)


class LessonFocus(BaseModel):
    phase: Literal['teaching', 'practice', 'questions', 'review', 'results', 'video']
    index: int = Field(default=0, ge=0, le=100)
    event_index: int = Field(default=0, ge=0, le=100)
    item_index: int = Field(default=0, ge=0, le=100)
    values: dict[str, float] = Field(default_factory=dict, max_length=20)


class AppFocus(BaseModel):
    page: Literal['Learn','Practice','Simulation','Tracker','Friends','Badges','Finny','Profile','Store','Welcome','Preview','Account setup','Insights','Classroom']
    section: str = Field(default='', max_length=100)
    visible: list[Annotated[str, Field(max_length=250)]] = Field(default_factory=list, max_length=35)
    action: str = Field(default='', max_length=160)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=6)  # legacy input ignored
    lesson_id: int | None = Field(default=None, ge=1)
    focus: LessonFocus | None = None
    app_focus: AppFocus | None = None


class AccuracyIn(BaseModel):
    accurate: bool


class ConversationFeedbackIn(BaseModel):
    lesson_id: int | None = Field(default=None, ge=1)
    milestone: int = Field(ge=5, le=100000)
    rating: Literal['great', 'okay', 'needs_work']


def _scope(q, user_id: int, lesson_id: int | None):
    q = q.filter(models.FinnyExchange.user_id == user_id)
    return q.filter(models.FinnyExchange.lesson_id.is_(None)) if lesson_id is None else q.filter(models.FinnyExchange.lesson_id == lesson_id)


def _feedback_scope(q, user_id: int, lesson_id: int | None):
    q = q.filter(models.FinnyConversationFeedback.user_id == user_id)
    return q.filter(models.FinnyConversationFeedback.lesson_id.is_(None)) if lesson_id is None else q.filter(models.FinnyConversationFeedback.lesson_id == lesson_id)


def _authorize_lesson(db: Session, user: models.User, lesson_id: int | None):
    if lesson_id is None:
        return None
    lesson = db.get(models.Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, 'Lesson not found')
    if finny_access.is_trial(db, user):
        allowed=(101,102) if audience.mode(db,user)=="adult" else (1,2)
        if lesson.global_order not in allowed:
            raise HTTPException(403, 'Only the first two lessons are available in your Finny preview.')
    else:
        _assert_unlocked(db, user, lesson)
    return lesson


def _lesson_context(lesson: models.Lesson | None, focus: LessonFocus | None = None) -> str | None:
    if lesson is None:
        return None
    import json
    import math
    content = lesson.content or {}
    sections = content.get('sections', [])
    parts = [f'Lesson: {lesson.title}', str(content.get('intro', ''))]
    parts += [str(sec.get('heading', '')) + ': ' + str(sec.get('body', '')) +
              '\nTakeaway: ' + str(sec.get('takeaway', '')) for sec in sections]
    parts += ['Worked example: ' + str(content.get('example', '')),
              'Practice: ' + str(content.get('practice', '')),
              'Summary: ' + str(content.get('summary', ''))]
    tasks = _practice_data().get(str(lesson.global_order), {}).get('tasks', [])
    parts.append('Simulation topics: ' + '; '.join(t.get('title', '') for t in tasks))
    if focus:
        parts.append('Student is on: ' + focus.phase)
        if focus.phase == 'teaching':
            parts.append('Current card: ' + (sections[focus.index].get('heading', '') if focus.index < len(sections)
                                            else 'Worked example' if focus.index == len(sections) else 'Practice introduction'))
        elif focus.phase == 'practice' and lesson.global_order>100:
            parts.append('Current simulation: ' + content.get('practice',''))
        elif focus.phase == 'practice' and focus.index < len(tasks):
            task = tasks[focus.index]
            # Visible task instructions and controls only; no answer keys.
            visible = {k: task[k] for k in ('title','hint','prompt','model','controls','total','fields','groups','starting') if k in task}
            visible['choices'] = [c.get('label','') for c in task.get('choices', [])]
            if task.get('type') == 'journey' and focus.event_index < len(task.get('events', [])):
                event = task['events'][focus.event_index]
                visible['current_event'] = {k:event[k] for k in ('title','description') if k in event}
                visible['current_event']['choices'] = [{k:c[k] for k in ('label','cash','savings','debt') if k in c} for c in event.get('choices', [])]
            if task.get('type') == 'sort' and focus.item_index < len(task.get('items', [])):
                visible['current_item'] = task['items'][focus.item_index].get('label', '')
            parts.append('Current simulation: ' + json.dumps(visible, ensure_ascii=False))
            allowed = {c['key'] for c in task.get('controls', [])} | {c['name'] for c in task.get('fields', [])}
            values = {k:v for k,v in focus.values.items() if k in allowed and math.isfinite(v) and abs(v) <= 1e12}
            if values:
                parts.append('Student-adjusted fictional inputs (untrusted): ' + json.dumps(values))
        elif focus.phase in ('questions', 'review'):
            qs = content.get('questions', [])
            if focus.index < len(qs):
                parts.append('Current question: ' + qs[focus.index].get('prompt', ''))
            parts.append('Explain the underlying idea and give a similar example; do not choose the quiz answer for the student.')
    return '\n'.join(parts)[:16000]


def _exchange_data(exchange: models.FinnyExchange) -> dict:
    return {'id': exchange.id, 'question': exchange.question, 'reply': exchange.reply,
            'accurate': exchange.accurate, 'created_at': exchange.created_at.isoformat() + 'Z'}


def _app_context(focus: AppFocus | None) -> str:
    if focus is None:
        return ''
    return screen_context(focus.page, focus.section, focus.visible)


@router.get('/allowance')
def allowance(user: models.User = Depends(security.authenticated_user), db: Session = Depends(get_db)):
    return finny_access.allowance(db, user)


@router.get('/status')
async def status(user: models.User = Depends(security.authenticated_user)):
    return await asyncio.to_thread(chatbot.model_status)


@router.get('/history')
def history(lesson_id: int | None = Query(default=None, ge=1),
            user: models.User = Depends(security.authenticated_user), db: Session = Depends(get_db)):
    _authorize_lesson(db, user, lesson_id)
    rows = _scope(db.query(models.FinnyExchange), user.id, lesson_id).order_by(
        models.FinnyExchange.id.desc()).limit(200).all()
    rows.reverse()
    feedback = _feedback_scope(db.query(models.FinnyConversationFeedback), user.id,
                               lesson_id).all()
    return {'allowance': finny_access.allowance(db, user), 'exchanges': [_exchange_data(row) for row in rows],
            'message_count': _scope(db.query(models.FinnyExchange), user.id, lesson_id).count(),
            'conversation_feedback': [{'milestone': f.milestone, 'rating': f.rating} for f in feedback]}


@router.delete('/history')
def clear_history(lesson_id: int | None = Query(default=None, ge=1),
                  user: models.User = Depends(security.authenticated_user), db: Session = Depends(get_db)):
    _authorize_lesson(db, user, lesson_id)
    key = (user.id, lesson_id)
    db.rollback()  # release authorization read before waiting on the local persistence guard
    def remove():
        lock_user_write(db, user)
        _scope(db.query(models.FinnyExchange), key[0], lesson_id).delete(synchronize_session=False)
        _feedback_scope(db.query(models.FinnyConversationFeedback), key[0],
                        lesson_id).delete(synchronize_session=False)
        db.commit()
    guard.clear(key, remove)
    return {'cleared': True}


@router.post('/{response_id}/accuracy')
def accuracy(response_id: int, body: AccuracyIn,
             user: models.User = Depends(security.authenticated_user), db: Session = Depends(get_db)):
    lock_user_write(db, user)
    row = db.query(models.FinnyExchange).filter_by(id=response_id, user_id=user.id).first()
    if not row:
        raise HTTPException(404, 'Finny response not found')
    row.accurate = body.accurate
    db.commit()
    return {'id': row.id, 'accurate': row.accurate}


@router.post('/conversation-feedback')
def rate_conversation(body: ConversationFeedbackIn,
                      user: models.User = Depends(security.authenticated_user),
                      db: Session = Depends(get_db)):
    lock_user_write(db, user)
    _authorize_lesson(db, user, body.lesson_id)
    if body.milestone % 5:
        raise HTTPException(422, 'Conversation feedback is requested every five answers')
    count = _scope(db.query(models.FinnyExchange), user.id, body.lesson_id).count()
    if count < body.milestone:
        raise HTTPException(409, 'Not enough Finny answers for this check-in yet')
    row = _feedback_scope(db.query(models.FinnyConversationFeedback), user.id,
                          body.lesson_id).filter_by(milestone=body.milestone).first()
    if row is None:
        row = models.FinnyConversationFeedback(user_id=user.id, lesson_id=body.lesson_id,
                                               milestone=body.milestone)
        db.add(row)
    row.rating = body.rating
    db.commit()
    return {'milestone': row.milestone, 'rating': row.rating}


@router.post('')
async def chat(body: ChatIn, user: models.User = Depends(security.authenticated_user),
               db: Session = Depends(get_db)):
    lesson = _authorize_lesson(db, user, body.lesson_id)
    if not body.message.strip():
        raise HTTPException(422, 'Enter a question before asking Finny.')
    key = (user.id, body.lesson_id)
    db.rollback()
    with guard.turn(key) as ticket:
        rows = _scope(db.query(models.FinnyExchange), key[0], body.lesson_id).order_by(
            models.FinnyExchange.id.desc()).limit(3).all()
        conversation = []
        for row in reversed(rows):
            conversation.extend([{'role': 'user', 'content': row.question},
                                 {'role': 'assistant', 'content': row.reply[:1800]}])
        finny_throttle.check(str(key[0]))
        finny_throttle.hit(str(key[0]))
        reserved = finny_access.reserve(db, user)
        committed = False
        try:
            context = (('ADULT_FINNY\n' if audience.verified_adult(db,user) else '') +
                       _app_context(body.app_focus) + ('\nLesson: '+lesson.title if lesson else '') +
                       '\n' + (_lesson_context(lesson, body.focus) or '') +
                       reference_context(body.message, assessment=bool(body.focus and body.focus.phase in ('questions','review')))).strip()
            # Do not hold a database read transaction during slow local inference.
            db.rollback()
            response = await asyncio.to_thread(chatbot.generate_reply, body.message, conversation, context)
            reply = response.get('reply', '') if isinstance(response, dict) else ''
            if not isinstance(reply, str) or not reply.strip():
                raise HTTPException(503, 'Finny returned no answer. Please try again.')
            row = models.FinnyExchange(user_id=key[0], lesson_id=body.lesson_id,
                                       question=body.message, reply=reply[:6000])
            result = {}
            def save():
                nonlocal committed
                lock_user_write(db, user)
                db.add(row)
                db.commit()
                committed = True
                db.refresh(row)
                count = _scope(db.query(models.FinnyExchange), key[0], body.lesson_id).count()
                result.update({**response, 'allowance': finny_access.allowance(db, user), 'reply': row.reply,
                               'response_id': row.id, 'message_count': count, 'ask_conversation_feedback': count % 5 == 0})
                # Release any read transaction before another thread clears this scope.
                db.rollback()
            if not guard.persist(ticket, save):
                raise HTTPException(409, 'This conversation was cleared while Finny was responding. Start a new question.')
        except BaseException as exc:
            db.rollback()
            if reserved and not committed:
                finny_access.refund(db, user)
            if isinstance(exc, chatbot.FinnyUnavailable):
                raise HTTPException(503, str(exc)) from exc
            raise
        return result
