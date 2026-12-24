import hashlib, hmac, os, time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from . import models, config

SECRET_KEY = config.SECRET_KEY
ALGO = "HS256"
TOKEN_HOURS = 24 * 7
PBKDF2_ROUNDS = 200_000
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
    return salt.hex() + "$" + dk.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, dk_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), PBKDF2_ROUNDS)
        return hmac.compare_digest(dk.hex(), dk_hex)
    except ValueError:
        return False


def create_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET_KEY, algorithm=ALGO)


def authenticated_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> models.User:
    err = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token",
                        headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGO])
        user = db.get(models.User, int(payload["sub"]))
    except Exception:
        raise err
    if not user:
        raise err
    return user


def current_user(user: models.User = Depends(authenticated_user),
                 db: Session = Depends(get_db)) -> models.User:
    """Every app feature is unavailable until consent (and guardian approval)."""
    consent = db.get(models.UserConsent, user.id)
    if consent is None:
        raise HTTPException(403, "Consent required before using Finnvest")
    if consent.age_group == "under13" and consent.guardian_status != "approved":
        raise HTTPException(403, "Parent or guardian approval is required")
    return user


# ---- tiny in-memory throttle (fine for one server process; use Redis if you scale out) ----
class Throttle:
    def __init__(self, limit: int, window_s: int):
        self.limit, self.window, self.hits = limit, window_s, defaultdict(deque)

    def check(self, key: str):
        now, q = time.monotonic(), self.hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise HTTPException(429, "Too many attempts. Please wait a minute and try again.")

    def hit(self, key: str):
        self.hits[key].append(time.monotonic())

    def reset(self, key: str):
        self.hits.pop(key, None)


login_throttle = Throttle(limit=5, window_s=60)
register_throttle = Throttle(limit=10, window_s=3600)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
