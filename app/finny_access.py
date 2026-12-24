"""The ten-answer Finny preview is separate from full account access."""
from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from . import models

LIMIT = 10
LOCK_MESSAGE = 'Get parent approval to continue chatting with Finny. If you are old enough, finish account setup to continue.'


def is_trial(db, user):
    consent = db.get(models.UserConsent, user.id)
    return consent is None or (consent.age_group == 'under13' and consent.guardian_status != 'approved')


def allowance(db, user):
    trial = is_trial(db, user)
    row = db.get(models.FinnyTrialUsage, user.id)
    return {'trial': trial, 'remaining': max(0, LIMIT - (row.used if row else 0)) if trial else None,
            'limit': LIMIT if trial else None, 'lock_message': LOCK_MESSAGE}


def reserve(db, user):
    if db.get(models.UserConsent, user.id) is None and db.get(models.AccountAudience, user.id) is None:
        raise HTTPException(403, "Select Child or Adult before chatting with Finny.")
    if not is_trial(db, user):
        return False
    if db.get(models.FinnyTrialUsage, user.id) is None:
        try:
            with db.begin_nested():
                db.add(models.FinnyTrialUsage(user_id=user.id, used=0))
                db.flush()
        except IntegrityError:
            pass  # Another request created the counter first.
    result = db.execute(update(models.FinnyTrialUsage).where(
        models.FinnyTrialUsage.user_id == user.id, models.FinnyTrialUsage.used < LIMIT
    ).values(used=models.FinnyTrialUsage.used + 1).execution_options(synchronize_session=False))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(403, LOCK_MESSAGE)
    db.commit()  # Reserve atomically before awaiting model inference.
    return True


def refund(db, user):
    db.rollback()
    db.execute(update(models.FinnyTrialUsage).where(
        models.FinnyTrialUsage.user_id == user.id, models.FinnyTrialUsage.used > 0
    ).values(used=models.FinnyTrialUsage.used - 1).execution_options(synchronize_session=False))
    db.commit()
