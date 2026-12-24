from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, security, badges

router = APIRouter(prefix="/friends", tags=["friends"])


def _friend_ids(db, uid):
    rows = db.query(models.Friendship).filter(
        models.Friendship.status == "accepted",
        or_(models.Friendship.requester_id == uid, models.Friendship.addressee_id == uid)).all()
    return [r.addressee_id if r.requester_id == uid else r.requester_id for r in rows]


@router.get("")
def list_friends(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    ids = _friend_ids(db, user.id)
    friends = db.query(models.User).filter(models.User.id.in_(ids)).all() if ids else []
    return [{"username": f.username, "xp": f.xp, "streak": f.streak, "card_design": f.card_design}
            for f in friends]


@router.get("/search")
def search_users(query: str = "", user: models.User = Depends(security.current_user),
                 db: Session = Depends(get_db)):
    """Find registered users by public username; never disclose emails or credentials."""
    q = query.strip()
    if len(q) < 2 or len(q) > 30:
        return []
    # Escape SQL LIKE metacharacters so searches are literal prefixes.
    escaped = q.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    matches = db.query(models.User).filter(
        models.User.id != user.id,
        func.lower(models.User.username).like(escaped + "%", escape="\\")
    ).order_by(models.User.username).limit(12).all()
    related = db.query(models.Friendship).filter(
        or_(models.Friendship.requester_id == user.id, models.Friendship.addressee_id == user.id)).all()
    statuses = {}
    for r in related:
        other_id = r.addressee_id if r.requester_id == user.id else r.requester_id
        statuses[other_id] = "friends" if r.status == "accepted" else ("sent" if r.requester_id == user.id else "incoming")
    return [{"username": u.username, "status": statuses.get(u.id, "available")}
            for u in matches]


@router.get("/leaderboard")
def leaderboard(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    ids = _friend_ids(db, user.id) + [user.id]
    users = db.query(models.User).filter(models.User.id.in_(ids)).order_by(models.User.xp.desc()).all()
    return [{"rank": i + 1, "username": u.username, "xp": u.xp, "is_me": u.id == user.id}
            for i, u in enumerate(users)]


@router.get("/requests")
def pending(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Friendship).filter_by(addressee_id=user.id, status="pending").all()
    return [{"request_id": r.id, "from": db.get(models.User, r.requester_id).username} for r in rows]


@router.post("/request/{username}")
def send_request(username: str, user: models.User = Depends(security.current_user),
                 db: Session = Depends(get_db)):
    target = db.query(models.User).filter(func.lower(models.User.username) == username.lower()).first()
    if not target or target.id == user.id:
        raise HTTPException(404, "User not found")
    existing = db.query(models.Friendship).filter(
        or_((models.Friendship.requester_id == user.id) & (models.Friendship.addressee_id == target.id),
            (models.Friendship.requester_id == target.id) & (models.Friendship.addressee_id == user.id))).first()
    if existing:
        raise HTTPException(400, "Request already exists or you're already friends")
    db.add(models.Friendship(requester_id=user.id, addressee_id=target.id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "A request already exists")
    return {"ok": True}


@router.post("/accept/{request_id}")
def accept(request_id: int, user: models.User = Depends(security.current_user),
           db: Session = Depends(get_db)):
    fr = db.get(models.Friendship, request_id)
    if not fr or fr.addressee_id != user.id or fr.status != "pending":
        raise HTTPException(404, "Request not found")
    fr.status = "accepted"
    other = db.get(models.User, fr.requester_id)
    badges.award(db, user, "social")
    badges.award(db, other, "social")
    db.commit()
    return {"ok": True}


@router.get("/outgoing")
def outgoing(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Friendship).filter_by(requester_id=user.id, status="pending").all()
    return [{"request_id": r.id, "to": db.get(models.User, r.addressee_id).username} for r in rows]


@router.delete("/requests/{request_id}")
def decline_or_cancel(request_id: int, user: models.User = Depends(security.current_user),
                      db: Session = Depends(get_db)):
    fr = db.get(models.Friendship, request_id)
    if not fr or fr.status != "pending" or user.id not in (fr.requester_id, fr.addressee_id):
        raise HTTPException(404, "Pending request not found")
    db.delete(fr)
    db.commit()
    return {"ok": True}


@router.delete("/{username}")
def unfriend(username: str, user: models.User = Depends(security.current_user),
             db: Session = Depends(get_db)):
    other = db.query(models.User).filter(models.User.username.ilike(username)).first()
    if not other:
        raise HTTPException(404, "Friend not found")
    fr = db.query(models.Friendship).filter(
        models.Friendship.status == "accepted",
        or_((models.Friendship.requester_id == user.id) & (models.Friendship.addressee_id == other.id),
            (models.Friendship.requester_id == other.id) & (models.Friendship.addressee_id == user.id))).first()
    if not fr:
        raise HTTPException(404, "Friend not found")
    db.delete(fr)
    db.commit()
    return {"ok": True}
