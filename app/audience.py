"""Separate course tracks; verified consent always overrides an unsafe choice."""
from . import models
ADULT_OFFSET = 100

def mode(db, user):
    choice = db.get(models.AccountAudience, user.id)
    consent = db.get(models.UserConsent, user.id)
    if consent and consent.age_group != 'adult':
        return 'child'
    return choice.audience if choice else 'child'

def verified_adult(db,user):
    c=db.get(models.UserConsent,user.id)
    return bool(c and c.age_group=='adult' and mode(db,user)=='adult')

def set_mode(db,user,audience):
    choice=db.get(models.AccountAudience,user.id)
    if choice: choice.audience=audience
    else: db.add(models.AccountAudience(user_id=user.id,audience=audience))

def lesson_matches(db,user,lesson):
    return (lesson.global_order>ADULT_OFFSET)==verified_adult(db,user)
