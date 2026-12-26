import wave
import pytest
from app import chatbot, models, security
from app.routers import chat, voice
from conftest import register


def test_context_includes_examples_practice_focus_without_quiz_keys(client,auth,db,monkeypatch):
    seen=[]
    monkeypatch.setattr(chatbot,'generate_reply',lambda m,h,c: (seen.append(c) or {'reply':'A helpful explanation.'}))
    lesson=db.get(models.Lesson,1)
    response=client.post('/chat',headers=auth,json={'lesson_id':1,'message':'Explain this step','focus':{'phase':'practice','index':0}})
    assert response.status_code==200,response.text
    assert lesson.content['example'] in seen[-1]
    assert lesson.content['summary'] in seen[-1]
    assert 'Barter hits a dead end' in seen[-1]
    assert 'Current simulation:' in seen[-1]
    assert 'correct_answer' not in seen[-1] and '"answer"' not in seen[-1]
    response=client.post('/chat',headers=auth,json={'lesson_id':1,'message':'Explain the idea','focus':{'phase':'questions','index':0}})
    assert 'do not choose the quiz answer' in seen[-1]
    assert client.post('/chat',headers=auth,json={'lesson_id':50,'message':'Explain this'}).status_code==403


def test_every_lesson_context_covers_written_material(db):
    for lesson in db.query(models.Lesson).all():
        context=chat._lesson_context(lesson)
        assert lesson.title in context
        assert lesson.content, f"Lesson {lesson.global_order} is missing written content"
        assert lesson.content['example'] in context
        assert lesson.content['summary'] in context
        for section in lesson.content['sections']:assert section['body'] in context
        assert len(context)<=16000


def test_context_accepts_only_known_numeric_simulation_inputs(db):
    lesson=db.query(models.Lesson).filter_by(global_order=5).one()
    context=chat._lesson_context(lesson,chat.LessonFocus(phase='practice',index=0,values={'price1':6,'secret_account':1234}))
    assert '"price1": 6.0' in context
    assert 'secret_account' not in context


def test_voice_authenticated_owned_uses_saved_reply(client,auth,monkeypatch):
    voice.voice_throttle.hits.clear()
    monkeypatch.setattr(chatbot,'generate_reply',lambda *args:{'reply':'Save a little each week.'})
    monkeypatch.setattr(voice,'installed_voices',lambda:[{'id':'Samantha','name':'Samantha','language':'en-US'}])
    spoken=[]
    monkeypatch.setattr(voice,'synthesize',lambda text,name:(spoken.append((text,name)) or (b'RIFF-test-audio',[{'start':0,'end':1,'text':text}])))
    assert client.get('/chat/voices').status_code==401
    assert client.get('/chat/voices',headers=auth).json()['default']=='Samantha'
    result=client.post('/chat',headers=auth,json={'message':'Saving?'}).json()
    url=f"/chat/{result['response_id']}/speech"
    assert client.post(url,headers=auth,json={'voice':'Not installed'}).status_code==422
    other=register(client,'other_voice')
    assert client.post(url,headers=other,json={'voice':'Samantha'}).status_code==404
    response=client.post(url,headers=auth,json={'voice':'Samantha','text':'Do not speak arbitrary client text'})
    assert response.status_code==200 and response.json()['mime_type']=='audio/wav'
    assert response.json()['cues'][0]['text']=='Save a little each week.'
    assert response.headers['cache-control']=='no-store'
    assert spoken==[('Save a little each week.','Samantha')]
    monkeypatch.setattr(voice,'synthesize',lambda *args: (_ for _ in ()).throw(ValueError('empty')))
    assert client.post(url,headers=auth,json={'voice':'Samantha'}).status_code==503


def test_voice_trial_does_not_unlock_other_features(client,db):
    user=models.User(username='pendingvoice',email='pending@example.invalid',password_hash='unused',card_design=1)
    db.add(user);db.flush()
    db.add(models.UserConsent(user_id=user.id,age_group='under13',terms_version='test',guardian_status='pending',agreed_terms_at=models.utcnow(),acknowledged_education_at=models.utcnow()))
    db.commit()
    h={'Authorization':'Bearer '+security.create_token(user.id)}
    assert client.get('/chat/voices',headers=h).status_code==200
    assert client.get('/sim/state',headers=h).status_code==403
    assert client.post('/chat/1/speech',headers=h,json={'voice':'Samantha'}).status_code==404


def test_synthesis_rejects_empty_wav_uses_isolated_worker(monkeypatch):
    import io, json
    from types import SimpleNamespace
    from app.voice_worker import clean_text
    seen=[]
    def fake_run(args,**kwargs):
        seen.append((args,kwargs))
        data=io.BytesIO()
        with wave.open(data,'wb') as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000)
        import base64
        return SimpleNamespace(stdout=json.dumps({'audio':base64.b64encode(data.getvalue()).decode(),'cues':[]}).encode())
    monkeypatch.setattr(voice.subprocess,'run',fake_run)
    with pytest.raises(ValueError):voice.synthesize('Hello Finny.','af_heart')
    args,kwargs=seen[0]
    assert 'shell' not in kwargs
    assert args[0].endswith('.venv-voice/bin/python') and args[1].endswith('app/voice_worker.py')
    assert json.loads(kwargs['input'])=={'text':'Hello Finny.','voice':'af_heart'}
    assert clean_text('[[rate 999]] Hello `Finny`.')=='Hello Finny.'
    assert clean_text('Read [this](https://example.com) **first**.')=='Read this first.'


def test_natural_voices_missing_setup_is_explicit(client,auth,monkeypatch,tmp_path):
    monkeypatch.setattr(voice,'VOICE_PYTHON',tmp_path/'missing')
    result=client.get('/chat/voices',headers=auth).json()
    assert result['voices']==[] and result['default'] is None
    assert 'SETUP-FINNY-VOICE-MAC.command' in result['message']
