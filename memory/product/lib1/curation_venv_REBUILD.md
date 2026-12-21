# Rebuilding the curation venv (removed 21 Dec 2026 to free disk; CLIP weights kept in /root/.cache/vv_models)
1. `python3.11 -m venv /root/vv-curation-venv` (the venv ran Python 3.11.18; never add torch / open_clip to /app/backend/requirements.txt).
2. `/root/vv-curation-venv/bin/pip install -r /app/memory/product/lib1/curation_venv_requirements.txt` (exact freeze, 171 packages; CPU torch wheels).
3. Check: `/root/vv-curation-venv/bin/python -c "import torch, open_clip; print(torch.__version__)"` — weights load from /root/.cache/vv_models, no download.
4. Until rebuilt, every free CLIP pass (LIB1 crops/dedupe, VB1 look-alike candidates, ENG0 cards, pictures_clip) stops with "Picture models not installed on this server" — nothing fails silently.
5. Keep the disk guard on while installing (~1.3 GB).
