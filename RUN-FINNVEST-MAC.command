#!/bin/zsh
# Finnvest 3.0 local Mac launcher. Keep all data in the installed project folder.
set -e
cd "${0:A:h}"

# Use native Apple Silicon for MLX when appropriate, without breaking Intel Macs.
if [[ "$(uname -m)" != arm64 ]] && [[ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" == 1 ]]; then
  exec /usr/bin/arch -arm64 /bin/zsh "$0" "$@"
fi
python_bin=""
for candidate in python3.12 python3.13 python3.14 python3; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3,12) else 1)' >/dev/null 2>&1; then
    python_bin="$candidate"
    break
  fi
done
if [[ -z "$python_bin" ]]; then
  echo 'Finnvest needs Python 3.12 or newer. Install a supported Python and retry.'
  exit 1
fi
if [[ ! -f requirements.txt || ! -f app/database.py ]]; then
  echo 'This is not a complete installed Finnvest folder. Re-extract the complete standalone ZIP.'
  exit 1
fi

if [[ -d .venv-arm64 ]]; then
  if [[ ! -x .venv-arm64/bin/python ]] || ! .venv-arm64/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3,12) else 1)' >/dev/null 2>&1; then
    backup=".venv-arm64-old-python-$(date +%Y%m%d-%H%M%S)"
    if [[ -e "$backup" ]]; then echo "Environment backup already exists: $backup"; exit 1; fi
    mv .venv-arm64 "$backup"
    echo "Old Python environment saved as $backup. Your database is unchanged."
  fi
fi
if [[ ! -x .venv-arm64/bin/python ]]; then
  echo "Creating a local Python environment with ${python_bin}..."
  "$python_bin" -m venv --system-site-packages .venv-arm64
fi
source .venv-arm64/bin/activate

# Avoid contacting package repositories on every ordinary launch.
fingerprint="$(python -c 'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path("requirements.txt").read_bytes()+sys.version.encode()).hexdigest())')"
stamp=".venv-arm64/.finnvest-requirements"
if [[ "${FINNVEST_REINSTALL_DEPS:-0}" == 1 || ! -f "$stamp" || "$(cat "$stamp")" != "$fingerprint" ]] || ! python -c 'import fastapi, sqlalchemy, pydantic, uvicorn' >/dev/null 2>&1; then
  echo 'Installing or refreshing Finnvest dependencies...'
  python -m pip install -r requirements.txt
  printf '%s' "$fingerprint" > "$stamp"
fi

# Optional AI and voice dependencies must never block the written courses.
if [[ "${FINNVEST_SETUP_VOICE:-0}" == 1 ]]; then
  if [[ -f SETUP-FINNY-VOICE-MAC.command ]]; then
    /bin/zsh -f ./SETUP-FINNY-VOICE-MAC.command || echo 'Optional voice setup failed. Text learning is still available.'
  else
    echo 'Voice setup script not found in this installation.'
  fi
fi
if [[ "${FINNVEST_SETUP_TRAINED:-0}" == 1 ]] && [[ "$(uname -m)" == arm64 ]] && [[ -f requirements-finny-mac.txt ]]; then
  python -m pip install -r requirements-finny-mac.txt || echo 'Optional trained-model setup failed. Written lessons are still available.'
fi

printf '\nFinnvest 4.1.0 — open http://127.0.0.1:8001/ (or /play). Press Ctrl+C to stop.\n'
if [[ "${FINNVEST_DEV_RELOAD:-0}" == 1 ]]; then
  exec python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
fi
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
