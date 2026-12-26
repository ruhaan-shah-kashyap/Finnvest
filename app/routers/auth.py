"""Registration, login, legal acknowledgment and guardian email approval."""
import secrets
from typing import Literal
from .. import audience, bank
from datetime import date, datetime, timezone
import hashlib
import hmac
import html
from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..write_guard import lock_user_write
from .. import models, security, config, guardian

router = APIRouter(prefix="/auth", tags=["auth"])
CARD_DESIGNS = {1: "Midnight", 2: "Aurora", 3: "Sunset", 4: "Emerald"}
COMMON_PASSWORDS = {"password", "password1", "12345678", "123456789", "qwertyui", "iloveyou1"}
guardian_throttle = security.Throttle(limit=3, window_s=3600)


class ConsentIn(BaseModel):
    date_of_birth: date
    agree_terms: bool
    acknowledge_education: bool
    guardian_email: EmailStr | None = None
    email: EmailStr | None = None

    @field_validator('date_of_birth', mode='before')
    @classmethod
    def validate_birthday(cls, value):
        if not isinstance(value, str):
            raise ValueError('Enter your date of birth as YYYY-MM-DD')
        try:
            birthday = date.fromisoformat(value)
        except ValueError:
            raise ValueError('Enter a valid date of birth')
        if birthday.isoformat() != value:
            raise ValueError('Enter your date of birth as YYYY-MM-DD')
        today = datetime.now(timezone.utc).date()
        age = today.year - birthday.year - ((today.month, today.day) < (birthday.month, birthday.day))
        if birthday > today or age > 120:
            raise ValueError('Enter a valid date of birth that is not in the future')
        return birthday

    @property
    def age_group(self):
        today = datetime.now(timezone.utc).date()
        birthday = self.date_of_birth
        age = today.year - birthday.year - ((today.month, today.day) < (birthday.month, birthday.day))
        return 'under13' if age < 13 else '13to17' if age < 18 else 'adult'

    @model_validator(mode='after')
    def check(self):
        if not self.agree_terms or not self.acknowledge_education:
            raise ValueError('Both acknowledgments are required')
        if self.age_group == 'under13' and not self.guardian_email:
            raise ValueError('A parent or guardian email is required for under-13 users')
        if self.age_group != 'under13' and self.guardian_email is not None:
            raise ValueError('Guardian email is only used for under-13 accounts')
        return self


class RegisterIn(ConsentIn):
    audience: Literal["child", "adult"] | None = None
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    email: EmailStr | None = None
    password: str = Field(min_length=8, max_length=100)
    confirm_password: str = Field(min_length=8, max_length=100)
    card_design: int = Field(ge=1, le=4)

    @field_validator('password')
    @classmethod
    def _password_ok(cls, v, info):
        if v.lower() in COMMON_PASSWORDS:
            raise ValueError('That password is too common')
        if info.data.get('username') and v.lower() == info.data['username'].lower():
            raise ValueError("Password can't be your username")
        if v.isalpha() or v.isdigit():
            raise ValueError('Use a mix of letters and numbers')
        return v

    @model_validator(mode='after')
    def validate_registration(self):
        if self.password != self.confirm_password:
            raise ValueError('Passwords do not match')
        if self.age_group == 'under13' and self.email:
            raise ValueError('Do not provide a child email address; use guardian email only')
        return self


def _adult_sim_defaults(db,user):
    # Called only at initial consent, before the simulation can be accessed.
    if audience.verified_adult(db,user):
        user.sim.weekly_allowance_cents=120_000
        bank.acct(db,user.id,'checking').balance_cents=500_000


def _create_consent(user_id: int, data: ConsentIn) -> models.UserConsent:
    now = models.utcnow()
    return models.UserConsent(
        user_id=user_id, age_group=data.age_group,
        terms_version=config.FINNVEST_TERMS_VERSION,
        agreed_terms_at=now, acknowledged_education_at=now,
        guardian_email=str(data.guardian_email).lower() if data.guardian_email else None,
        guardian_status='pending' if data.age_group == 'under13' else 'not_required',
    )


def _state(user: models.User, consent: models.UserConsent | None, db: Session) -> dict:
    if not consent:
        choice = db.get(models.AccountAudience, user.id)
        return {'status': 'needs_consent' if choice else 'needs_audience', 'can_access_app': False, 'age_group': None,
                'guardian_email_sent': False, 'audience': choice.audience if choice else None}
    pending = consent.age_group == 'under13' and consent.guardian_status != 'approved'
    return {
        'status': 'pending_guardian' if pending else 'ready',
        'can_access_app': not pending,
        'age_group': consent.age_group, 'audience': audience.mode(db,user),
        'guardian_email_sent': bool(consent.guardian_email_sent_at),
        'guardian_delivery_configured': guardian.can_send(),
        'terms_version': consent.terms_version,
    }


@router.get('/card-designs')
def card_designs():
    return [{'id': k, 'name': v} for k, v in CARD_DESIGNS.items()]


class AccountStartIn(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=100)
    confirm_password: str = Field(min_length=8, max_length=100)

    @model_validator(mode='after')
    def validate_account(self):
        if self.password != self.confirm_password:
            raise ValueError('Passwords do not match')
        if (self.password.lower() in COMMON_PASSWORDS or self.password.lower() == self.username.lower()
                or self.password.isalpha() or self.password.isdigit()):
            raise ValueError('Choose a password with letters and numbers, different from your username')
        return self


@router.post('/start')
def start_account(body: AccountStartIn, request: Request, db: Session = Depends(get_db)):
    """Save credentials first; never record age, terms acceptance or approval implicitly."""
    ip = security.client_ip(request)
    security.register_throttle.check(ip)
    security.register_throttle.hit(ip)
    if db.query(models.User).filter(func.lower(models.User.username) == body.username.lower()).first():
        raise HTTPException(400, 'Username already taken. Sign in to your existing account.')
    user = models.User(username=body.username, email=f'pending-{secrets.token_hex(18)}@internal.invalid',
                       password_hash=security.hash_password(body.password), card_design=1)
    try:
        db.add(user)
        db.flush()
        db.add(models.SimProfile(user_id=user.id, weekly_allowance_cents=config.WEEKLY_ALLOWANCE_CENTS))
        db.add(models.BankAccount(user_id=user.id, kind='checking', balance_cents=config.STARTING_CHECKING_CENTS))
        db.add(models.BankAccount(user_id=user.id, kind='savings', balance_cents=0))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, 'Username already taken')
    return {'access_token': security.create_token(user.id), 'token_type': 'bearer',
            'consent_status': _state(user, None, db)}


@router.get('/email-status')
def email_setup_status():
    return {'configured': guardian.can_send()}


@router.post('/register')
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    ip = security.client_ip(request)
    security.register_throttle.check(ip)
    # Under-13 accounts do not require the child's own email address.
    email = (str(body.email).lower() if body.email else f'child-{secrets.token_hex(18)}@internal.invalid')
    if db.query(models.User).filter(
        (func.lower(models.User.username) == body.username.lower()) | (models.User.email == email)
    ).first():
        raise HTTPException(400, 'Username or email already taken')
    security.register_throttle.hit(ip)
    user = models.User(username=body.username, email=email,
                       password_hash=security.hash_password(body.password),
                       card_design=body.card_design)
    try:
        db.add(user)
        db.flush()
        audience.set_mode(db,user,(body.audience or "child") if body.age_group=="adult" else "child")
        db.add(models.SimProfile(user_id=user.id, weekly_allowance_cents=config.WEEKLY_ALLOWANCE_CENTS))
        db.add(models.BankAccount(user_id=user.id, kind='checking',
                                  balance_cents=config.STARTING_CHECKING_CENTS))
        db.add(models.BankAccount(user_id=user.id, kind='savings', balance_cents=0))
        consent = _create_consent(user.id, body)
        db.add(consent)
        db.flush()
        _adult_sim_defaults(db,user)
        sent = False
        if consent.age_group == 'under13':
            sent = guardian.send_request(consent, user.username)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, 'Username or email already taken')
    return {'access_token': security.create_token(user.id), 'token_type': 'bearer',
            'consent_status': _state(user, consent, db), 'email_sent': sent}


@router.post('/login')
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    key = f'{security.client_ip(request)}:{form.username.lower()}'
    security.login_throttle.check(key)
    user = db.query(models.User).filter(func.lower(models.User.username) == form.username.lower()).first()
    if not user or not security.verify_password(form.password, user.password_hash):
        security.login_throttle.hit(key)
        raise HTTPException(401, 'Wrong username or password')
    security.login_throttle.reset(key)
    return {'access_token': security.create_token(user.id), 'token_type': 'bearer'}


@router.get('/status')
def consent_status(user: models.User = Depends(security.authenticated_user),
                   db: Session = Depends(get_db)):
    return _state(user, db.get(models.UserConsent, user.id), db)


class AudienceIn(BaseModel):
    audience: Literal["child", "adult"]


@router.post('/audience')
def choose_audience(body: AudienceIn, user: models.User = Depends(security.authenticated_user),
                    db: Session = Depends(get_db)):
    lock_user_write(db, user)
    if db.get(models.UserConsent, user.id):
        raise HTTPException(409, 'Account setup is already complete; age and learning track cannot be changed here.')
    audience.set_mode(db, user, body.audience)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Please retry your selection.')
    return _state(user, None, db)


@router.post('/consent')
def add_legacy_consent(body: ConsentIn, user: models.User = Depends(security.authenticated_user),
                       db: Session = Depends(get_db)):
    """Migration path for accounts created before the onboarding release."""
    lock_user_write(db, user)
    if db.get(models.UserConsent, user.id):
        raise HTTPException(409, 'This account already has a recorded age and consent')
    if not db.get(models.AccountAudience, user.id):
        raise HTTPException(409, 'Select Child or Adult before completing account setup.')
    if body.email and body.age_group != 'under13':
        email = str(body.email).lower()
        if db.query(models.User).filter(models.User.email == email, models.User.id != user.id).first():
            raise HTTPException(400, 'Email already taken. Sign in to your existing account.')
        user.email = email
    if body.age_group != "adult": audience.set_mode(db,user,"child")
    consent = _create_consent(user.id, body)
    try:
        db.add(consent)
        db.flush()
        _adult_sim_defaults(db,user)
        if consent.age_group == 'under13':
            guardian.send_request(consent, user.username)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, 'Email already taken')
    return _state(user, consent, db)


@router.post('/guardian/resend')
def resend(user: models.User = Depends(security.authenticated_user),
           db: Session = Depends(get_db)):
    lock_user_write(db, user)
    consent = db.get(models.UserConsent, user.id)
    if not consent or consent.age_group != 'under13' or consent.guardian_status != 'pending':
        raise HTTPException(409, 'No pending guardian request')
    guardian_throttle.check(str(user.id))
    guardian_throttle.hit(str(user.id))
    if not guardian.can_send():
        return {'email_sent': False,
                'message': 'Guardian emails are not configured on this server. Account remains locked.'}
    sent = guardian.send_request(consent, user.username)
    db.commit()
    return {'email_sent': sent, 'message': 'Check your guardian email.' if sent else
            'Email could not be sent; ask the app administrator to check email service settings.'}


def _guardian_page(message: str, form: str = '') -> HTMLResponse:
    content = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
    <title>Finnvest guardian approval</title><style>body{{font:17px system-ui;background:#0c1b27;color:#e8f5df;padding:6vh 18px}}
    main{{max-width:570px;margin:auto;background:#18312d;border:1px solid #5f9768;border-radius:18px;padding:32px}}
    a{{color:#a5ff52}}button{{border:0;border-radius:10px;background:#a5ff52;padding:14px 20px;font-weight:bold;cursor:pointer}}
    label{{display:block;margin:20px 0;line-height:1.5}}
    .guardian-finny{{float:right;width:100px;height:100px;object-fit:contain;animation:bob 3s ease-in-out infinite}}
    @keyframes bob{{50%{{transform:translateY(-7px)}}}}
    @media(prefers-reduced-motion:reduce){{.guardian-finny{{animation:none}}}}
    </style></head><body><main><img class="guardian-finny" src="/app-ui/assets/finny.png" alt="Finny, Finnvest's smiling coin mascot"><h1>Finnvest guardian approval</h1>
    <p>{html.escape(message)}</p>{form}<p style="margin-top:28px;font-size:12px">Questions? <a href="mailto:{html.escape(config.FINNVEST_SUPPORT_EMAIL, quote=True)}">{html.escape(config.FINNVEST_SUPPORT_EMAIL, quote=True)}</a></p></main></body></html>'''
    return HTMLResponse(content, headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
                                           'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"})


def _find_valid(token: str, db: Session) -> models.UserConsent | None:
    if len(token) > 200 or len(token) < 32:
        return None
    digest = hashlib.sha256(token.encode()).hexdigest()
    consent = db.query(models.UserConsent).filter_by(guardian_token_hash=digest).first()
    if not consent or not hmac.compare_digest(consent.guardian_token_hash or '', digest):
        return None
    if consent.guardian_status != 'pending' or not consent.guardian_token_expires_at \
            or consent.guardian_token_expires_at < models.utcnow():
        return None
    return consent


@router.get('/guardian/confirm', response_class=HTMLResponse)
def guardian_form(token: str = '', db: Session = Depends(get_db)):
    consent = _find_valid(token, db)
    if not consent:
        return _guardian_page('This approval link is invalid, expired, or has already been used. Ask the learner to resend it.')
    form = f'''<p>The full course and account features remain locked until approval. The learner can explore limited previews.</p>
    <p>Finnvest teaches money skills using pretend money. Finny is a locally running AI coach and can make mistakes. Conversations, feedback and explicitly saved lesson notes are stored with the learner's account. Saved notes can be cleared from the lesson, and chat history can be cleared through the app.</p>
    <p><a href="{html.escape(config.FINNVEST_TERMS_URL, quote=True)}" target="_blank" rel="noopener noreferrer">Read the Terms of Use and Privacy Policy</a></p>
    <form method="post"><input type="hidden" name="token" value="{html.escape(token, quote=True)}">
    <label><input type="checkbox" name="approve" value="yes" required> I am this learner's parent or legal guardian, have reviewed the Terms and Privacy Policy, and authorize their Finnvest account.</label>
    <button type="submit">Approve learning account</button></form>'''
    return _guardian_page('Please review before granting access.', form)


@router.post('/guardian/confirm', response_class=HTMLResponse)
def guardian_confirm(token: str = Form(''), approve: str = Form(''), db: Session = Depends(get_db)):
    consent = _find_valid(token, db)
    if not consent:
        return _guardian_page('This approval link is invalid or expired. Request another email.')
    if approve != 'yes':
        return _guardian_page('Approval was not granted. The learner account remains locked.')
    user = db.get(models.User, consent.user_id)
    if not user:
        return _guardian_page('This approval link is invalid or expired. Request another email.')
    lock_user_write(db, user)
    # The first lookup is not authoritative after waiting for a concurrent writer.
    consent = _find_valid(token, db)
    if not consent or consent.user_id != user.id:
        return _guardian_page('This approval link is invalid or expired. Request another email.')
    consent.guardian_status = 'approved'
    consent.guardian_approved_at = models.utcnow()
    consent.guardian_token_hash = None
    consent.guardian_token_expires_at = None
    db.commit()
    return _guardian_page('Approval received. The learner can now sign in and use Finnvest.')
