from __future__ import annotations
"""Badge definitions + awarding logic. Call award(db, user, code) from anywhere."""
from sqlalchemy.orm import Session
from . import models

BADGES = [
    ("ten_lessons", "Steady Scholar", "Complete 10 lessons", "book"),
    ("twenty_five", "Halfway There", "Complete 25 lessons", "target"),
    ("forty_lessons", "Almost There", "Complete 40 lessons", "medal"),
    ("first_steps", "First Steps", "Complete your first lesson", "footprints"),
    ("unit_1", "Money Basics Master", "Finish Unit 1", "trophy"),
    ("unit_2", "Banking Pro", "Finish Unit 2", "bank"),
    ("unit_3", "Budget Builder", "Finish Unit 3", "piggy"),
    ("unit_4", "Credit Navigator", "Finish Unit 4", "medal"),
    ("unit_5", "Future Planner", "Finish Unit 5", "trophy"),
    ("course_grad", "Finance Graduate", "Finish all 50 lessons", "graduation"),
    ("streak_3", "On a Roll", "3-day streak", "flame"),
    ("streak_7", "Week Warrior", "7-day streak", "fire"),
    ("perfect", "Perfectionist", "Score 100% on a lesson", "star"),
    ("first_trade", "Market Rookie", "Make your first stock trade", "chart"),
    ("saver", "Saver", "Hold $1,000 in savings", "piggy"),
    ("debt_free", "Debt Free", "Fully repay a loan", "unlock"),
    ("taxpayer", "Tax Pro", "Complete the Taxes Basics lesson", "receipt"),
    ("social", "Squad Goals", "Add your first friend", "users"),
    ("ten_grand", "Ten Grand Club", "Reach $10,000 net worth in the simulator", "crown"),
]


def award(db: Session, user: models.User, code: str) -> models.Badge | None:
    """Returns the badge if newly earned, else None."""
    badge = db.query(models.Badge).filter_by(code=code).first()
    if not badge:
        return None
    exists = db.query(models.UserBadge).filter_by(user_id=user.id, badge_id=badge.id).first()
    if exists:
        return None
    db.add(models.UserBadge(user_id=user.id, badge_id=badge.id))
    db.flush()
    return badge
