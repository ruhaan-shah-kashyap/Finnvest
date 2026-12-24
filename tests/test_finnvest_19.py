"""1.9: persistence, real registered friendships and mocked multi-provider Finny."""
import sqlite3
from unittest.mock import patch
from conftest import register
from app import config, security, chatbot
from app.database import SessionLocal, engine
from app.models import User, Friendship


def test_registration_saves_hash_and_login_persists(client):
    register(client, "saver_19", "SafePass4321")
    with SessionLocal() as db:
        user = db.query(User).filter_by(username="saver_19").one()
        assert user.password_hash != "SafePass4321"
        assert security.verify_password("SafePass4321", user.password_hash)
        userid = user.id
    # A new SQLAlchemy connection reads the same account after the request is done.
    engine.dispose()
    with SessionLocal() as another_connection:
        assert another_connection.get(User, userid).username == "saver_19"
    response = client.post('/auth/login', data={'username':'SAVER_19','password':'SafePass4321'})
    assert response.status_code == 200
    assert client.get('/profile/me', headers={'Authorization':'Bearer '+response.json()['access_token']}).json()['username']=='saver_19'


def test_live_friend_search_and_relationship_persistence(client):
    alice=register(client,'alicia19')
    bob=register(client,'bobster19')
    search=client.get('/friends/search?query=BOB',headers=alice)
    assert search.status_code==200
    assert search.json()==[{'username':'bobster19','status':'available'}]
    assert client.get('/friends/search?query=bo',headers=bob).json()==[]
    assert client.post('/friends/request/BOBSTER19',headers=alice).status_code==200
    assert client.get('/friends/search?query=bob',headers=alice).json()[0]['status']=='sent'
    request=client.get('/friends/requests',headers=bob).json()[0]['request_id']
    assert client.post(f'/friends/accept/{request}',headers=bob).status_code==200
    engine.dispose()
    with SessionLocal() as db:
        assert db.get(Friendship,request).status=='accepted'
    assert [f['username'] for f in client.get('/friends',headers=alice).json()]==['bobster19']
    assert client.get('/friends/search?query=bob',headers=alice).json()[0]['status']=='friends'
    assert client.get('/friends/search?query=bo',headers={}).status_code==401
    assert client.delete('/friends/bobster19',headers=alice).status_code==200
    assert client.get('/friends',headers=alice).json()==[]


def test_finny_status_offline_and_no_api_keys_needed(client, auth, monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'fusion')
    monkeypatch.setattr(chatbot, '_installed', lambda: None)
    result = client.get('/chat/status', headers=auth)
    assert result.status_code == 200
    assert result.json()['available'] is False
    assert 'Ollama' in result.json()['message']
    assert client.get('/chat/status').status_code == 401
    result = client.post('/chat', json={'message':'What is a budget?'}, headers=auth)
    assert result.status_code == 503
    assert 'Ollama' in result.json()['detail']


def test_finny_fusion_warns_if_missing_any_model(client, auth, monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'fusion')
    monkeypatch.setattr(chatbot, '_installed', lambda: {'gpt-oss:20b', 'qwen3:8b'})
    status = client.get('/chat/status', headers=auth)
    assert status.status_code == 200
    assert status.json()['missing'] == ['deepseek-r1:8b']
    assert status.json()['available'] is False
    assert 'deepseek-r1:8b' in status.json()['message']
    assert client.post('/chat', json={'message':'What is saving?'}, headers=auth).status_code == 503


def test_finny_fusion_calls_only_local_ollama_for_three_drafts_and_synthesis(client, auth, monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'fusion')
    monkeypatch.setattr(chatbot, '_installed', lambda: set(config.FINNY_FUSION_MODELS.values()))
    calls = []
    def fake_local(path, payload=None, timeout=10):
        calls.append((path,payload,timeout))
        return {'message': {'content': 'Teaching ' + payload['model']}}
    monkeypatch.setattr(chatbot, '_local_request', fake_local)
    result = client.post('/chat', json={'message':'Explain interest.'}, headers=auth)
    assert result.status_code == 200, result.text
    reply=result.json()
    assert reply['mode'] == 'local-fusion'
    assert reply['provider'] == 'fusion'
    assert reply['contributors'] == ['qwen','deepseek','openai']
    assert reply['reply'] == 'Teaching gpt-oss:20b'
    assert [x[1]['model'] for x in calls] == ['qwen3:8b','deepseek-r1:8b','gpt-oss:20b','gpt-oss:20b']
    assert all(x[0] == '/api/chat' for x in calls)
    assert all(x[1]['stream'] is False for x in calls)
    assert [x[1]['keep_alive'] for x in calls] == [0, 0, '5m', 0]
    assert 'Student question:' in calls[-1][1]['messages'][-1]['content']
    assert 'deepseek' in calls[-1][1]['messages'][-1]['content']
    assert 'qwen' in calls[-1][1]['messages'][-1]['content']
    assert 'Teaching' in calls[-1][1]['messages'][-1]['content']
    assert all('http' not in path for path,_,__ in calls)
    # Reject excessive history just like prior versions.
    assert client.post('/chat',json={'message':'hello','history':[{'role':'user','content':'x'}]*7},headers=auth).status_code == 422


def test_finny_fusion_failure_does_not_claim_all_models_participated(client, auth, monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'fusion')
    monkeypatch.setattr(chatbot, '_installed', lambda: set(config.FINNY_FUSION_MODELS.values()))
    calls=[]
    def fake_local(path,payload=None,timeout=10):
        calls.append(payload['model'])
        if payload['model']=='deepseek-r1:8b':
            raise chatbot.FinnyUnavailable('fake offline failure')
        return {'message': {'content': 'example'}}
    monkeypatch.setattr(chatbot, '_local_request', fake_local)
    reply=client.post('/chat',json={'message':'What is money?'},headers=auth)
    assert reply.status_code == 503
    assert 'deepseek' in reply.json()['detail']
    assert calls == ['qwen3:8b','deepseek-r1:8b']


def test_finny_local_single_model_and_private_context(client,auth,monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'ollama')
    monkeypatch.setattr(chatbot, '_installed', lambda: {config.FINNY_MODEL_IDS['ollama']})
    captured=[]
    def fake_local(path,payload=None,timeout=10):
        captured.append(payload)
        return {'message': {'content':'A budget is a plan.'}}
    monkeypatch.setattr(chatbot, '_local_request', fake_local)
    reply=client.post('/chat',json={'message':'What is a budget?'},headers=auth)
    assert reply.status_code == 200
    assert reply.json()['provider']=='ollama'
    assert reply.json()['reply']=='A budget is a plan.'
    assert len(captured)==1
    assert len(captured[0]['messages'])==2
    assert all('password' not in m['content'].lower() or m['role']=='system' for m in captured[0]['messages'])


def test_local_only_backend_contains_no_hosted_provider_calls():
    from pathlib import Path
    source = Path(chatbot.__file__).read_text(encoding='utf-8')
    assert 'api.openai.com' not in source
    assert 'api.anthropic.com' not in source
    assert 'api.deepseek.com' not in source
    assert config.FINNY_OLLAMA_URL == 'http://127.0.0.1:11434'
