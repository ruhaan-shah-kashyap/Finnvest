"""Read-only loopback smoke check for the actual installed running Finnvest server.

No credentials, external hosts, redirects, account data, POST or DELETE requests.
Protected endpoints are checked by status/header only, without reading bodies.
"""
import argparse
from html.parser import HTMLParser
from http.client import HTTPConnection
import json
import re
from urllib.parse import urlsplit

VERSION="4.1.0"
PUBLIC=("/", "/learn/kids", "/learn/adults", "/educators", "/play")
PROTECTED=("/auth/status","/profile/me","/lessons/path","/chat/history","/notes/1","/videos/manifest")
MAX_HTML=512*1024

class Assets(HTMLParser):
    def __init__(self):
        super().__init__();self.paths=set()
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        for attr in (("src",) if tag in ("script","img") else ("href",) if tag=="link" else ()):
            path=attrs.get(attr,"")
            if path.startswith("/app-ui/") and re.fullmatch(r"/app-ui/[A-Za-z0-9_./-]+(?:\?v=[0-9.]+)?",path) and ".." not in urlsplit(path).path.split("/"):
                self.paths.add(path)

def get(port,path,body=False):
    connection=HTTPConnection("127.0.0.1",port,timeout=3)
    try:
        connection.request("GET",path,headers={"Accept":"*/*","Connection":"close"})
        response=connection.getresponse()
        headers={k.lower():v for k,v in response.getheaders()}
        content=response.read(MAX_HTML+1) if body and response.status==200 else b""
        if len(content)>MAX_HTML:raise ValueError("Unexpected response size")
        return response.status,headers,content
    finally:connection.close()

def run(port,transport=get):
    rows=[]
    def record(name,ok,detail):
        rows.append({"check":name,"status":"pass" if ok else "fail","detail":detail})
    def request(path,body=False):
        try:return transport(port,path,body)
        except Exception:
            # Never print server exceptions, URLs with query data or response bodies.
            return 0,{},b""
    status,headers,body=request("/livez",True)
    try:live=json.loads(body)=={"status":"ok"}
    except (ValueError,UnicodeError):live=False
    record("liveness",status==200 and live,"Expected 200 and minimal liveness response")
    if not(status==200 and live):
        return {"release":VERSION,"pass":False,"checks":rows,"note":"Start the local Finnvest 4.1.0 installation first."}
    status,headers,body=request("/healthz",True)
    try:healthy=json.loads(body)=={"status":"ok"}
    except (ValueError,UnicodeError):healthy=False
    record("database-readiness",status==200 and healthy,"Expected database readiness without user records")
    assets=set()
    for index,path in enumerate(PUBLIC):
        status,h,body=request(path,True)
        parser=Assets()
        if status==200:
            try:parser.feed(body.decode("utf-8"))
            except (UnicodeError,ValueError):status=0
        ok=status==200 and "text/html" in h.get("content-type","") and "no-store" in h.get("cache-control","") and bool(parser.paths)
        if path=="/play":
            ok=ok and f"/app-ui/beta-lab.js?v={VERSION}" in parser.paths
        else:ok=ok and "default-src 'none'" in h.get("content-security-policy","")
        record(f"public-page-{index+1}",ok,f"Expected HTML, local assets and privacy headers: {path}")
        assets.update(parser.paths)
    for index,path in enumerate(sorted(assets)):
        status,h,_=request(path)
        suffix=urlsplit(path).path.rsplit(".",1)[-1]
        mime=h.get("content-type","").split(";")[0].lower()
        suitable=(suffix=="js" and mime in ("text/javascript","application/javascript")) or (suffix=="css" and mime=="text/css") or (suffix in ("png","jpg","jpeg","webp","svg","ico") and mime.startswith("image/"))
        record(f"static-asset-{index+1}",status==200 and suitable,f"Expected media type and status: {urlsplit(path).path}")
    for index,path in enumerate(PROTECTED):
        status,h,_=request(path)
        record(f"private-route-{index+1}",status in (401,403) and "no-store" in h.get("cache-control",""),f"Expected unauthenticated denial and no-store: {path}")
    return {"release":VERSION,"pass":all(row["status"]=="pass" for row in rows),"checks":rows,"note":"Read-only HTTP smoke check; browser, authenticated behavior and production readiness are separate."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8001,help="Local loopback port")
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error("Use a local port between 1024 and 65535")
    report=run(args.port)
    if args.json:print(json.dumps(report,indent=2))
    else:
        print(f"Finnvest {VERSION} installed-server smoke test")
        for row in report["checks"]:print(f"{row['status'].upper():4} {row['check']}: {row['detail']}")
        print(report["note"])
    return 0 if report["pass"] else 1

if __name__=="__main__":raise SystemExit(main())
