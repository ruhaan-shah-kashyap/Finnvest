#!/bin/zsh -f
set -e
cd "${0:A:h}"
if [[ "$(uname -m)" != arm64 ]]; then
  exec /usr/bin/arch -arm64 /bin/zsh "$0" "$@"
fi
if [[ ! -s models/finny-voice/kokoro-v1.0.onnx || ! -s models/finny-voice/voices-v1.0.bin ]]; then
  echo 'Finny voice files are missing. Extract the complete Finnvest 2.5 ZIP first.'
  exit 1
fi
if [[ ! -x .venv-voice/bin/python ]]; then
  python3 -m venv .venv-voice
fi
.venv-voice/bin/python -m pip install -r requirements-voice.txt
.venv-voice/bin/python -c 'from kokoro_onnx import Kokoro'
echo 'Finny’s natural voice is ready. Restart Finnvest if it is already running.'
