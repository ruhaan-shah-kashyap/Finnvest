"""One command to re-run each cumulative 3.x release milestone.
Uses synthetic fixtures only. Real integration and browser launch are separate.
"""
import subprocess
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def node(file):return ["node",str(root/"tests/js"/file)]
def py(file,*args):return [sys.executable,str(root/"tests"/file),*args]
stages=(
    ("3.1.0","Engineering", [node("data-contract.test.cjs"),node("session-lifecycle.test.cjs")]),
    ("3.2.0","Insights and design", [node("academy-insights.test.cjs")]),
    ("3.3.0","Finny reference", [py("check_reference_400.py"),py("check_finny_290.py")]),
    ("3.4.0","Curriculum practice", [node("academy-practice.test.cjs"),node("learning-studio.test.cjs")]),
    ("3.5.0","Classroom toolkit", [node("classroom.test.cjs")]),
    ("3.6.0","Privacy and safety", [py("check_conversation_400.py"),py("check_reliability_301.py")]),
    ("3.7.0","Operations", [py("check_operations_400.py")]),
    ("3.8.0","Public education site", [py("check_public_pages_290.py","--http-only")]),
    ("3.9.0","Cross-surface regression", [node("app-wiring.test.cjs"),py("check_public_400.py")]),
    ("3.9.9","Final cumulative verification", [py("verify_update.py","--strict","--media")]),
)
for version,label,commands in stages:
    print(f"\n=== {version}: {label} ===",flush=True)
    for command in commands:subprocess.run(command,check=True)
    print(f"{version} isolated gate: PASS",flush=True)
print("\nAll ten milestone gates passed. A complete installation and actual browser/model tests are still required.")
