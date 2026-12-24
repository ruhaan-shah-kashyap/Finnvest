"""Synthetic JSON reports and live HTTP loopback transport fixtures."""
import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import beta_reports as reports
import check_local_beta as smoke

row={"id":"dashboard","outcome":"pass","issue":None,"impact":None,"frequency":None}
issue={"id":"lesson-reading","outcome":"fail","issue":"layout","impact":"blocks-task","frequency":"once"}
privacy={"id":"testing-export","outcome":"fail","issue":"privacy-concern","impact":"cosmetic","frequency":"repeated"}
report={"schema":1,"release":"4.1.0","device":"desktop","results":[row,issue,privacy]}
assert reports.validate_report(report)==report
result=reports.aggregate([report,report])
assert result["observations"]==6 and result["outcomes"]=={"pass":2,"fail":4}
assert result["issues"][0]["issue"]=="privacy-concern"
assert result["issues"][1]["observations"]==2 and not result["production_certified"]
assert sum(x["unrecorded"] for x in result["scenarios"])==26

def rejected(value):
    try:reports.validate_report(value)
    except reports.InvalidReport: return
    raise AssertionError("Expected report rejection")
for field,value in [("schema",True),("release","4.0.0"),("device","private"),("results",None)]:
    rejected({**report,field:value})
rejected({**report,"username":"private fixture"})
rejected({**report,"results":[row,row]})
for field,value in [("id","invented"),("outcome","invented"),("issue","privacy-concern"),("frequency","once")]:
    rejected({**report,"results":[{**row,field:value}]})
rejected({**report,"results":[{**issue,"impact":"private fixture"}]})
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/"report.json"
    path.write_text(json.dumps(report));assert reports.load_report(path)==report
    for raw in [b'{"schema":1,"schema":1}',b'{' , b'x'*(reports.REPORT_BYTES+1),b'\xff']:
        path.write_bytes(raw)
        try:reports.load_report(path)
        except reports.InvalidReport:pass
        else:raise AssertionError("Expected malformed report rejection")

calls=[]
mode={"deny":True,"asset":True}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        calls.append(self.path)
        status=200;mime="text/html";cache="no-store";csp="default-src 'none'";body=b""
        if self.path in ("/livez","/healthz"):
            mime="application/json";body=b'{"status":"ok"}'
        elif self.path in smoke.PUBLIC:
            script='<script src="/app-ui/beta-lab.js?v=4.1.0"></script>' if self.path=="/play" else '<link rel="stylesheet" href="/app-ui/site.css?v=4.1.0">'
            body=script.encode()
        elif self.path.startswith("/app-ui/"):
            mime="text/javascript" if ".js?" in self.path else "text/css"
            status=200 if mode["asset"] else 404
        elif self.path in smoke.PROTECTED:
            status=401 if mode["deny"] else 200
            mime="application/json";body=b'{"fixture":"not for report"}'
        else:status=404
        self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Cache-Control",cache);self.send_header("Content-Security-Policy",csp);self.end_headers()
        if body:
            try:self.wfile.write(body)
            except (ConnectionResetError,BrokenPipeError):pass

server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    port=server.server_address[1]
    checked=smoke.run(port)
    assert checked["pass"] and len(checked["checks"])==15,checked
    assert set(calls)==set(smoke.PUBLIC+smoke.PROTECTED+("/livez","/healthz","/app-ui/beta-lab.js?v=4.1.0","/app-ui/site.css?v=4.1.0"))
    mode["deny"]=False;checked=smoke.run(port)
    assert not checked["pass"] and sum(x["status"]=="fail" for x in checked["checks"])==6
    assert "not for report" not in json.dumps(checked)
    mode["deny"]=True;mode["asset"]=False
    assert not smoke.run(port)["pass"]
finally:
    server.shutdown();server.server_close();thread.join(timeout=5)
assert not smoke.run(port)["pass"]
print("4.1: strict report validation/aggregation, privacy-first triage and 15 local HTTP fixture checks passed; protected denial, broken assets and offline cases detected.")
