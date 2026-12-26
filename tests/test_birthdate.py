from datetime import datetime, timezone
import pytest
from app import models, guardian
from app.routers import auth
from test_onboarding_v22 import start


@pytest.fixture
def today(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 22, tzinfo=timezone.utc)
    monkeypatch.setattr(auth, 'datetime', FixedDateTime)
    monkeypatch.setattr(guardian, 'can_send', lambda: False)


def consent(birthday, **extra):
    return dict(date_of_birth=birthday, agree_terms=True, acknowledge_education=True, **extra)


@pytest.mark.parametrize('birthday,group', [
    ('2013-11-23','under13'), ('2013-11-22','13to17'),
    ('2008-11-23','13to17'), ('2008-11-22','adult'),
    ('2012-02-29','13to17'),
])
def test_exact_birthday_boundaries_and_saved_category(client, db, today, birthday, group):
    h=start(client)
    body=consent(birthday)
    if group=='under13':body['guardian_email']='parent@example.com'
    result=client.post('/auth/consent',headers=h,json=body)
    assert result.status_code==200,result.text
    assert result.json()['age_group']==group
    assert result.json()['status']==('pending_guardian' if group=='under13' else 'ready')
    stored=db.query(models.UserConsent).one()
    assert stored.age_group==group
    assert not hasattr(stored,'date_of_birth')
    assert client.post('/auth/login',data={'username':'starter','password':'strongpass123'}).status_code==200
    assert client.get('/auth/status',headers=h).json()['age_group']==group


@pytest.mark.parametrize('birthday',[None, '', 'not-a-date', '2027-01-01', '1900-01-01', '2013-02-29', 12345, '20131122', '2013-11-22T00:00:00'])
def test_invalid_birthdays_do_not_create_consent(client, db, today, birthday):
    h=start(client)
    assert client.post('/auth/consent',headers=h,json=consent(birthday)).status_code==422
    assert db.query(models.UserConsent).count()==0


def test_client_age_cannot_override_birthday(client, db, today):
    h=start(client)
    body=consent('2016-11-22',age_group='adult')
    assert client.post('/auth/consent',headers=h,json=body).status_code==422
    result=client.post('/auth/consent',headers=h,json={**body,'guardian_email':'parent@example.com'})
    assert result.json()['age_group']=='under13'
    assert client.get('/lessons/1',headers=h).status_code==403


def test_register_also_requires_birthday_and_allows_no_personal_email(client, today):
    body=dict(username='birthtest',password='strongpass123',confirm_password='strongpass123',card_design=1,
              agree_terms=True,acknowledge_education=True,age_group='adult')
    assert client.post('/auth/register',json=body).status_code==422
    result=client.post('/auth/register',json={**body,'date_of_birth':'2000-01-01'})
    assert result.status_code==200,result.text
    assert result.json()['consent_status']['status']=='ready'
