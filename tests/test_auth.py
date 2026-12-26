from conftest import birthday_for_age
from conftest import register


def test_register_login_and_profile(client):
    h = register(client)
    me = client.get("/profile/me", headers=h).json()
    assert me["username"] == "ra_test" and me["xp"] == 0
    r = client.post("/auth/login", data={"username": "RA_TEST", "password": "goodpass123"})
    assert r.status_code == 200  # usernames are case-insensitive


def test_duplicates_rejected_case_insensitively(client):
    register(client)
    r = client.post("/auth/register", json={"username": "Ra_Test", "email": "other@ex.com",
                                            "password": "goodpass123", "confirm_password": "goodpass123", "card_design": 1,
                                            "date_of_birth": birthday_for_age(20), "agree_terms": True, "acknowledge_education": True})
    assert r.status_code == 400


def test_weak_passwords_rejected(client):
    for pw in ("short1", "alllettersonly", "123456789", "password1"):
        r = client.post("/auth/register", json={"username": "weak", "email": "w@ex.com",
                                                "password": pw, "confirm_password": pw, "card_design": 1,
                                            "date_of_birth": birthday_for_age(20), "agree_terms": True, "acknowledge_education": True})
        assert r.status_code == 422, pw


def test_login_throttle(client):
    register(client)
    for _ in range(5):
        assert client.post("/auth/login", data={"username": "ra_test", "password": "nope"}).status_code == 401
    assert client.post("/auth/login", data={"username": "ra_test", "password": "goodpass123"}).status_code == 429


def test_protected_routes_need_token(client):
    assert client.get("/profile/me").status_code == 401
    assert client.get("/sim/state", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_bad_card_design_is_400(client, auth):
    assert client.put("/profile/card-design/9", headers=auth).status_code == 400


def test_confirm_password_is_required_and_must_match(client):
    body = {"username": "tester123", "email": "tester123@ex.com", "password": "StrongPass123", "card_design": 1,
                                            "date_of_birth": birthday_for_age(20), "agree_terms": True, "acknowledge_education": True}
    assert client.post('/auth/register', json=body).status_code == 422
    body['confirm_password'] = 'WrongPass123'
    assert client.post('/auth/register', json=body).status_code == 422
    body['confirm_password'] = body['password']
    assert client.post('/auth/register', json=body).status_code == 200
