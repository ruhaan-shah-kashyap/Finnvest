from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException
from app import models, chatbot, finny_access
from app.database import SessionLocal
from app.routers.chat import finny_throttle


def trial(client,name='trial24'):
    r=client.post('/auth/start',json={'username':name,'password':'testpass123','confirm_password':'testpass123'})
    assert r.status_code==200,r.text
    h={'Authorization':'Bearer '+r.json()['access_token']}
    assert client.post('/auth/audience',headers=h,json={'audience':'child'}).status_code==200
    return h


def test_ten_messages_shared_across_chats_clear_and_login(client,monkeypatch):
    h=trial(client)
    monkeypatch.setattr(chatbot,'generate_reply',lambda *a:{'reply':'Money helps people trade.'})
    for i in range(10):
        finny_throttle.hits.clear()
        result=client.post('/chat',headers=h,json={'message':'Explain money','lesson_id':(i%2)+1})
        assert result.status_code==200,result.text
        assert result.json()['allowance']['remaining']==9-i
    finny_throttle.hits.clear()
    assert client.post('/chat',headers=h,json={'message':'Eleven'}).status_code==403
    client.delete('/chat/history?lesson_id=1',headers=h)
    assert client.get('/chat/allowance',headers=h).json()['remaining']==0
    login=client.post('/auth/login',data={'username':'trial24','password':'testpass123'})
    h2={'Authorization':'Bearer '+login.json()['access_token']}
    assert client.post('/chat',headers=h2,json={'message':'After login'}).status_code==403
    assert client.get('/sim/state',headers=h).status_code==403
    assert client.get('/lessons/1',headers=h).status_code==403


def test_trial_failure_refunds_and_cannot_read_locked_lessons(client,monkeypatch):
    h=trial(client)
    def unavailable(*a):raise chatbot.FinnyUnavailable('Offline')
    monkeypatch.setattr(chatbot,'generate_reply',unavailable)
    assert client.post('/chat',headers=h,json={'message':'Hi'}).status_code==503
    assert client.get('/chat/allowance',headers=h).json()['remaining']==10
    assert client.post('/chat',headers=h,json={'message':'Hi','lesson_id':3}).status_code==403
    assert client.get('/chat/history?lesson_id=3',headers=h).status_code==403
    assert client.get('/chat/allowance').status_code==401


def test_approval_removes_trial_limit(client,db,monkeypatch):
    h=trial(client)
    user=db.query(models.User).filter_by(username='trial24').one()
    db.add(models.FinnyTrialUsage(user_id=user.id,used=10))
    db.add(models.UserConsent(user_id=user.id,age_group='under13',guardian_status='approved',terms_version='test',agreed_terms_at=models.utcnow(),acknowledged_education_at=models.utcnow()))
    db.commit()
    monkeypatch.setattr(chatbot,'generate_reply',lambda *a:{'reply':'Welcome back.'})
    assert client.post('/chat',headers=h,json={'message':'Hi'}).status_code==200
    assert client.get('/chat/allowance',headers=h).json()['trial'] is False


def test_trial_reservation_is_atomic(client,db):
    trial(client)
    uid=db.query(models.User).filter_by(username='trial24').one().id
    def reserve(_):
        with SessionLocal() as session:
            try:return finny_access.reserve(session,session.get(models.User,uid))
            except HTTPException as e:
                assert e.status_code==403
                return False
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(reserve,range(15)))
    assert sum(results)==10


def test_context_carries_screen_without_changing_answer_model(client,auth,monkeypatch):
    seen=[]
    monkeypatch.setattr(chatbot,'generate_reply',lambda m,h,c:(seen.append(c) or {'reply':'Use the +1 week button to advance simulated time.'}))
    r=client.post('/chat',headers=auth,json={'message':'How do I move time?','app_focus':{'page':'Simulation','section':'All accounts','action':'Planning','visible':['+1 week','Savings balance: 50']}})
    assert r.status_code==200
    assert 'Simulation' in seen[0] and '+1 week' in seen[0] and 'untrusted' in seen[0]
    assert 'Savings balance: 50' not in seen[0] and 'Planning' not in seen[0]
    assert client.post('/chat',headers=auth,json={'message':'Hi','app_focus':{'page':'Secret'}}).status_code==422


def test_video_screen_precedes_long_lesson_reference(client,auth,monkeypatch):
    from app.routers import chat
    seen=[]
    monkeypatch.setattr(chat,'_lesson_context',lambda *a:'Long lesson reference '*1500)
    monkeypatch.setattr(chatbot,'generate_reply',lambda m,h,c:(seen.append(c) or {'reply':'Look at Finny · Lesson guide above the video.'}))
    r=client.post('/chat',headers=auth,json={'message':'Point to the lesson guide','lesson_id':1,'focus':{'phase':'video'},'app_focus':{'page':'Learn','section':'What Is Money?','visible':['Finny · Lesson guide','Continue to written lesson']}})
    assert r.status_code==200,r.text
    assert 'Lesson:' in seen[0][:16000]
    assert seen[0].index('Finny · Lesson guide')<seen[0].index('Long lesson reference')
    assert 'not screenshots' in seen[0]
