from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload
from ..database import get_db
from ..write_guard import lock_user_write
from .. import models, security, badges, bank, config, audience
from ..learning_progress import numbered_lesson_states
from ..lesson_content import public_view, questions_of, grade, ChoiceIndex, validate_answer_submission

router = APIRouter(prefix="/lessons", tags=["lessons"])

UNIT_BADGES = {i: f"unit_{i}" for i in range(1, 6)}


@router.get("/path")
def path(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    """Duolingo-style path: every lesson with state = completed | current | locked."""
    done = {p.lesson_id: p.score for p in db.query(models.LessonProgress).filter_by(user_id=user.id)}
    adult = audience.verified_adult(db,user)
    units = db.query(models.Unit).options(selectinload(models.Unit.lessons)).filter(models.Unit.number > 100 if adult else models.Unit.number < 100).order_by(models.Unit.number).all()
    states = numbered_lesson_states(
        ((lesson.global_order, lesson.id, bool(questions_of(lesson.content))) for unit in units for lesson in unit.lessons),
        done, 101 if adult else 1,
    )
    out = []
    for u in units:
        lessons = []
        for l in sorted(u.lessons, key=lambda item: item.global_order):
            state = states[l.id]
            lessons.append({"id": l.id, "order": l.order, "title": l.title, "icon": l.icon,
                            "xp_reward": l.xp_reward, "state": state,
                            "has_content": bool(questions_of(l.content)),
                            "best_score": done.get(l.id)})
        out.append({"number": u.number % 100, "title": u.title, "description": u.description,
                    "color": u.color, "lessons": lessons,
                    "progress": sum(1 for x in lessons if x["state"] == "completed")})
    return out


@router.get("/{lesson_id}")
def get_lesson(lesson_id: int, user: models.User = Depends(security.current_user),
               db: Session = Depends(get_db)):
    lesson = db.get(models.Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    _assert_unlocked(db, user, lesson)
    return {"id": lesson.id, "title": lesson.title, "icon": lesson.icon,
            "xp_reward": lesson.xp_reward, "passing_score": 80 if lesson.global_order>100 else config.PASS_SCORE,
            "content": public_view(lesson.content)}  # answers never leave the server



@lru_cache(maxsize=1)
def _practice_data():
    location=Path(__file__).resolve().parent.parent / "content" / "practice_sims.json"
    return json.loads(location.read_text(encoding="utf-8"))


@router.get("/{lesson_id}/practice")
def get_practice(lesson_id: int, user: models.User = Depends(security.current_user),
                 db: Session = Depends(get_db)):
    lesson=db.get(models.Lesson, lesson_id)
    if not lesson: raise HTTPException(404, "Lesson not found")
    _assert_unlocked(db, user, lesson)
    if lesson.global_order > 100:
        return {"adult_self_review": False, "simulation": lesson.content.get("practice", "")}
    item=_practice_data().get(str(lesson.global_order))
    if item is None:raise HTTPException(404, "Practice not available")
    return item

class CheckAnswerIn(BaseModel):
    question_id: str = Field(min_length=1, max_length=20)
    choice: ChoiceIndex


@router.post("/{lesson_id}/check")
def check_answer(lesson_id: int, body: CheckAnswerIn,
                 user: models.User = Depends(security.current_user),
                 db: Session = Depends(get_db)):
    """Instant educational feedback for one answer, before final lesson scoring.

    This endpoint makes no progress/reward changes. The existing /complete
    endpoint is still the authority for scoring and XP awards.
    """
    lesson = db.get(models.Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    _assert_unlocked(db, user, lesson)
    question = next((q for q in questions_of(lesson.content)
                     if q["id"] == body.question_id), None)
    if not question:
        raise HTTPException(404, "Question not found")
    if body.choice >= len(question["choices"]):
        raise HTTPException(422, "Choice index out of range")
    correct = body.choice == question["answer"]
    return {"id": question["id"], "correct": correct,
            "explanation": question.get("explanation", ""),
            "correct_answer": question["answer"]}


class CompleteIn(BaseModel):
    # {question_id: chosen choice index}
    answers: dict[str, ChoiceIndex] = Field(default_factory=dict, max_length=20)


@router.post("/{lesson_id}/complete")
def complete(lesson_id: int, body: CompleteIn,
             user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    """Server grades the submitted answers; the client never sends a score."""
    lock_user_write(db, user)
    lesson = db.get(models.Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    _assert_unlocked(db, user, lesson)

    if questions_of(lesson.content):
        try:
            validate_answer_submission(lesson.content, body.answers)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        score, feedback = grade(lesson.content, body.answers)
    else:
        raise HTTPException(409, "This lesson has no content yet")

    passing_score = 80 if lesson.global_order>100 else config.PASS_SCORE
    passed = score >= passing_score
    if not passed:  # no answers revealed on a failed attempt, only which were right
        return {"passed": False, "score": score, "passing_score": passing_score,
                "feedback": [{"id": f["id"], "correct": f["correct"]} for f in feedback]}

    prog = db.query(models.LessonProgress).filter_by(user_id=user.id, lesson_id=lesson_id).first()
    xp_gain = cash_gain = 0
    if prog is None:
        db.add(models.LessonProgress(user_id=user.id, lesson_id=lesson_id, score=score))
        xp_gain = round(lesson.xp_reward * (0.5 + score / 200))  # 50-100% of reward
        cash_gain = xp_gain * config.LESSON_CASH_PER_XP_CENTS
    elif score > prog.score:
        prog.score = score

    today = date.today()
    if user.last_active != today:
        user.streak = user.streak + 1 if user.last_active == today - timedelta(days=1) else 1
        user.last_active = today
    user.xp += xp_gain
    if cash_gain:
        bank.acct(db, user.id, "checking").balance_cents += cash_gain
        bank.log(db, user, "reward", f"Lesson reward: {lesson.title}", cash_gain)

    db.flush()
    new_badges = []

    def grant(code):
        b = badges.award(db, user, code)
        if b:
            new_badges.append({"code": b.code, "name": b.name, "icon": b.icon})

    grant("first_steps")
    completed_count = db.query(models.LessonProgress).filter_by(user_id=user.id).count()
    if completed_count >= 10: grant("ten_lessons")
    if completed_count >= 25: grant("twenty_five")
    if completed_count >= 40: grant("forty_lessons")
    if score == 100: grant("perfect")
    if user.streak >= 3: grant("streak_3")
    if user.streak >= 7: grant("streak_7")
    # Topic and graduation badges are based on the actual five-unit curriculum.
    if lesson.global_order in (33,109):
        grant("taxpayer")
    if lesson.global_order == 50:
        n_total = db.query(models.LessonProgress).filter_by(user_id=user.id).count()
        if n_total == 50:
            grant("course_grad")
    code = UNIT_BADGES.get(lesson.unit.number)
    if code:
        ids = [l.id for l in lesson.unit.lessons]
        n_done = db.query(models.LessonProgress).filter(
            models.LessonProgress.user_id == user.id,
            models.LessonProgress.lesson_id.in_(ids)).count()
        if n_done == len(ids): grant(code)
    db.commit()
    return {"passed": True, "score": score, "xp_gained": xp_gain, "total_xp": user.xp,
            "cash_gained": round(cash_gain / 100, 2), "streak": user.streak,
            "new_badges": new_badges, "feedback": feedback}


def _assert_unlocked(db, user, lesson):
    if not audience.lesson_matches(db,user,lesson):
        raise HTTPException(403,"This lesson belongs to a different learning track")
    if not questions_of(lesson.content):
        raise HTTPException(409,"Lesson teaching material is not supplied yet")
    if db.query(models.LessonProgress).filter_by(user_id=user.id, lesson_id=lesson.id).first():
        return
    first_order = 101 if lesson.global_order > 100 else 1
    earlier = db.query(models.Lesson).filter(
        models.Lesson.global_order >= first_order,
        models.Lesson.global_order <= lesson.global_order,
    ).order_by(models.Lesson.global_order).all()
    done = {p.lesson_id for p in db.query(models.LessonProgress).filter_by(user_id=user.id)}
    states = numbered_lesson_states(
        ((item.global_order, item.id, bool(questions_of(item.content))) for item in earlier),
        done, first_order,
    )
    if states.get(lesson.id) != "current":
        raise HTTPException(403, "Finish the earlier lessons or ask the app owner to restore missing course material.")
