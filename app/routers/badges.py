from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, security

router = APIRouter(prefix="/badges", tags=["badges"])


@router.get("")
def my_badges(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    earned = {ub.badge_id: ub.earned_at for ub in db.query(models.UserBadge).filter_by(user_id=user.id)}
    return [{"code": b.code, "name": b.name, "description": b.description, "icon": b.icon,
             "earned": b.id in earned,
             "earned_at": earned[b.id].isoformat() if b.id in earned else None}
            for b in db.query(models.Badge).all()]
