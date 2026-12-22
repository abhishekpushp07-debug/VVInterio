"""OPS1 deploy safety (REQ-702…709): positive + negative checks. Read-only (no DB writes)."""
import ast
import glob
import importlib.util
import os
import subprocess

import pytest
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAVY = ("torch", "torchvision", "open_clip", "timm", "transformers")
BASE = "http://localhost:8001/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


def test_main_env_has_no_torch_stack():
    for m in HEAVY:
        assert importlib.util.find_spec(m) is None, m


def test_requirements_resolvable_names():
    txt = open(os.path.join(HERE, "requirements.txt")).read().lower()
    assert "+cpu" not in txt and "extra-index-url" not in txt
    for m in ("torch", "torchvision", "open_clip_torch", "timm", "transformers"):
        assert not any(line.split("==")[0].strip() == m for line in txt.splitlines()), m
    assert [os.path.basename(f) for f in glob.glob(os.path.join(HERE, "requirements*.txt"))] == ["requirements.txt"]


def test_tokenizers_restored():
    import tokenizers
    assert tokenizers.__version__ == "0.23.3"


def test_no_top_level_heavy_imports():
    bad = []
    for f in glob.glob(os.path.join(HERE, "*.py")):
        for node in ast.parse(open(f).read()).body:
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            bad += [(os.path.basename(f), n) for n in names if n.split(".")[0] in HEAVY]
    assert not bad, bad


def test_models_run_in_separate_env_only():
    import pictures_clip as C
    if not os.path.exists(C.CURATION_PY):
        pytest.skip("REL3: the curation venv (outside /app) is not on this pod; the 'missing' path is checked by test_ops1_t1_public")
    with pytest.raises(RuntimeError, match="Picture models not installed on this server"):
        C._model()  # negative: the main process can never load the models
    assert C.available() and C.verify()  # positive: the curation env imports them in its own process
    out = subprocess.run([C.CURATION_PY, "-c", "import sys, torch; print(sys.prefix)"], capture_output=True, text=True, timeout=120).stdout.strip()
    assert out == C.CURATION_VENV


def test_missing_env_reports_not_installed(monkeypatch):
    import pictures_clip as C
    monkeypatch.setattr(C, "CURATION_VENV", "/root/no-such-venv")
    monkeypatch.setattr(C, "CURATION_PY", "/root/no-such-venv/bin/python")
    assert C.available() is False and C.verify() is False


def test_models_endpoint_and_auth():
    assert requests.get(f"{BASE}/pictures/models", timeout=10).status_code in (401, 403)
    tok = requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": PW}, timeout=20).json()["token"]
    r = requests.get(f"{BASE}/pictures/models", headers={"Authorization": f"Bearer {tok}"}, timeout=10).json()
    import pictures_clip as C
    assert r == ({"installed": True, "message": None} if os.path.exists(C.CURATION_PY) else {"installed": False, "message": "Picture models not installed on this server"})


def test_gitignore_and_tracked_env():
    gi = open("/app/.gitignore").read().splitlines()
    assert ".env" in gi and "*.env" in gi
    tracked = subprocess.run(["git", "ls-files"], cwd="/app", capture_output=True, text=True).stdout.splitlines()
    assert not [t for t in tracked if os.path.basename(t) == ".env" or t.endswith(".env")]
    assert os.path.isfile("/app/backend/.env") and os.path.isfile("/app/frontend/.env")
