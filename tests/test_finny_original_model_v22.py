"""Check original 3-model Finny Fusion THROUGH the live auth/chat API.

Mock only the HTTP transport to local Ollama; keep status selection, prompts,
4 model inferences, persistence and rating endpoints real.  This catches
incompatibilities hidden by earlier tests that mocked generate_reply itself.
"""
from app import chatbot, config


def test_original_fusion_four_local_calls_and_saved_feedback(client, auth, monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'fusion')
    seen = []
    names = set(config.FINNY_FUSION_MODELS.values())

    def local_ollama(path, payload=None, timeout=10):
        if path == '/api/tags':
            return {'models': [{'name': name} for name in names]}
        assert path == '/api/chat'
        assert payload['model'] in names
        assert payload['stream'] is False
        assert payload['messages'][0]['role'] == 'system'
        assert sum(m['role'] == 'system' for m in payload['messages']) == 1
        seen.append(payload)
        return {'message': {'role': 'assistant', 'content': 'A budget helps you plan spending.'}}

    monkeypatch.setattr(chatbot, '_local_request', local_ollama)
    assert client.get('/chat/status', headers=auth).json()['available'] is True
    normal = client.post('/chat', json={'message': 'What is a budget?'}, headers=auth)
    assert normal.status_code == 200, normal.text
    assert normal.json()['mode'] == 'local-fusion'
    assert normal.json()['contributors'] == ['qwen', 'deepseek', 'openai']
    assert len(seen) == 4  # three independent models + synthesis
    assert seen[0]['messages'][-1]['content'] == 'What is a budget?'
    assert 'Reference material for this Finnvest lesson' not in seen[0]['messages'][0]['content']
    assert client.get('/chat/history', headers=auth).json()['message_count'] == 1
    accuracy = client.post(f"/chat/{normal.json()['response_id']}/accuracy",
                           json={'accurate': True}, headers=auth)
    assert accuracy.status_code == 200

    seen.clear()
    lesson = client.post('/chat', json={'message': 'Explain this lesson', 'lesson_id': 1}, headers=auth)
    assert lesson.status_code == 200, lesson.text
    assert len(seen) == 4
    assert 'Reference material for this Finnvest lesson' in seen[0]['messages'][0]['content']
    assert sum(m['role'] == 'system' for m in seen[0]['messages']) == 1
    assert client.get('/chat/history?lesson_id=1', headers=auth).json()['message_count'] == 1
    # Lesson conversations and general conversations remain separate.
    assert client.get('/chat/history', headers=auth).json()['message_count'] == 1


def test_local_ollama_failure_retains_database_consistency(client, auth, monkeypatch):
    monkeypatch.setattr(config, 'FINNY_PROVIDER', 'fusion')
    names = set(config.FINNY_FUSION_MODELS.values())

    def local_ollama(path, payload=None, timeout=10):
        if path == '/api/tags':
            return {'models': [{'name': name} for name in names]}
        raise chatbot.FinnyUnavailable('Local model failed to generate')

    monkeypatch.setattr(chatbot, '_local_request', local_ollama)
    result = client.post('/chat', json={'message': 'Hi Finny'}, headers=auth)
    assert result.status_code == 503
    assert client.get('/chat/history', headers=auth).json()['message_count'] == 0
