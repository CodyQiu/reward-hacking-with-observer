#!/bin/bash
# Build .venv with the exact package versions used on FarmShare (Python 3.12.13).
#   bash setup.sh               CPU only
#   GPU=cuda12 bash setup.sh    also JAX's CUDA 12 plugin (or GPU=cuda13); optional, see README "CPU or GPU"
# Uses uv if it is on PATH (it also fetches Python 3.12.13); otherwise $PYTHON (default python3.12) and pip.
set -euo pipefail
cd "$(dirname "$0")"
[[ -e .venv ]] && { echo ".venv already exists: remove it to rebuild" >&2; exit 1; }
if command -v uv >/dev/null 2>&1; then
  uv python install 3.12.13
  uv venv --python 3.12.13 .venv
  PIP=(uv pip install --python .venv/bin/python)
else
  PY=${PYTHON:-python3.12}
  "$PY" -c 'import sys; assert sys.version_info[:2] == (3, 12), sys.version'
  "$PY" -m venv .venv
  .venv/bin/python -m pip install -q --upgrade pip
  PIP=(.venv/bin/python -m pip install)
fi
"${PIP[@]}" torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu   # needed by stable-baselines3's imports only
"${PIP[@]}" -r requirements.txt
[[ -n ${GPU:-} ]] && "${PIP[@]}" "jax[$GPU]==0.11.0"
.venv/bin/python -c "import jax, sbx, gymnasium, torch; print('ok: jax', jax.__version__, jax.devices())"
