#!/usr/bin/env bash
# OPS1: (re)create the isolated picture-model env outside /app; the main backend env never gets torch.
set -euo pipefail
VENV="${VV_CURATION_VENV:-/root/vv-curation-venv}"
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE_PY="$(grep '^home' /root/.venv/pyvenv.cfg | awk '{print $3}')/python3.11"
rm -rf "$VENV"
"$BASE_PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --upgrade pip -q
"$VENV/bin/python" -m pip install -q -r "$HERE/models.pip"
# Bridge: the curation process also reads the main backend's packages (pymongo, requests, ...); its own model packages win (listed first).
SP="$("$VENV/bin/python" -c 'import site;print(site.getsitepackages()[0])')"
echo "/root/.venv/lib/python3.11/site-packages" > "$SP/zz_vv_main_env.pth"
"$VENV/bin/python" -c "import torch, open_clip; print('curation env ready', torch.__version__, open_clip.__version__)"
