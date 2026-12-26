#!/bin/bash
# Run while your complete local app is running. No account credentials or writes.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -x .venv-arm64/bin/python ]]; then py=.venv-arm64/bin/python
elif [[ -x .venv/bin/python ]]; then py=.venv/bin/python
else py=python3; fi
exec "$py" tools/check_local_beta.py "$@"
