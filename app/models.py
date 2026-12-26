from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import String, Integer, Float, ForeignKey, DateTime, Date, Boolean, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    card_design: Mapped[int] = mapped_column(Integer)  # 1-4
    xp: Mapped[int] = mapped_column(Integer, default=0)
    streak: Mapped[int] = mapped_column(Integer, default=0)
    last_active: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    sim: Mapped["SimProfile"] = relationship(back_populates="user", uselist=False)


# Consent is stored separately so existing SQLite databases can upgrade without
# altering the users table. Absence of a record means the account is locked.
class UserConsent(Base):
    __tablename__ = "user_consents"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    age_group: Mapped[str] = mapped_column(String(12))  # under13 | 13to17 | adult
    terms_version: Mapped[str] = mapped_column(String(32))
    agreed_terms_at: Mapped[datetime] = mapped_column(DateTime)
    acknowledged_education_at: Mapped[datetime] = mapped_column(DateTime)
    guardian_email: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    guardian_status: Mapped[str] = mapped_column(String(16))  # pending | approved | not_required
    guardian_token_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    guardian_token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    guardian_email_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    guardian_approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class AccountAudience(Base):
    __tablename__ = "account_audiences"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    audience: Mapped[str] = mapped_column(String(8), default="child")


# ---------- Lessons ----------
class Unit(Base):
    __tablename__ = "units"
    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(Integer, unique=True)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(200))
    color: Mapped[str] = mapped_column(String(10))
    lessons: Mapped[list["Lesson"]] = relationship(back_populates="unit", order_by="Lesson.order")


class Lesson(Base):
    __tablename__ = "lessons"
    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"))
    order: Mapped[int] = mapped_column(Integer)  # 1-10 within unit
    global_order: Mapped[int] = mapped_column(Integer, unique=True)  # 1-100
    title: Mapped[str] = mapped_column(String(80))
    icon: Mapped[str] = mapped_column(String(20))  # symbol key the frontend maps to an icon
    xp_reward: Mapped[int] = mapped_column(Integer, default=20)
    # content is filled in later (AI-generated): {"questions": [...]}
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    unit: Mapped[Unit] = relationship(back_populates="lessons")


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id"))
    score: Mapped[int] = mapped_column(Integer, default=0)  # 0-100 best score
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# ---------- Badges & Friends ----------
class Badge(Base):
    __tablename__ = "badges"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(String(200))
    icon: Mapped[str] = mapped_column(String(20))


class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    badge_id: Mapped[int] = mapped_column(ForeignKey("badges.id"))
    earned_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Friendship(Base):
    __tablename__ = "friendships"
    __table_args__ = (UniqueConstraint("requester_id", "addressee_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    addressee_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending | accepted


# ---------- Simulation ----------
class SimProfile(Base):
    __tablename__ = "sim_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    day: Mapped[int] = mapped_column(Integer, default=0)
    weekly_allowance_cents: Mapped[int] = mapped_column(Integer, default=2500)
    user: Mapped[User] = relationship(back_populates="sim")


class BankAccount(Base):
    __tablename__ = "bank_accounts"
    __table_args__ = (UniqueConstraint("user_id", "kind"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(10))  # checking | savings
    balance_cents: Mapped[int] = mapped_column(Integer, default=0)


class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    sim_day: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))  # allowance, reward, transfer, interest, loan, fee, trade, spend
    description: Mapped[str] = mapped_column(String(120))
    amount_cents: Mapped[int] = mapped_column(Integer)  # +in / -out of checking


class Loan(Base):
    __tablename__ = "loans"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    principal_cents: Mapped[int] = mapped_column(Integer)
    balance_cents: Mapped[int] = mapped_column(Integer)
    apr: Mapped[float] = mapped_column(Float)
    term_months: Mapped[int] = mapped_column(Integer)
    monthly_payment_cents: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Stock(Base):
    __tablename__ = "stocks"
    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(8), unique=True)
    name: Mapped[str] = mapped_column(String(60))
    price: Mapped[float] = mapped_column(Float)  # starting price (day 0)
    volatility: Mapped[float] = mapped_column(Float)  # daily std dev
    drift: Mapped[float] = mapped_column(Float)  # daily expected return
    # Precomputed deterministic price path: history[d] = price on sim day d.
    # Every user sees the same market at the same sim day.
    history: Mapped[list] = mapped_column(JSON, default=list)


class Holding(Base):
    __tablename__ = "holdings"
    __table_args__ = (UniqueConstraint("user_id", "symbol"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    symbol: Mapped[str] = mapped_column(String(8))
    shares: Mapped[float] = mapped_column(Float, default=0.0)
    avg_cost: Mapped[float] = mapped_column(Float, default=0.0)  # dollars per share


class CosmeticPurchase(Base):
    __tablename__ = "cosmetic_purchases"
    __table_args__ = (UniqueConstraint("user_id", "item_code"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    item_code: Mapped[str] = mapped_column(String(40))
    equipped: Mapped[bool] = mapped_column(Boolean, default=False)

# ---------- Personal tracker (user-owned; never stores bank credentials) ----------
class TrackerState(Base):
    __tablename__ = "tracker_states"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class DailyChallenge(Base):
    __tablename__ = "daily_challenges"
    __table_args__ = (UniqueConstraint("user_id", "day"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    day: Mapped[date] = mapped_column(Date)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0)


# ---------- Private Finny chat + quality signals (persistent, user-scoped) ----------
class FinnyExchange(Base):
    __tablename__ = 'finny_exchanges'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    lesson_id: Mapped[Optional[int]] = mapped_column(ForeignKey('lessons.id'), nullable=True)
    question: Mapped[str] = mapped_column(String(2000))
    reply: Mapped[str] = mapped_column(String(6000))
    accurate: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class FinnyConversationFeedback(Base):
    __tablename__ = 'finny_conversation_feedback'
    __table_args__ = (UniqueConstraint('user_id', 'lesson_id', 'milestone'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    lesson_id: Mapped[Optional[int]] = mapped_column(ForeignKey('lessons.id'), nullable=True)
    milestone: Mapped[int] = mapped_column(Integer)
    rating: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class FinnyTrialUsage(Base):
    """Lifetime preview allowance; clearing chat never resets this counter."""
    __tablename__ = 'finny_trial_usage'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), primary_key=True)
    used: Mapped[int] = mapped_column(Integer, default=0)


class AssessmentNote(Base):
    """Explicitly saved fictional lesson notes; no browser storage or third-party sync."""
    __tablename__ = "assessment_notes"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True)
    text: Mapped[str] = mapped_column(String(4000), default="")
    revision: Mapped[int] = mapped_column(Integer, default=0)
