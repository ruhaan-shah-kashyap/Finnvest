from app import config
from conftest import register


def state(client, h):
    return client.get("/sim/state", headers=h).json()


def test_starting_state(client, auth):
    s = state(client, auth)
    assert s["accounts"] == {"checking": 500.0, "savings": 0.0} and s["net_worth"] == 500.0


def test_transfer_and_overdraw(client, auth):
    r = client.post("/sim/transfer", json={"from_account": "checking", "to_account": "savings", "amount": 100.10}, headers=auth)
    assert r.json() == {"checking": 399.9, "savings": 100.1}
    bad = client.post("/sim/transfer", json={"from_account": "checking", "to_account": "savings", "amount": 9999}, headers=auth)
    assert bad.status_code == 400
    same = client.post("/sim/transfer", json={"from_account": "savings", "to_account": "savings", "amount": 1}, headers=auth)
    assert same.status_code == 400


def test_cents_are_exact(client, auth):
    for _ in range(3):
        client.post("/sim/spend", json={"description": "gum", "amount": 0.10}, headers=auth)
    assert state(client, auth)["accounts"]["checking"] == 499.7  # floats would give 499.70000000000005


def test_invalid_amounts_rejected(client, auth):
    for amt in (0, -5, 1.234, 10_000_000):
        r = client.post("/sim/spend", json={"description": "x", "amount": amt}, headers=auth)
        assert r.status_code == 422, amt


def test_saver_badge(client, auth):
    client.post("/sim/loans", json={"amount": 2000, "term_months": 12}, headers=auth)
    client.post("/sim/transfer", json={"from_account": "checking", "to_account": "savings", "amount": 1000}, headers=auth)
    assert {b["code"]: b["earned"] for b in client.get("/badges", headers=auth).json()}["saver"]


def test_weekly_allowance(client, auth):
    r = client.post("/sim/advance", json={"days": 14}, headers=auth).json()
    assert r["day"] == 14 and len([e for e in r["events"] if "allowance" in e]) == 2
    assert state(client, auth)["accounts"]["checking"] == 550.0


def test_savings_interest_monthly(client, auth):
    client.post("/sim/transfer", json={"from_account": "checking", "to_account": "savings", "amount": 300}, headers=auth)
    client.post("/sim/advance", json={"days": 30}, headers=auth)
    assert state(client, auth)["accounts"]["savings"] == 301.0  # 300 * 4% / 12


def test_loan_lifecycle(client, auth):
    loan = client.post("/sim/loans", json={"amount": 1200, "term_months": 12}, headers=auth).json()
    assert loan["monthly_payment"] == 104.94 and loan["total_cost"] > 1200
    assert state(client, auth)["accounts"]["checking"] == 1700.0
    client.post("/sim/advance", json={"days": 30}, headers=auth)
    s = state(client, auth)
    assert 1100 < s["loans"][0]["balance"] < 1110
    rest = s["loans"][0]["balance"]
    r = client.post(f"/sim/loans/{loan['loan_id']}/pay", json={"amount": rest + 500}, headers=auth).json()
    assert r["remaining"] == 0 and state(client, auth)["loans"] == []
    assert {b["code"]: b["earned"] for b in client.get("/badges", headers=auth).json()}["debt_free"]


def test_missed_payment_charges_fee_and_keeps_debt(client, auth):
    client.post("/sim/loans", json={"amount": 5000, "term_months": 12}, headers=auth)  # payment ~$437
    client.post("/sim/spend", json={"description": "yolo", "amount": 5500}, headers=auth)  # checking -> 0
    r = client.post("/sim/advance", json={"days": 30}, headers=auth).json()
    assert any("MISSED" in e for e in r["events"])
    s = state(client, auth)
    assert s["loans"][0]["balance"] > 5000  # interest added, nothing paid down
    assert s["accounts"]["checking"] == 65.0  # 4 allowances ($100) minus the $35 late fee


def test_other_users_loan_is_private(client, auth):
    loan = client.post("/sim/loans", json={"amount": 500, "term_months": 6}, headers=auth).json()
    other = register(client, "someone_else")
    r = client.post(f"/sim/loans/{loan['loan_id']}/pay", json={"amount": 10}, headers=other)
    assert r.status_code == 404


def test_trading(client, auth):
    price = [s for s in client.get("/sim/stocks", headers=auth).json() if s["symbol"] == "BOND"][0]["price"]
    buy = client.post("/sim/trade", json={"symbol": "bond", "shares": 2, "side": "buy"}, headers=auth).json()
    assert buy["total"] == round(price * 2, 2)
    s = state(client, auth)
    assert s["holdings"][0]["shares"] == 2 and abs(s["net_worth"] - 500) < 0.02
    assert client.post("/sim/trade", json={"symbol": "BOND", "shares": 5, "side": "sell"}, headers=auth).status_code == 400
    assert client.post("/sim/trade", json={"symbol": "NOPE", "shares": 1, "side": "buy"}, headers=auth).status_code == 404
    assert client.post("/sim/trade", json={"symbol": "NOVA", "shares": 1000, "side": "buy"}, headers=auth).status_code == 400
    client.post("/sim/trade", json={"symbol": "BOND", "shares": 2, "side": "sell"}, headers=auth)
    assert state(client, auth)["holdings"] == []
    assert {b["code"]: b["earned"] for b in client.get("/badges", headers=auth).json()}["first_trade"]


def test_market_is_shared_and_deterministic(client, auth):
    other = register(client, "player_two")
    client.post("/sim/advance", json={"days": 60}, headers=auth)
    a = {s["symbol"]: s["price"] for s in client.get("/sim/stocks", headers=auth).json()}
    b0 = {s["symbol"]: s["price"] for s in client.get("/sim/stocks", headers=other).json()}
    assert a != b0  # day 60 vs day 0
    client.post("/sim/advance", json={"days": 60}, headers=other)
    b = {s["symbol"]: s["price"] for s in client.get("/sim/stocks", headers=other).json()}
    assert a == b  # same day -> same prices, and user A advancing never moved user B's market


def test_no_peeking_at_future_prices(client, auth):
    hist = client.get("/sim/stocks", headers=auth).json()[0]["history"]
    assert len(hist) == 1  # day 0: only today's price
    client.post("/sim/advance", json={"days": 10}, headers=auth)
    assert len(client.get("/sim/stocks", headers=auth).json()[0]["history"]) == 11


def test_advance_limits_and_reset(client, auth):
    assert client.post("/sim/advance", json={"days": 91}, headers=auth).status_code == 422
    client.post("/sim/loans", json={"amount": 100, "term_months": 3}, headers=auth)
    client.post("/sim/advance", json={"days": 30}, headers=auth)
    client.post("/sim/reset", headers=auth)
    s = state(client, auth)
    assert s["day"] == 0 and s["loans"] == [] and s["accounts"] == {"checking": 500.0, "savings": 0.0}


def test_sim_ends_at_max_day(client, auth):
    from app.database import SessionLocal
    from app import models
    with SessionLocal() as db:
        db.query(models.SimProfile).update({"day": config.MAX_SIM_DAY})
        db.commit()
    assert client.post("/sim/advance", json={"days": 1}, headers=auth).status_code == 400
