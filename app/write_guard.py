"""Serialize cooperating per-user writers inside their existing transaction."""
from sqlalchemy import update
from . import models

def lock_user_write(db, user):
    db.execute(update(models.User).where(models.User.id == user.id).values(xp=models.User.xp).execution_options(synchronize_session=False))
    db.expire_all()
