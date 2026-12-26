#!/bin/bash
# Read-only verification with synthetic fixtures. Never open a real student database.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -x .venv-arm64/bin/python ]]; then
  py=.venv-arm64/bin/python
elif [[ -x .venv/bin/python ]]; then
  py=.venv/bin/python
else
  py=python3
fi
if [[ ! -f tools/verify_milestones.py ]]; then
  echo 'Run this command inside the Finnvest 4.1.0 installation.'
  exit 1
fi
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--browser" ) ]]; then
  echo 'Usage: /bin/bash ./VERIFY-FINNVEST-MAC.command [--browser]'
  exit 2
fi
echo '=== Finnvest 4.1.0 cumulative milestone checks (no student database) ==='
"$py" tools/verify_milestones.py
if [[ "${1:-}" == "--browser" ]]; then
  echo '=== Isolated real-browser fixture checks ==='
  "$py" tests/check_public_pages_290.py
  "$py" tests/check_browser_300.py
fi
echo '=== Read-only release prerequisites ==='
"$py" tools/release_gate.py --require-ready
echo 'All tested prerequisites and isolated checks passed. Full application, live AI, security/privacy and pilot acceptance are separate gates.'
