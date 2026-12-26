from conftest import birthday_for_age
"""Security and product acceptance checks for Finnvest 2.0 onboarding."""
import re
from datetime import timedelta
from urllib.parse import urlsplit, parse_qs
from app import models, config, security
from app.routers import auth
from app import guardian
from conftest import register


def payload(age='adult', **extra):
    values = {'username': 'new_student', 'password': 'BestPass2026',
              'confirm_password': 'BestPass2026', 'card_design': 1,
              'date_of_birth': birthday_for_age({'adult':20,'13to17':15,'under13':10}[age]), 'agree_terms': True, 'acknowledge_education': True}
    if age == 'under13':
        values['guardian_email'] = 'guardian@example.com'
    else:
        values['email'] = 'student@example.com'
    return {**values, **extra}


def bearer(result):
    return {'Authorization': 'Bearer ' + result.json()['access_token']}


def test_registration_requires_real_acknowledgments_and_valid_age(client):
    data = payload()
    for key, value in [('date_of_birth', 'unknown'), ('agree_terms', False),
                       ('acknowledge_education', False)]:
        bad = dict(data, **{key: value})
        assert client.post('/auth/register', json=bad).status_code == 422
    for key in ['date_of_birth', 'agree_terms', 'acknowledge_education']:
        bad = dict(data)
        bad.pop(key)
        assert client.post('/auth/register', json=bad).status_code == 422


def test_adult_ready_and_one_of_three_passes(client):
    result = client.post('/auth/register', json=payload())
    assert result.status_code == 200, result.text
    h = bearer(result)
    assert client.get('/auth/status', headers=h).json()['status'] == 'ready'
    assert client.post('/lessons/1/complete', headers=h, json={'answers': {}}).json()['passed'] is False
    from app.lesson_content import load_content_files
    q = load_content_files()[1]['questions'][0]
    complete = client.post('/lessons/1/complete', headers=h,
                           json={'answers': {q['id']: q['answer']}})
    assert complete.status_code == 200
    assert complete.json()['passed'] is True
    assert complete.json()['score'] == 33
    assert client.get('/lessons/2', headers=h).status_code == 200


def test_under13_all_endpoints_locked_and_no_bypass(client, db):
    result = client.post('/auth/register', json=payload('under13'))
    assert result.status_code == 200, result.text
    assert 'guardian_token' not in str(result.json())
    h = bearer(result)
    status = client.get('/auth/status', headers=h).json()
    assert status['status'] == 'pending_guardian'
    assert status['guardian_email_sent'] is False
    for method, path, body in [('get','/lessons/path',None),('get','/lessons/1',None),
                               ('get','/sim/state',None),('get','/friends',None),
                               ('get','/videos/manifest',None),('get','/videos/media/1',None),
                               ('post','/lessons/1/complete',{'answers':{}}),
                               ('get','/store',None),('get','/profile/me',None)]:
        response = getattr(client, method)(path, headers=h, **({'json':body} if body is not None else {}))
        assert response.status_code == 403, (method,path,response.text)
    assert client.post('/auth/consent', headers=h, json=payload('adult')).status_code == 409
    stored = db.query(models.UserConsent).first()
    assert stored.guardian_status == 'pending'
    assert stored.guardian_token_hash is None
    assert db.query(models.User).first().email.endswith('@internal.invalid')


def test_real_parent_link_is_email_only_and_single_use(client, monkeypatch, db):
    sent = []
    class FakeSMTP:
        def __init__(self, host, port, timeout): pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def ehlo(self):pass
        def starttls(self):pass
        def login(self,*args):pass
        def send_message(self,message):sent.append(message)
    monkeypatch.setattr(guardian.smtplib, 'SMTP', FakeSMTP)
    monkeypatch.setattr(config, 'FINNVEST_PUBLIC_URL', 'https://learning.example.com')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_HOST', 'smtp.example.com')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_FROM', 'approvals@example.com')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_USER', 'support.finnvest@gmail.com')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_PASSWORD', 'fake-test-app-password')
    result=client.post('/auth/register', json=payload('under13'))
    assert result.status_code == 200, result.text
    h=bearer(result)
    assert result.json()['email_sent'] is True
    assert len(sent)==1
    assert sent[0]['To']=='guardian@example.com'
    assert 'guardian_token_hash' not in result.text
    match = re.search(r'https://learning.example.com/auth/guardian/confirm\?token=\S+',sent[0].get_content())
    assert match
    token=parse_qs(urlsplit(match.group()).query)['token'][0]
    form=client.get('/auth/guardian/confirm',params={'token':token})
    assert 'parent or legal guardian' in form.text
    assert client.get('/lessons/path',headers=h).status_code==403
    assert client.post('/auth/guardian/confirm',data={'token':token}).text.find('not granted')>=0
    approved=client.post('/auth/guardian/confirm',data={'token':token,'approve':'yes'})
    assert 'Approval received' in approved.text
    assert client.post('/auth/guardian/confirm',data={'token':token,'approve':'yes'}).text.find('invalid')>=0
    assert client.get('/auth/status',headers=h).json()['status']=='ready'
    assert client.get('/lessons/path',headers=h).status_code==200
    stored=db.query(models.UserConsent).first()
    assert stored.guardian_token_hash is None
    assert stored.guardian_approved_at is not None


def test_expired_parent_token_does_not_grant_access(client, db):
    result=client.post('/auth/register',json=payload('under13'))
    h=bearer(result)
    consent=db.query(models.UserConsent).first()
    token=guardian.new_token(consent)
    consent.guardian_token_expires_at=models.utcnow()-timedelta(seconds=1)
    db.commit()
    assert 'invalid' in client.post('/auth/guardian/confirm',data={'token':token,'approve':'yes'}).text
    assert client.get('/lessons/path',headers=h).status_code==403


def test_prior_user_requires_consent_but_cannot_change_age_afterward(client, db):
    user=models.User(username='old_user',email='old@example.com',password_hash=security.hash_password('GoodPass123'),card_design=1)
    db.add(user);db.commit()
    token=security.create_token(user.id)
    h={'Authorization':'Bearer '+token}
    assert client.get('/auth/status',headers=h).json()['status']=='needs_audience'
    assert client.post('/auth/audience',headers=h,json={'audience':'child'}).status_code==200
    assert client.get('/sim/state',headers=h).status_code==403
    r=client.post('/auth/consent',json={'date_of_birth':birthday_for_age(15),'agree_terms':True,'acknowledge_education':True},headers=h)
    assert r.status_code==200 and r.json()['status']=='ready'
    assert client.post('/auth/consent',json={'date_of_birth':birthday_for_age(20),'agree_terms':True,'acknowledge_education':True},headers=h).status_code==409


def test_lesson_finny_context_is_public_and_specific(client, auth, monkeypatch):
    from app import chatbot
    captured={}
    def fake(message,history,lesson_context):
        captured['message']=message
        captured['context']=lesson_context
        return {'reply':'Saving means setting money aside.', 'provider':'test'}
    monkeypatch.setattr(chatbot, 'generate_reply',fake)
    result=client.post('/chat',json={'message':'Can you explain that?', 'lesson_id':1},headers=auth)
    assert result.status_code==200, result.text
    assert 'What Is Money?' in captured['context']
    assert 'correct_answer' not in captured['context'].lower() and 'questions:' not in captured['context'].lower()
    assert client.post('/chat',json={'message':'Hello','lesson_id':2},headers=auth).status_code==403
