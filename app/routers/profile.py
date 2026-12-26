from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, security, audience
from .auth import CARD_DESIGNS

router = APIRouter(prefix="/profile", tags=["profile"])


def level_for(xp: int) -> int:
    return xp // 100 + 1


@router.get("/me")
def me(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    adult=audience.verified_adult(db,user)
    done = db.query(models.LessonProgress).join(models.Lesson).filter(models.LessonProgress.user_id==user.id, models.Lesson.global_order>100 if adult else models.Lesson.global_order<100).count()
    badges = db.query(models.UserBadge).filter_by(user_id=user.id).count()
    return {
        "id": user.id, "username": user.username, "email": None if user.email.endswith("@internal.invalid") else user.email,
        "card_design": user.card_design, "card_name": CARD_DESIGNS[user.card_design],
        "xp": user.xp, "level": level_for(user.xp), "streak": user.streak if user.last_active and user.last_active >= date.today()-timedelta(days=1) else 0,
        "lessons_completed": done, "audience": audience.mode(db,user), "lesson_total": 75 if adult else 50, "badges_earned": badges,
        "joined": user.created_at.isoformat(),
    }


@router.put("/card-design/{design}")
def change_card(design: int, user: models.User = Depends(security.current_user),
                db: Session = Depends(get_db)):
    if design not in CARD_DESIGNS:
        raise HTTPException(400, "design must be 1-4")
    user.card_design = design
    db.commit()
    return {"card_design": design}
