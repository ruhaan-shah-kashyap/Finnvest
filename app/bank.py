"""Shared bank helpers. All amounts here are integer cents."""
from sqlalchemy.orm import Session
from . import models


def acct(db: Session, uid: int, kind: str) -> models.BankAccount:
    return db.query(models.BankAccount).filter_by(user_id=uid, kind=kind).first()


def log(db: Session, user: models.User, kind: str, desc: str, cents: int) -> None:
    db.add(models.Transaction(user_id=user.id, sim_day=user.sim.day, kind=kind,
                              description=desc[:120], amount_cents=cents))


def price_on_day(stock: models.Stock, day: int) -> float:
    h = stock.history
    return h[min(day, len(h) - 1)] if h else stock.price


def net_worth(db: Session, user: models.User) -> tuple[int, int, int]:
    """(net_worth_cents, invested_cents, debt_cents)"""
    cash = sum(a.balance_cents for a in db.query(models.BankAccount).filter_by(user_id=user.id))
    prices = {s.symbol: price_on_day(s, user.sim.day) for s in db.query(models.Stock)}
    inv = sum(round(h.shares * prices[h.symbol] * 100)
              for h in db.query(models.Holding).filter_by(user_id=user.id))
    debt = sum(l.balance_cents for l in db.query(models.Loan).filter_by(user_id=user.id, active=True))
    return cash + inv - debt, inv, debt
