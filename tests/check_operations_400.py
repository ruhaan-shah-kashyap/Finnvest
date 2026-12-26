import importlib.util,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi import FastAPI
from fastapi.testclient import TestClient
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"tools"))
from release_gate import release_gates
from project_doctor import REQUIRED
with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    report=release_gates(folder,lambda name:False,browser=False,node=False)
    assert report["blocked_prerequisites"]==6 and not report["production_certified"]
    for name in REQUIRED:
        file=folder/name;file.parent.mkdir(parents=True,exist_ok=True);file.write_text("fixture")
    for n in range(1,51):
        (folder/f"app/content/lesson_{n:03d}.json").write_text("{}")
    (folder/"tests").mkdir();(folder/"tests/conftest.py").touch()
    ready=release_gates(folder,lambda name:True,browser=True,node=True)
    assert ready["prerequisites_ready"] and ready["blocked_prerequisites"]==0
    assert not ready["production_certified"] and sum(g["status"]=="manual" for g in ready["gates"])==4
spec=importlib.util.spec_from_file_location("health_checks",root/"app/health_checks.py")
health=importlib.util.module_from_spec(spec);spec.loader.exec_module(health)
class Session:
    def __enter__(self):return self
    def __exit__(self,*args):return None
    def execute(self,stmt):assert stmt=="SELECT 1"
class Broken(Session):
    def execute(self,stmt):raise OSError("PRIVATE-CONNECTION-FIXTURE")
app=FastAPI()
@app.get("/livez")
def live():return health.liveness()
@app.get("/healthz")
def healthy():return health.readiness(Session,"SELECT 1")
@app.get("/broken")
def failed():return health.readiness(Broken,"SELECT 1")
client=TestClient(app)
assert client.get("/livez").json()=={"status":"ok"}
assert client.get("/healthz").json()=={"status":"ok"}
r=client.get("/broken");assert r.status_code==503 and "PRIVATE-CONNECTION" not in r.text
print("3.7: read-only release readiness, manual gate distinction, liveness/readiness HTTP and private error redaction passed.")
