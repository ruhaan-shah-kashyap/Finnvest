import pytest
from pydantic import ValidationError
from app.routers.simulation import TradeIn
from app import chatbot

@pytest.mark.parametrize('shares', ['0.00001', '0', '-1', 'NaN', 'Infinity', '1.12345'])
def test_invalid_trade_precision(shares):
    with pytest.raises(ValidationError):
        TradeIn(symbol='TEST', shares=shares, side='buy')

def test_minimum_trade():
    assert float(TradeIn(symbol='TEST', shares='0.0001', side='buy').shares) == 0.0001

@pytest.mark.parametrize('origin', ['https://example.org', 'http://127.0.0.1.example.org', 'http://user@localhost:11434'])
def test_nonlocal_ai_rejected(monkeypatch, origin):
    monkeypatch.setattr(chatbot.config, 'FINNY_OLLAMA_URL', origin)
    with pytest.raises(chatbot.FinnyUnavailable):
        chatbot._local_request('/api/tags')

def test_privacy_headers(client):
    response = client.get('/play')
    assert response.headers['Cache-Control'] == 'no-store'
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
