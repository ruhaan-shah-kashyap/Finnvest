"""Personal, user-scoped manual tracker. No banking integration or credentials."""
from datetime import date, datetime
from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, security

router = APIRouter(prefix='/tracker', tags=['tracker'])

class Account(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=42)
    kind: str = Field(max_length=40)
    balance: float = Field(ge=0, le=100000000)

class Bucket(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=42)
    target: float = Field(gt=0, le=100000000)
    saved: float = Field(ge=0, le=100000000)
    date: str = Field(default='', max_length=10)

class Expense(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=42)
    amount: float = Field(ge=0, le=10000000)
    category: str = Field(default='Other', max_length=32)

class Recurring(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    goal_id: str = Field(min_length=1, max_length=60)
    amount: float = Field(gt=0, le=1000000)
    frequency: Literal['weekly','monthly'] = 'weekly'
    next_date: date

class Snapshot(BaseModel):
    date: str = Field(min_length=10, max_length=10)
    value: float = Field(ge=0, le=1000000000)

class TrackerPayload(BaseModel):
    accounts: list[Account] = Field(default_factory=list, max_length=50)
    goals: list[Bucket] = Field(default_factory=list, max_length=80)
    expenses: list[Expense] = Field(default_factory=list, max_length=100)
    recurrences: list[Recurring] = Field(default_factory=list, max_length=50)
    history: list[Snapshot] = Field(default_factory=list, max_length=365)
    monthlyIncome: float = Field(default=0, ge=0, le=100000000)
    notes: str = Field(default='', max_length=1500)

    @model_validator(mode='after')
    def check_ids(self):
        for group in (self.accounts,self.goals,self.expenses,self.recurrences):
            ids=[item.id for item in group]
            if len(ids)!=len(set(ids)):raise ValueError('Duplicate IDs in tracker entries')
        ids={g.id for g in self.goals}
        if any(r.goal_id not in ids for r in self.recurrences):
            raise ValueError('Recurring plans must refer to an existing savings bucket')
        return self


def find_record(db, user):
    return db.query(models.TrackerState).filter_by(user_id=user.id).first()


def normalized(d):
    """Legacy data migration and server-held JSON are always schema checked."""
    allowed=set(TrackerPayload.model_fields)
    return TrackerPayload.model_validate({k:v for k,v in (d or {}).items() if k in allowed})


def record_history(data):
    today=date.today().isoformat()
    total=round(sum(a.balance for a in data.accounts),2)
    hist=[x for x in data.history if x.date!=today]
    hist.append(Snapshot(date=today,value=total))
    data.history=hist[-365:]
    return data


def perform_recurrences(data):
    """Add *planned* savings to buckets only, never subtract from bank balances.
    This marks when the user last opened their planning dashboard; capped to avoid
    an enormous backlog and is idempotent after updating next_date.
    """
    today=date.today()
    changed=False
    for recurring in data.recurrences:
        goal=next((b for b in data.goals if b.id==recurring.goal_id),None)
        if goal is None:continue
        count=0
        while recurring.next_date<=today and count<52:
            goal.saved=round(min(100000000,goal.saved+recurring.amount),2)
            from datetime import timedelta
            if recurring.frequency=='weekly':
                recurring.next_date+=timedelta(days=7)
            else:
                y=recurring.next_date.year + (recurring.next_date.month//12)
                m=(recurring.next_date.month%12)+1
                import calendar
                d=min(recurring.next_date.day,calendar.monthrange(y,m)[1])
                recurring.next_date=date(y,m,d)
            count+=1;changed=True
    return changed

@router.get('')
def get_tracker(user: models.User=Depends(security.current_user),db: Session=Depends(get_db)):
    row=find_record(db,user)
    data=normalized(row.payload if row else {})
    # Recurring plans are reminders only. Never invent actual savings or alter
    # user-entered account balances on read. User confirms each transfer.
    return data

@router.put('')
def put_tracker(body: TrackerPayload,user: models.User=Depends(security.current_user),db: Session=Depends(get_db)):
    # Per-user isolation: record lookup never accepts an arbitrary user id.
    body=record_history(body)
    row=find_record(db,user)
    if row is None:
        row=models.TrackerState(user_id=user.id)
        db.add(row)
    row.payload=body.model_dump(mode='json')
    row.updated_at=models.utcnow()
    db.commit()
    return body


class ConfirmContribution(BaseModel):
    recurring_id: str = Field(min_length=1, max_length=60)


@router.post('/confirm-contribution')
def confirm_contribution(body: ConfirmContribution,
                         user: models.User=Depends(security.current_user),
                         db: Session=Depends(get_db)):
    """Explicitly log ONE planned contribution. This never moves real money."""
    from fastapi import HTTPException
    from datetime import timedelta
    from calendar import monthrange
    row = find_record(db,user)
    if not row:
        raise HTTPException(404, 'Tracker not found')
    data=normalized(row.payload)
    plan=next((x for x in data.recurrences if x.id==body.recurring_id), None)
    if plan is None:
        raise HTTPException(404, 'Recurring plan not found')
    goal=next((x for x in data.goals if x.id==plan.goal_id), None)
    if goal is None:
        raise HTTPException(409, 'Savings goal was removed')
    if plan.next_date>date.today():
        raise HTTPException(409, 'This planned contribution is not due yet')
    goal.saved=round(min(100000000,goal.saved+plan.amount),2)
    if plan.frequency=='weekly':
        plan.next_date+=timedelta(days=7)
    else:
        y=plan.next_date.year + (plan.next_date.month//12)
        m=(plan.next_date.month%12)+1
        plan.next_date=date(y,m,min(plan.next_date.day,monthrange(y,m)[1]))
    data=record_history(data)
    row.payload=data.model_dump(mode='json')
    row.updated_at=models.utcnow()
    db.commit()
    return data
