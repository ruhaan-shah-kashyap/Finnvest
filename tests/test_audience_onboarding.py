from conftest import birthday_for_age
from app import models

def test_required_choice_after_signup_and_resume(client,db):
    payload={'username':'after_signup','password':'Example123','confirm_password':'Example123'}
    result=client.post('/auth/start',json=payload)
    assert result.status_code==200
    status=result.json()['consent_status']
    assert status['status']=='needs_audience' and status['audience'] is None
    assert db.query(models.AccountAudience).count()==0
    h={'Authorization':'Bearer '+result.json()['access_token']}
    consent={'date_of_birth':birthday_for_age(30),'agree_terms':True,'acknowledge_education':True}
    assert client.post('/auth/consent',headers=h,json=consent).status_code==409
    assert client.post('/chat',headers=h,json={'message':'Hello'}).status_code==403
    assert client.get('/lessons/path',headers=h).status_code==403
    login=client.post('/auth/login',data={'username':payload['username'],'password':payload['password']})
    h={'Authorization':'Bearer '+login.json()['access_token']}
    assert client.get('/auth/status',headers=h).json()['status']=='needs_audience'
    assert client.post('/auth/audience',headers=h,json={'audience':'other'}).status_code==422
    assert client.post('/auth/audience',headers=h,json={'audience':'adult'}).json()['audience']=='adult'
    assert client.get('/auth/status',headers=h).json()['status']=='needs_consent'
    assert client.post('/auth/consent',headers=h,json=consent).json()['status']=='ready'
    assert client.post('/auth/audience',headers=h,json={'audience':'child'}).status_code==409
    assert client.get('/auth/status',headers=h).json()['audience']=='adult'


def test_start_never_preselects_audience(client):
    result=client.post('/auth/start',json={'username':'no_skip','password':'Example123','confirm_password':'Example123','audience':'adult'})
    assert result.status_code==200
    assert result.json()['consent_status']['status']=='needs_audience'
    assert result.json()['consent_status']['audience'] is None


def test_confirmation_required_and_matches(client,db):
    body={'username':'confirm_test','password':'Example123'}
    assert client.post('/auth/start',json=body).status_code==422
    assert client.post('/auth/start',json={**body,'confirm_password':'Different123'}).status_code==422
    assert db.query(models.User).filter_by(username='confirm_test').first() is None
    assert client.post('/auth/start',json={**body,'confirm_password':'Example123'}).status_code==200
