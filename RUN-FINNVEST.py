"""Fresh-device Finnvest launcher: Python 3.12+, dependency downloads on first launch."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    if sys.version_info < (3, 12):
        raise SystemExit("Install Python 3.12 or newer before running Finnvest.")
    os.chdir(ROOT)
    for name in ("app/main.py", "app/database.py", "app/config.py", "requirements.txt", "frontend/index.html"):
        if not (ROOT / name).is_file():
            raise SystemExit("Incomplete standalone installation: " + name)
    venv = ROOT / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        print("Creating a device-local Python environment...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    fingerprint = hashlib.sha256(
        (ROOT / "requirements.txt").read_bytes()
        + subprocess.check_output([str(python), "-c", "import sys;print(sys.version)"])
    ).hexdigest()
    stamp = venv / ".finnvest-requirements"
    deps = subprocess.run([str(python), "-c", "import fastapi,sqlalchemy,pydantic,uvicorn"], capture_output=True)
    if not stamp.is_file() or stamp.read_text().strip() != fingerprint or deps.returncode:
        print("Installing Finnvest's dependencies (internet connection required on first launch)...", flush=True)
        subprocess.run([str(python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")], check=True)
        stamp.write_text(fingerprint + "\n")
    print("Finnvest 4.1.0: open http://127.0.0.1:8001/ — Ctrl+C to stop.", flush=True)
    try:
        return subprocess.call([str(python), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001"])
    except KeyboardInterrupt:
        return 0

if __name__ == "__main__":
    raise SystemExit(main())
