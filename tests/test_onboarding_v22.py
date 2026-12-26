from conftest import birthday_for_age
from app import models, guardian


def start(client, name='starter'):
    r=client.post('/auth/start',json={'username':name,'password':'strongpass123','confirm_password':'strongpass123'})
    assert r.status_code==200,r.text
    h={'Authorization':'Bearer '+r.json()['access_token']}
    assert r.json()['consent_status']['status']=='needs_audience'
    assert client.post('/auth/audience',headers=h,json={'audience':'child'}).status_code==200
    return h


def test_signup_does_not_assume_consent_and_survives_login(client, db):
    h=start(client)
    assert db.query(models.UserConsent).count()==0
    assert client.get('/auth/status',headers=h).json()['status']=='needs_consent'
    for path in ('/profile/me','/lessons/1','/sim/state'):
        assert client.get(path,headers=h).status_code==403
    assert client.post('/auth/login',data={'username':'starter','password':'strongpass123'}).status_code==200
    assert client.post('/auth/start',json={'username':'STARTER','password':'strongpass123','confirm_password':'strongpass123'}).status_code==400


def test_two_previews_only_without_progress_changes(client, db):
    for number in (1,2):
        r=client.get('/preview/'+str(number));assert r.status_code==200
        q=r.json()['content']['questions'][0]
        assert 'answer' not in q
        assert client.post(f'/preview/{number}/check',json={'question_id':q['id'],'choice':0}).status_code==200
    for path in ('/preview/3','/preview/3/video','/preview/0','/preview/51'):
        assert client.get(path).status_code==404
    assert client.post('/preview/3/check',json={'question_id':'q2','choice':0}).status_code==404
    assert db.query(models.LessonProgress).count()==0
    assert db.query(models.User).count()==0


def test_finish_signup_requires_explicit_terms_without_email(client):
    h=start(client)
    body={'date_of_birth':birthday_for_age(20),'agree_terms':False,'acknowledge_education':True}
    assert client.post('/auth/consent',headers=h,json=body).status_code==422
    body['agree_terms']=True
    assert client.post('/auth/consent',headers=h,json=body).status_code==200
    assert client.get('/profile/me',headers=h).json()['email'] is None
    assert client.get('/lessons/1',headers=h).status_code==200
    assert client.get('/lessons/3',headers=h).status_code==403


def test_under13_stays_gated_but_can_preview_when_mail_unconfigured(client, monkeypatch, db):
    monkeypatch.setattr(guardian,'can_send',lambda:False)
    h=start(client)
    r=client.post('/auth/consent',headers=h,json={'date_of_birth':birthday_for_age(10),'agree_terms':True,'acknowledge_education':True,'guardian_email':'parent@example.com'})
    assert r.status_code==200,r.text
    assert r.json()['status']=='pending_guardian'
    assert r.json()['guardian_email_sent'] is False
    assert client.get('/auth/email-status').json()=={'configured':False}
    assert client.get('/preview/2',headers=h).status_code==200
    assert client.get('/lessons/1',headers=h).status_code==403
    assert client.get('/chat/allowance',headers=h).json()['remaining']==10
    assert db.query(models.User).first().email.endswith('@internal.invalid')
