"""Isolated release security, progression and static-asset policy checks."""
import importlib.util
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location(name, root / "app" / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

progress = load("learning_progress")
assert progress.lesson_states([(1, True), (2, True), (3, True)], {1: 60}) == {1:"completed", 2:"current", 3:"locked"}
assert progress.lesson_states([(1, False), (2, True), (3, True)], {3: 90}) == {1:"locked", 2:"locked", 3:"completed"}
assert progress.lesson_states([(1, True), (2, False), (3, True)], {1: 80}) == {1:"completed", 2:"locked", 3:"locked"}
assert progress.lesson_states([(1, False)], {1: 100}) == {1:"locked"}
context = load("finny_context")
for page in ("Tracker", "Profile", "Friends", "Account setup"):
    result = context.screen_context(page, "private@example.com", ["password", "My notes"])
    assert page in result and "private@example.com" not in result and "My notes" not in result
result = context.screen_context("Practice", "Practice studio", ["Search lessons", "Savings balance: 50", "private@example.com", "Practice studio", "Practice studio"])
assert "Practice studio" in result and "Search lessons" in result
assert "Savings balance: 50" not in result and "private@example.com" not in result
assert context.screen_context("Unknown page", "My notes", []) == ""
policy = load("privacy_policy")
app = FastAPI()
@app.middleware("http")
async def apply_policy(request: Request, call_next):
    res = await call_next(request)
    res.headers.update(policy.response_policy(request.url.path, bool(request.headers.get("authorization")), request.query_params.get("v"), request.method, res.status_code))
    return res
@app.api_route("/{path:path}", methods=["GET","POST"])
def fixture(path: str):
    return {"fixture": True}
client = TestClient(app)
for path in ("/notes/1", "/profile/me", "/chat/history", "/preview/1", "/videos/media/1", "/play", "/auth/status"):
    r=client.get(path+"?v=4.1.0")
    assert r.headers["cache-control"]=="no-store" and r.headers["x-frame-options"]=="DENY" and r.headers["x-robots-tag"]=="noindex, nofollow"
    assert r.headers["referrer-policy"]=="no-referrer"
assert "default-src 'self'" in client.get("/play").headers["content-security-policy-report-only"]
assert "frame-ancestors 'none'" in client.get("/").headers["content-security-policy"]
r=client.get("/app-ui/studio.css?v=4.1.0")
assert r.headers["cache-control"]=="private, max-age=3600"
assert client.get("/app-ui/studio.css?v=4.1.0",headers={"Authorization":"Bearer fixture"}).headers["cache-control"]=="no-store"
assert client.get("/app-ui/studio.css?v=2.9.2").headers["cache-control"]=="no-store"
assert client.post("/app-ui/studio.css?v=4.1.0").headers["cache-control"]=="no-store"
assert policy.response_policy("/app-ui/studio.css",False,"4.1.0","GET",404)["Cache-Control"]=="no-store"
print("Course sequence, private screen redaction, and response headers/cache policy passed (isolated HTTP fixture).")
