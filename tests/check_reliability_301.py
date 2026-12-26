"""Exhaustive small-course states, real response helper, note schema and read-only media discovery.
This deliberately isolates source helpers rather than claiming a real DB integration run.
"""
import ast
import html
import importlib.util
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, StrictInt, ValidationError

root = Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location(name, root / "app" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def extract(relative, name, namespace):
    # Import only the actual selected definitions; base-only app modules are absent.
    file = root / relative
    tree = ast.parse(file.read_text(encoding="utf-8"))
    node = next(x for x in tree.body if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(file), "exec"), namespace)
    return namespace[name]

progress = load("learning_progress")
# Enumerate each combination of absent, missing-content, incomplete and complete
# for 5 positions; run child and adult offsets. Compare an independent oracle.
count = 0
for start in (1, 101):
    for states in product(range(4), repeat=5):
        entries = [(start+i, 900+i, state>=2) for i,state in enumerate(states) if state]
        done = {900+i for i,state in enumerate(states) if state==3}
        got = progress.numbered_lesson_states(reversed(entries), done, start)
        expected = {900+i: ("completed" if state==3 else "current" if state==2 and all(v==3 for v in states[:i]) else "locked")
                    for i,state in enumerate(states) if state}
        assert got == expected, (states, got, expected)
        count += 1
assert count == 2048

# Test the actual Pydantic schema, not a recreated one.
schema = extract("app/routers/notes.py", "NotesIn", {"BaseModel":BaseModel,"Field":Field,"StrictInt":StrictInt})
for bad in (True, False, "1", 1.25, -1, 2_147_483_648):
    try:
        schema.model_validate({"text":"fictional note","revision":bad})
    except ValidationError:
        pass
    else:
        raise AssertionError(f"Non-strict revision accepted: {bad!r}")
assert schema.model_validate({"text":"","revision":0}).revision == 0
assert schema.model_validate({"text":"","revision":2_147_483_647}).revision == 2_147_483_647

# The actual guardian HTML helper plus the actual policy on HTTP.
policy = load("privacy_policy")
guardian_page = extract("app/routers/auth.py", "_guardian_page", {
    "HTMLResponse": HTMLResponse, "html": html,
    "config": SimpleNamespace(FINNVEST_SUPPORT_EMAIL='support+"fixture"@example.invalid'),
})
app = FastAPI()
@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers.update(policy.response_policy(request.url.path, False, None, request.method, response.status_code))
    return response
@app.api_route("/auth/guardian/confirm", methods=["GET","POST"])
def fixture():
    return guardian_page('Review the <fictional> details.')
client = TestClient(app)
for method in ("GET", "POST"):
    response = client.request(method, "/auth/guardian/confirm")
    assert response.headers["content-security-policy"] == policy.GUARDIAN_CSP
    assert "default-src 'none'" in response.headers["content-security-policy"]
    assert "base-uri 'none'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"
    assert '&quot;fixture&quot;' in response.text
    assert '&lt;fictional&gt;' in response.text
    assert '<fictional>' not in response.text

media = load("media_files")
with TemporaryDirectory() as tmp:
    directory = Path(tmp)
    empty = directory / "lesson_01.mp4"
    other = directory / "lesson_01.webm"
    empty.touch()
    assert media.find_video(directory, 1, 2) is None
    other.write_bytes(b"fictional fixture")
    assert media.find_video(directory, 1, 2) == other
    empty.write_bytes(b"original fictional fixture")
    assert media.find_video(directory, 1, 2) == empty
    assert media.find_video(directory, 0, 2) is None
    assert media.find_video(directory, 3, 2) is None
    assert media.find_video(directory, True, 2) is None
    assert empty.read_bytes() == b"original fictional fixture"
    assert other.read_bytes() == b"fictional fixture"
print(f"{count} sequence configurations; strict note revisions; guardian HTML/security HTTP fixture; read-only video discovery passed.")
