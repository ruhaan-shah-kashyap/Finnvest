"""Money sandbox: checking/savings, spending, loans, a shared deterministic stock market.
Income comes from a weekly allowance and from lesson rewards (see routers/lessons.py).
Money is stored in integer cents; the API speaks dollars."""
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from ..write_guard import lock_user_write
from .. import models, security, badges, bank, config, audience
from ..bank import acct, log, price_on_day, net_worth
from ..money import to_cents, dollars

router = APIRouter(prefix="/sim", tags=["simulation"])

Dollars = Decimal  # validated to 2 decimal places below


def _amount():
    return Field(gt=0, le=1_000_000, max_digits=10, decimal_places=2)


@router.get("/state")
def state(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    sim = user.sim
    nw, inv, debt = net_worth(db, user)
    prices = {s.symbol: price_on_day(s, sim.day) for s in db.query(models.Stock)}
    return {
        "day": sim.day, "year": sim.day // 365 + 1, "month": min(12, (sim.day % 365) // 30 + 1),
        "max_day": config.MAX_SIM_DAY,
        "weekly_allowance": dollars(sim.weekly_allowance_cents),
        "accounts": {a.kind: dollars(a.balance_cents)
                     for a in db.query(models.BankAccount).filter_by(user_id=user.id)},
        "loans": [{"id": l.id, "balance": dollars(l.balance_cents), "apr": l.apr,
                   "monthly_payment": dollars(l.monthly_payment_cents), "active": l.active}
                  for l in db.query(models.Loan).filter_by(user_id=user.id, active=True)],
        "holdings": [{"symbol": h.symbol, "shares": h.shares, "avg_cost": round(h.avg_cost, 2),
                      "value": round(h.shares * prices[h.symbol], 2)}
                     for h in db.query(models.Holding).filter_by(user_id=user.id) if h.shares > 0],
        "net_worth": dollars(nw), "invested": dollars(inv), "debt": dollars(debt),
    }


@router.get("/transactions")
def transactions(limit: int = 50, user: models.User = Depends(security.current_user),
                 db: Session = Depends(get_db)):
    rows = (db.query(models.Transaction).filter_by(user_id=user.id)
            .order_by(models.Transaction.id.desc()).limit(max(1, min(limit, 200))).all())
    return [{"day": t.sim_day, "kind": t.kind, "description": t.description,
             "amount": dollars(t.amount_cents)} for t in rows]


class TransferIn(BaseModel):
    from_account: str = Field(pattern="^(checking|savings)$")
    to_account: str = Field(pattern="^(checking|savings)$")
    amount: Dollars = _amount()


@router.post("/transfer")
def transfer(body: TransferIn, user: models.User = Depends(security.current_user),
             db: Session = Depends(get_db)):
    lock_user_write(db, user)
    if body.from_account == body.to_account:
        raise HTTPException(400, "Pick two different accounts")
    cents = to_cents(body.amount)
    src, dst = acct(db, user.id, body.from_account), acct(db, user.id, body.to_account)
    if src.balance_cents < cents:
        raise HTTPException(400, "Insufficient funds")
    src.balance_cents -= cents
    dst.balance_cents += cents
    log(db, user, "transfer", f"{body.from_account} -> {body.to_account}",
        -cents if body.from_account == "checking" else cents)
    db.flush()
    if acct(db, user.id, "savings").balance_cents >= 100_000:
        badges.award(db, user, "saver")
    db.commit()
    return {"checking": dollars(acct(db, user.id, "checking").balance_cents),
            "savings": dollars(acct(db, user.id, "savings").balance_cents)}


class SpendIn(BaseModel):
    description: str = Field(min_length=1, max_length=100)
    amount: Dollars = _amount()


@router.post("/spend")
def spend(body: SpendIn, user: models.User = Depends(security.current_user),
          db: Session = Depends(get_db)):
    lock_user_write(db, user)
    cents = to_cents(body.amount)
    chk = acct(db, user.id, "checking")
    if chk.balance_cents < cents:
        raise HTTPException(400, "Declined: insufficient funds (watch out for overdraft!)")
    chk.balance_cents -= cents
    log(db, user, "spend", body.description, -cents)
    db.commit()
    return {"checking": dollars(chk.balance_cents)}


# ---------- Loans ----------
class LoanIn(BaseModel):
    amount: Dollars = Field(gt=0, le=50_000, max_digits=8, decimal_places=2)
    term_months: int = Field(ge=3, le=60)


@router.post("/loans")
def take_loan(body: LoanIn, user: models.User = Depends(security.current_user),
              db: Session = Depends(get_db)):
    lock_user_write(db, user)
    if db.query(models.Loan).filter_by(user_id=user.id, active=True).count() >= 3:
        raise HTTPException(400, "Max 3 active loans")
    cents = to_cents(body.amount)
    r = config.LOAN_APR / 12
    payment = round(cents * r / (1 - (1 + r) ** -body.term_months))
    loan = models.Loan(user_id=user.id, principal_cents=cents, balance_cents=cents,
                       apr=config.LOAN_APR, term_months=body.term_months,
                       monthly_payment_cents=payment)
    db.add(loan)
    db.flush()
    acct(db, user.id, "checking").balance_cents += cents
    log(db, user, "loan", f"Loan received (${body.amount:,.0f}, {body.term_months}mo)", cents)
    db.commit()
    return {"loan_id": loan.id, "monthly_payment": dollars(payment),
            "total_cost": dollars(payment * body.term_months)}


class PayIn(BaseModel):
    amount: Dollars = _amount()


@router.post("/loans/{loan_id}/pay")
def pay_loan(loan_id: int, body: PayIn, user: models.User = Depends(security.current_user),
             db: Session = Depends(get_db)):
    lock_user_write(db, user)
    loan = db.get(models.Loan, loan_id)
    if not loan or loan.user_id != user.id or not loan.active:
        raise HTTPException(404, "Loan not found")
    chk = acct(db, user.id, "checking")
    cents = min(to_cents(body.amount), loan.balance_cents)
    if chk.balance_cents < cents:
        raise HTTPException(400, "Insufficient funds")
    chk.balance_cents -= cents
    loan.balance_cents -= cents
    log(db, user, "loan", f"Loan payment #{loan.id}", -cents)
    if loan.balance_cents <= 0:
        loan.active, loan.balance_cents = False, 0
        badges.award(db, user, "debt_free")
    db.commit()
    return {"remaining": dollars(loan.balance_cents)}


# ---------- Stocks ----------
@router.get("/stocks")
def stocks(db: Session = Depends(get_db), user: models.User = Depends(security.current_user)):
    day = user.sim.day
    out = []
    for s in db.query(models.Stock):
        window = s.history[max(0, day - 59): day + 1]  # only the past: no peeking at the future
        out.append({"symbol": s.symbol, "name": s.name, "price": round(price_on_day(s, day), 2),
                    "history": [round(p, 2) for p in window]})
    return out


class TradeIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=8)
    shares: Decimal = Field(ge=Decimal("0.0001"), le=1_000_000, max_digits=11, decimal_places=4)
    side: str = Field(pattern="^(buy|sell)$")


@router.post("/trade")
def trade(body: TradeIn, user: models.User = Depends(security.current_user),
          db: Session = Depends(get_db)):
    lock_user_write(db, user)
    stock = db.query(models.Stock).filter_by(symbol=body.symbol.upper()).first()
    if not stock:
        raise HTTPException(404, "Unknown symbol")
    price = price_on_day(stock, user.sim.day)
    shares = float(body.shares)
    cents = max(1, round(price * shares * 100))
    chk = acct(db, user.id, "checking")
    h = db.query(models.Holding).filter_by(user_id=user.id, symbol=stock.symbol).first()
    if body.side == "buy":
        if chk.balance_cents < cents:
            raise HTTPException(400, "Insufficient funds")
        if not h:
            h = models.Holding(user_id=user.id, symbol=stock.symbol, shares=0.0, avg_cost=0.0)
            db.add(h)
        h.avg_cost = (h.avg_cost * h.shares + price * shares) / (h.shares + shares)
        h.shares = round(h.shares + shares, 4)
        chk.balance_cents -= cents
        log(db, user, "trade", f"Bought {shares} {stock.symbol}", -cents)
    else:
        if not h or h.shares < shares:
            raise HTTPException(400, "Not enough shares")
        h.shares = round(h.shares - shares, 4)
        chk.balance_cents += cents
        log(db, user, "trade", f"Sold {shares} {stock.symbol}", cents)
    db.flush()
    badges.award(db, user, "first_trade")
    _check_net_worth_badge(db, user)
    db.commit()
    return {"price": round(price, 2), "total": dollars(cents), "checking": dollars(chk.balance_cents)}


def _check_net_worth_badge(db, user):
    if net_worth(db, user)[0] >= 1_000_000:  # $10,000
        badges.award(db, user, "ten_grand")


# ---------- Time ----------
class AdvanceIn(BaseModel):
    days: int = Field(ge=1, le=90)


@router.post("/advance")
def advance(body: AdvanceIn, user: models.User = Depends(security.current_user),
            db: Session = Depends(get_db)):
    lock_user_write(db, user)
    sim, events = user.sim, []
    if sim.day >= config.MAX_SIM_DAY:
        raise HTTPException(400, "Simulation complete. Reset to play again.")
    chk, sav = acct(db, user.id, "checking"), acct(db, user.id, "savings")
    for _ in range(min(body.days, config.MAX_SIM_DAY - sim.day)):
        sim.day += 1

        if sim.day % 7 == 0:  # weekly allowance
            chk.balance_cents += sim.weekly_allowance_cents
            label = "Simulated paycheck" if audience.verified_adult(db,user) else "Weekly allowance"
            log(db, user, "allowance", label, sim.weekly_allowance_cents)
            events.append(f"Day {sim.day}: {label} +${dollars(sim.weekly_allowance_cents):,.2f}")

        if sim.day % 30 == 0:  # monthly events
            interest = round(sav.balance_cents * config.SAVINGS_APY / 12)
            if interest > 0:
                sav.balance_cents += interest
                log(db, user, "interest", "Savings interest", interest)
                events.append(f"Day {sim.day}: savings interest +${dollars(interest):,.2f}")

            for loan in db.query(models.Loan).filter_by(user_id=user.id, active=True):
                owed = loan.balance_cents + round(loan.balance_cents * loan.apr / 12)
                pay = min(loan.monthly_payment_cents, owed)
                if chk.balance_cents >= pay:
                    chk.balance_cents -= pay
                    loan.balance_cents = owed - pay
                    log(db, user, "loan", f"Auto loan payment #{loan.id}", -pay)
                else:  # missed payment: late fee, and interest still piles up
                    loan.balance_cents = owed
                    chk.balance_cents -= config.LATE_FEE_CENTS
                    log(db, user, "fee", f"Late fee, loan #{loan.id}", -config.LATE_FEE_CENTS)
                    events.append(f"Day {sim.day}: MISSED loan payment, "
                                  f"${dollars(config.LATE_FEE_CENTS):,.0f} late fee")
                if loan.balance_cents <= 0:
                    loan.active, loan.balance_cents = False, 0
                    badges.award(db, user, "debt_free")
                    events.append(f"Day {sim.day}: loan #{loan.id} paid off!")

    db.flush()
    _check_net_worth_badge(db, user)
    nw, _, _ = net_worth(db, user)
    db.commit()
    return {"day": sim.day, "events": events, "net_worth": dollars(nw)}


@router.post("/reset")
def reset(user: models.User = Depends(security.current_user), db: Session = Depends(get_db)):
    lock_user_write(db, user)
    for m in (models.Transaction, models.Loan, models.Holding):
        db.query(m).filter_by(user_id=user.id).delete()
    user.sim.day = 0
    acct(db, user.id, "checking").balance_cents = 500_000 if audience.verified_adult(db,user) else config.STARTING_CHECKING_CENTS
    acct(db, user.id, "savings").balance_cents = 0
    db.commit()
    return {"ok": True}
