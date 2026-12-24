"""Read-only release readiness report. No real user data or database access."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

from project_doctor import inspect_project

def browser_ready():
    """Check known Playwright executable paths without starting a browser."""
    if importlib.util.find_spec("playwright") is None:
        return False
    custom=os.environ.get("CHROMIUM_PATH")
    if custom:
        path=Path(custom).expanduser()
        return path.is_file() and os.access(path,os.X_OK)
    configured=os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if configured=="0":
        spec=importlib.util.find_spec("playwright")
        roots=[Path(spec.origin).parent/"driver/package/.local-browsers"] if spec and spec.origin else []
    elif configured:
        roots=[Path(configured).expanduser()]
    else:
        roots=[Path.home()/".cache/ms-playwright",Path.home()/"Library/Caches/ms-playwright"]
    patterns=("chromium-*/chrome-linux*/chrome","chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
              "chromium_headless_shell-*/chrome-linux*/chrome-headless-shell",
              "chromium_headless_shell-*/chrome-headless-shell-linux*/chrome-headless-shell",
              "chromium_headless_shell-*/chrome-headless-shell-mac*/chrome-headless-shell")
    return any(p.is_file() and os.access(p,os.X_OK) for root in roots for pattern in patterns for p in root.glob(pattern))

def release_gates(root, dependencies=None, browser=None, node=None):
    """Source and capability checks only; manual acceptance still required."""
    missing, child, fixtures = inspect_project(root)
    required = ("fastapi", "sqlalchemy", "pydantic", "pytest", "uvicorn")
    absent = [name for name in required if not (dependencies(name) if dependencies else importlib.util.find_spec(name))]
    if browser is None:
        browser = browser_ready()
    if node is None:
        node = bool(shutil.which("node"))
    rows = [
        {"gate":"complete_source","status":"blocked" if missing else "ready","detail":f"{len(missing)} required source/assets absent"},
        {"gate":"child_curriculum","status":"ready" if child==50 else "blocked","detail":f"{child}/50 original child lesson files present"},
        {"gate":"integration_fixtures","status":"ready" if fixtures else "blocked","detail":"Test fixtures present" if fixtures else "Original integration fixture absent"},
        {"gate":"python_dependencies","status":"blocked" if absent else "ready","detail":"Missing: "+", ".join(absent) if absent else "Required modules detected"},
        {"gate":"javascript_runtime","status":"ready" if node else "blocked","detail":"Node detected" if node else "Node is missing"},
        {"gate":"browser_prerequisite","status":"ready" if browser else "blocked","detail":"Browser path exists; actual launch still required" if browser else "Playwright Chromium executable not available"},
        {"gate":"actual_browser_and_database","status":"manual","detail":"Run full isolated application and real-browser integration; use a disposable database"},
        {"gate":"actual_finny_and_voice","status":"manual","detail":"Evaluate configured models and voice on target hardware"},
        {"gate":"deployment_privacy_security","status":"manual","detail":"Review privacy, access controls, data retention, hosting and incident recovery with qualified reviewers"},
        {"gate":"educational_pilot","status":"manual","detail":"Obtain educator feedback, evaluate learning outcomes and confirm accessibility"},
    ]
    blocked=sum(row["status"]=="blocked" for row in rows)
    return {"version":"4.1.0","prerequisites_ready":blocked==0,"blocked_prerequisites":blocked,"production_certified":False,"gates":rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",nargs="?",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--require-ready",action="store_true",help="Return failure if prerequisite checks are blocked")
    args=parser.parse_args()
    result=release_gates(args.project.resolve())
    if args.json:print(json.dumps(result,indent=2))
    else:
        print("Finnvest 4.1.0 readiness (read-only; not production certification)")
        for row in result["gates"]:print(f'{row["status"].upper():7} {row["gate"]}: {row["detail"]}')
    return int(args.require_ready and not result["prerequisites_ready"])

if __name__=="__main__":
    raise SystemExit(main())
