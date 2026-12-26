"""Real installed-app regression tests; run only with verified disposable fixtures."""
from app import chatbot
from test_adult_track import make

def test_operational_and_public_routes(client):
    for url in ("/livez","/healthz"):
        response=client.get(url)
        assert response.status_code==200 and response.json()=={"status":"ok"}
        assert response.headers["cache-control"]=="no-store"
    page=client.get("/educators")
    assert page.status_code==200 and "Classroom toolkit" in page.text
    assert "default-src 'none'" in page.headers["content-security-policy"]

def test_reference_grounding_and_private_insights(client,monkeypatch):
    headers,_=make(client,"release400_fixture","adult",25)
    contexts=[]
    monkeypatch.setattr(chatbot,"generate_reply",lambda message,history,context:(contexts.append(context) or {"reply":"A budget assigns available money to uses."}))
    result=client.post("/chat",headers=headers,json={"message":"Explain budget", "app_focus":{"page":"Insights","section":"private fixture","visible":["private amount fixture"]}})
    assert result.status_code==200
    assert "Editorial financial-literacy reference" in contexts[0]
    assert "Insights" in contexts[0] and "private amount fixture" not in contexts[0] and "private fixture" not in contexts[0]
    assert client.delete("/chat/history",headers=headers).json()["cleared"]
    assert client.get("/chat/history",headers=headers).json()["exchanges"]==[]
