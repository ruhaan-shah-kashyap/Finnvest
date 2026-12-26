import pytest
from app import config, models
from app.lesson_content import LessonContent, load_content_files
from conftest import register

QUESTIONS = {"intro": "hi", "questions": [
    {"id": "q1", "type": "multiple_choice", "prompt": "a?", "choices": ["x", "y"], "answer": 1, "explanation": "because"},
    {"id": "q2", "type": "multiple_choice", "prompt": "b?", "choices": ["x", "y", "z"], "answer": 2, "explanation": ""},
]}


def set_content(db, global_order, content):
    l = db.query(models.Lesson).filter_by(global_order=global_order).first()
    l.content = content
    db.commit()
    return l.id


def test_path_starts_with_first_lesson_current(client, auth):
    path = client.get("/lessons/path", headers=auth).json()
    assert len(path) == 5 and all(len(u["lessons"]) == 10 for u in path)
    assert path[0]["lessons"][0]["state"] == "current"
    assert path[0]["lessons"][1]["state"] == "locked"


def test_cannot_skip_ahead(client, auth):
    assert client.get("/lessons/2", headers=auth).status_code == 403
    assert client.post("/lessons/2/complete", json={}, headers=auth).status_code == 403


def test_real_lesson_content_is_required_and_rewards_completion(client, auth):
    lesson = client.get('/lessons/1', headers=auth).json()
    assert len(lesson['content']['sections']) == 3
    assert lesson['content']['example']
    assert len(lesson['content']['questions']) == 3
    # Missing answers do not complete a lesson.
    response = client.post('/lessons/1/complete', json={}, headers=auth).json()
    assert response['passed'] is False and response['score'] == 0


def test_lessons_contain_topic_specific_explanations(client, auth):
    path = client.get('/lessons/path',headers=auth).json()
    assert path[0]['lessons'][0]['title'] == 'What Is Money?'
    first = client.get('/lessons/1',headers=auth).json()
    assert 'barter' in first['content']['sections'][0]['body'].lower()


def test_client_cannot_send_a_score(client, auth, db):
    set_content(db, 1, QUESTIONS)
    r = client.post("/lessons/1/complete", json={"score": 100}, headers=auth).json()
    assert r["passed"] is False and r["score"] == 0  # extra field ignored, no answers = 0


def test_answers_never_leak_in_get(client, auth, db):
    lid = set_content(db, 1, QUESTIONS)
    body = client.get(f"/lessons/{lid}", headers=auth).text
    assert "answer" not in body and "because" not in body and "prompt" in body


def test_fail_then_pass(client, auth, db):
    lid = set_content(db, 1, QUESTIONS)
    fail = client.post(f"/lessons/{lid}/complete", json={"answers": {"q1": 0, "q2": 0}}, headers=auth).json()
    assert fail["passed"] is False and fail["score"] == 0
    assert "correct_answer" not in str(fail)
    assert client.get("/profile/me", headers=auth).json()["xp"] == 0
    ok = client.post(f"/lessons/{lid}/complete", json={"answers": {"q1": 1, "q2": 2}}, headers=auth).json()
    assert ok["passed"] and ok["score"] == 100 and ok["xp_gained"] == 20
    assert "perfect" in [b["code"] for b in ok["new_badges"]]
    assert ok["feedback"][0]["correct_answer"] == 1


def correct_answers(num):
    return {q['id']:q['answer'] for q in load_content_files()[num]['questions']}


def test_replay_gives_no_extra_rewards(client, auth):
    answers = correct_answers(1)
    result = client.post('/lessons/1/complete',json={'answers':answers},headers=auth).json()
    assert result['passed'] and result['xp_gained'] > 0
    again = client.post('/lessons/1/complete',json={'answers':answers},headers=auth).json()
    assert again['xp_gained'] == 0 and again['cash_gained'] == 0


def test_finishing_unit_awards_badge_and_streak(client, auth):
    for lid in range(1,11):
        r = client.post(f'/lessons/{lid}/complete',json={'answers':correct_answers(lid)},headers=auth).json()
        assert r['passed']
    assert 'unit_1' in [b['code'] for b in r['new_badges']]
    badges = {b['code']:b['earned'] for b in client.get('/badges',headers=auth).json()}
    assert badges['unit_1'] and badges['first_steps'] and not badges['unit_5']
    assert client.get('/profile/me',headers=auth).json()['streak'] == 1


def test_content_schema_validation():
    with pytest.raises(Exception):
        LessonContent.model_validate({"questions": [{"id": "q", "prompt": "p", "choices": ["a", "b"], "answer": 5}]})
    with pytest.raises(Exception):
        LessonContent.model_validate({"questions": []})
    assert len(load_content_files()) == 50  # full original curriculum loaded
