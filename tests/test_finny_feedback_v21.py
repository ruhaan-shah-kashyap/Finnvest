"""Finny persistence, accuracy votes, recurring five-exchange check-ins and isolation."""
from app import chatbot, models, config, guardian
from conftest import register


def fake_reply(message, history, lesson_context):
    return {'reply': f'Finny explains: {message}', 'provider': 'test-local-model'}


def test_server_stores_conversation_and_accuracy_after_refresh(client, auth, monkeypatch):
    monkeypatch.setattr(chatbot, 'generate_reply', fake_reply)
    first = client.post('/chat', json={'message': 'What is interest?'}, headers=auth)
    assert first.status_code == 200, first.text
    answer = first.json()
    assert answer['message_count'] == 1 and answer['response_id'] > 0
    assert answer['ask_conversation_feedback'] is False
    voted = client.post(f"/chat/{answer['response_id']}/accuracy",
                        json={'accurate': False}, headers=auth)
    assert voted.status_code == 200 and voted.json()['accurate'] is False
    history = client.get('/chat/history', headers=auth).json()
    assert len(history['exchanges']) == 1
    assert history['exchanges'][0]['accurate'] is False
    assert history['exchanges'][0]['reply'].startswith('Finny explains')
    # New request/cookie-less client still sees SQL-persisted messages after login.
    fresh_token = client.post('/auth/login', data={'username': 'ra_test', 'password': 'goodpass123'}).json()['access_token']
    h = {'Authorization': 'Bearer ' + fresh_token}
    assert client.get('/chat/history', headers=h).json()['exchanges'] == history['exchanges']
    # Response ownership is enforced, not merely hidden by the browser.
    other = register(client, 'other_user')
    assert client.post(f"/chat/{answer['response_id']}/accuracy", json={'accurate': True}, headers=other).status_code == 404
    assert client.get('/chat/history', headers=other).json()['exchanges'] == []


def test_every_five_successful_replies_prompts_survey_and_saves_choice(client, auth, monkeypatch):
    monkeypatch.setattr(chatbot, 'generate_reply', fake_reply)
    for i in range(1, 6):
        r = client.post('/chat', json={'message': f'Question {i}'}, headers=auth)
        assert r.status_code == 200, r.text
        assert r.json()['message_count'] == i
        assert r.json()['ask_conversation_feedback'] is (i == 5)
    assert client.post('/chat/conversation-feedback', json={'milestone': 10, 'rating': 'great'}, headers=auth).status_code == 409
    assert client.post('/chat/conversation-feedback', json={'milestone': 3, 'rating': 'great'}, headers=auth).status_code == 422
    vote = client.post('/chat/conversation-feedback', json={'milestone': 5, 'rating': 'okay'}, headers=auth)
    assert vote.status_code == 200, vote.text
    history = client.get('/chat/history', headers=auth).json()
    assert history['message_count'] == 5
    assert history['conversation_feedback'] == [{'milestone': 5, 'rating': 'okay'}]
    assert client.post('/chat/conversation-feedback', json={'milestone': 5, 'rating': 'great'}, headers=auth).json()['rating'] == 'great'
    assert len(client.get('/chat/history', headers=auth).json()['conversation_feedback']) == 1
    assert client.delete('/chat/history', headers=auth).json()['cleared']
    remaining=client.get('/chat/history', headers=auth).json()
    assert {k:remaining[k] for k in ('exchanges','message_count','conversation_feedback')} == {'exchanges': [], 'message_count': 0, 'conversation_feedback': []}
    assert remaining['allowance']['trial'] is False


def test_separate_lesson_history_and_unavailable_model_does_not_fake_reply(client, auth, monkeypatch):
    monkeypatch.setattr(chatbot, 'generate_reply', fake_reply)
    general = client.post('/chat', json={'message': 'general'}, headers=auth).json()
    lesson = client.post('/chat', json={'message': 'lesson-specific', 'lesson_id': 1}, headers=auth).json()
    assert general['response_id'] != lesson['response_id']
    assert client.get('/chat/history', headers=auth).json()['message_count'] == 1
    assert client.get('/chat/history?lesson_id=1', headers=auth).json()['message_count'] == 1
    assert client.get('/chat/history?lesson_id=2', headers=auth).status_code == 403
    def down(*args):
        raise chatbot.FinnyUnavailable('Ollama not running')
    monkeypatch.setattr(chatbot, 'generate_reply', down)
    r = client.post('/chat', json={'message': 'will fail'}, headers=auth)
    assert r.status_code == 503
    assert client.get('/chat/history', headers=auth).json()['message_count'] == 1
    client.delete('/chat/history?lesson_id=1', headers=auth)
    assert client.get('/chat/history', headers=auth).json()['message_count'] == 1


def test_guardian_email_not_falsely_configured_without_gmail_app_password(monkeypatch):
    monkeypatch.setattr(config, 'FINNVEST_SMTP_HOST', 'smtp.gmail.com')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_USER', 'support.finnvest@gmail.com')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_FROM', 'Finnvest Support <support.finnvest@gmail.com>')
    monkeypatch.setattr(config, 'FINNVEST_SMTP_PASSWORD', '')
    monkeypatch.setattr(config, 'FINNVEST_PUBLIC_URL', 'https://finnvest.example')
    assert guardian.can_send() is False
