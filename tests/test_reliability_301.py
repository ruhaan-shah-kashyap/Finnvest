"""Integration tests for the complete installation, on verified disposable fixtures only."""
from app import models
from test_adult_track import make

def test_material_gap_and_server_authorization_agree(client, db):
    headers, _ = make(client, "release_gap_fixture", "adult", 25)
    path = client.get("/lessons/path", headers=headers).json()
    first, second, third = [item["id"] for item in path[0]["lessons"][:3]]
    for lesson_id in (first, second):
        lesson = db.get(models.Lesson, lesson_id)
        answers = {q["id"]: q["answer"] for q in lesson.content["questions"]}
        response = client.post(f"/lessons/{lesson_id}/complete", headers=headers, json={"answers":answers})
        assert response.status_code == 200 and response.json()["passed"]
    assert client.get(f"/lessons/{third}", headers=headers).status_code == 200
    lesson = db.get(models.Lesson, first)
    original = lesson.content
    try:
        lesson.content = {}
        db.commit()
        path = client.get("/lessons/path", headers=headers).json()
        assert [item["state"] for item in path[0]["lessons"][:3]] == ["locked","completed","locked"]
        assert client.get(f"/lessons/{first}", headers=headers).status_code == 409
        assert client.get(f"/lessons/{second}", headers=headers).status_code == 200
        assert client.get(f"/lessons/{third}", headers=headers).status_code == 403
        assert client.get(f"/notes/{third}", headers=headers).status_code == 403
    finally:
        db.get(models.Lesson, first).content = original
        db.commit()
    assert client.get(f"/lessons/{third}", headers=headers).status_code == 200

def test_strict_guardian_and_note_api(client):
    response = client.get("/auth/guardian/confirm")
    assert "default-src 'none'" in response.headers["content-security-policy"]
    assert "base-uri 'none'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"
    headers, _ = make(client, "release_note_fixture", "adult", 25)
    lesson_id = client.get("/lessons/path", headers=headers).json()[0]["lessons"][0]["id"]
    for revision in (True, "0", 0.25):
        assert client.put(f"/notes/{lesson_id}", headers=headers, json={"text":"fixture","revision":revision}).status_code == 422
    assert client.get(f"/notes/{lesson_id}", headers=headers).json() == {"text":"","revision":0}
