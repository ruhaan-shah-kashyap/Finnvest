from conftest import birthday_for_age
from app import models,chatbot
from pathlib import Path

def make(client,name,track,age):
    r=client.post('/auth/start',json={'username':name,'password':'Strong123abc','confirm_password':'Strong123abc'})
    assert r.status_code==200,r.text
    h={'Authorization':'Bearer '+r.json()['access_token']}
    assert r.json()['consent_status']['status']=='needs_audience'
    assert client.post('/auth/audience',headers=h,json={'audience':track}).status_code==200
    assert client.get('/auth/status',headers=h).json()['audience']==track
    r=client.post('/auth/consent',headers=h,json={'date_of_birth':birthday_for_age(age),'agree_terms':True,'acknowledge_education':True})
    assert r.status_code==200,r.text
    return h,r.json()

def test_dual_track(client,db,monkeypatch):
    adult,status=make(client,'adult_user','adult',32)
    assert status['audience']=='adult'
    kid,status=make(client,'kid_user','child',16)
    assert status['audience']=='child'
    a=client.get('/lessons/path',headers=adult).json(); k=client.get('/lessons/path',headers=kid).json()
    assert sum(len(u['lessons']) for u in a)==75
    assert sum(l['has_content'] for u in a for l in u['lessons'])==75
    assert sum(len(u['lessons']) for u in k)==50
    first=a[0]['lessons'][0]['id']; second=a[0]['lessons'][1]['id']; kidfirst=k[0]['lessons'][0]['id']
    assert client.get('/lessons/'+str(first),headers=kid).status_code==403
    assert client.get('/lessons/'+str(kidfirst),headers=adult).status_code==403
    assert client.get('/lessons/'+str(second),headers=adult).status_code==403
    data=client.get('/lessons/'+str(first),headers=adult).json();assert data['passing_score']==80 and len(data['content']['questions'])==10
    assert client.get('/preview/1?track=adult').json()['lesson_id']==first
    assert client.get('/preview/1').json()['lesson_id']==kidfirst
    assert client.get('/preview/1/video?track=adult').status_code==200
    assert str(first) in client.get('/videos/manifest',headers=adult).json()['videos']
    assert client.get('/videos/media/'+str(first),headers=kid).status_code==403
    assert client.get('/sim/state',headers=adult).json()['weekly_allowance']==1200
    assert client.get('/sim/state',headers=kid).json()['weekly_allowance']==25
    seen=[];monkeypatch.setattr(chatbot,'generate_reply',lambda m,h,c: (seen.append(c) or {'reply':'Example'}))
    assert client.post('/chat',headers=adult,json={'message':'Explain net worth'}).status_code==200
    assert seen[0].startswith('ADULT_FINNY')
    correct={q['id']:q['answer'] for q in db.get(models.Lesson,first).content['questions']}
    assert client.post('/lessons/'+str(first)+'/complete',headers=adult,json={'answers':dict(list(correct.items())[:7])}).json()['passed'] is False
    assert client.post('/lessons/'+str(first)+'/complete',headers=adult,json={'answers':dict(list(correct.items())[:8])}).json()['passed'] is True
    assert client.get('/lessons/'+str(second),headers=adult).status_code==200

def test_age_overrides_selection(client):
    h,status=make(client,'wrong_age','adult',15)
    assert status['audience']=='child'
    assert len(client.get('/lessons/path',headers=h).json()[0]['lessons'])==10
