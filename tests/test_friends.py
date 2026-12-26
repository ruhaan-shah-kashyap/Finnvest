from conftest import register


def test_friend_flow_and_leaderboard(client):
    a, b = register(client, "alice"), register(client, "bobby")
    assert client.post("/friends/request/ALICE", headers=a).status_code == 404   # case-sensitive / self
    assert client.post("/friends/request/bobby", headers=a).status_code == 200
    assert client.post("/friends/request/alice", headers=b).status_code == 400   # already pending
    reqs = client.get("/friends/requests", headers=b).json()
    assert reqs[0]["from"] == "alice"
    assert client.post(f"/friends/accept/{reqs[0]['request_id']}", headers=a).status_code == 404  # wrong user
    assert client.post(f"/friends/accept/{reqs[0]['request_id']}", headers=b).status_code == 200
    assert [f["username"] for f in client.get("/friends", headers=a).json()] == ["bobby"]
    board = client.get("/friends/leaderboard", headers=a).json()
    assert {r["username"] for r in board} == {"alice", "bobby"} and sum(r["is_me"] for r in board) == 1
