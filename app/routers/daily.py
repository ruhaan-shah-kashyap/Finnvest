"""Once-per-day learning challenge backed by server state, not browser claims."""
from datetime import date, datetime, time, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, security, bank, badges
from ..database import get_db

router = APIRouter(prefix='/daily', tags=['daily-challenges'])


def challenge_state(db, user):
    today = date.today()
    today_start = datetime.combine(today, time.min)
    next_start = today_start + timedelta(days=1)
    completed_today = db.query(models.LessonProgress).filter(
        models.LessonProgress.user_id == user.id,
        models.LessonProgress.completed_at >= today_start,
        models.LessonProgress.completed_at < next_start,
    ).count()
    claimed = db.query(models.DailyChallenge).filter_by(user_id=user.id, day=today).first()
    return {
        'date': today.isoformat(),
        'title': 'Finish a new lesson',
        'description': 'Pass one lesson for the first time today. Claim your extra XP once per day.',
        'progress': min(completed_today, 1), 'goal': 1,
        'ready': completed_today > 0 and not bool(claimed),
        'claimed': bool(claimed),
        'reward_xp': 15,
    }


@router.get('')
def get_daily(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    return challenge_state(db, user)


@router.post('/claim')
def claim_daily(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    info = challenge_state(db, user)
    if info['claimed']:
        raise HTTPException(409, 'You already claimed this daily reward')
    if not info['ready']:
        raise HTTPException(409, 'Complete a new lesson today to unlock this challenge')
    # DB unique index prevents duplicate claims even after client refresh.
    db.add(models.DailyChallenge(user_id=user.id, day=date.today(), points_awarded=15))
    user.xp += 15
    db.commit()
    return challenge_state(db, user)
