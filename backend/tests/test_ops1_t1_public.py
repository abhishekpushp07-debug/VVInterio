"""OPS1 T1 independent checks via PUBLIC URL (JRN-477 smoke, JRN-479 models-missing). Read-only, zero LLM calls.
Run: OPS1_EXPECT=installed|missing pytest tests/test_ops1_t1_public.py"""
import os

import pytest
import requests
from dotenv import dotenv_values

UI = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/")
B = UI + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
EXPECT = os.environ.get("OPS1_EXPECT") or ("installed" if os.path.exists(__import__("pictures_clip").CURATION_PY) else "missing")  # REL3: the curation venv lives outside /app; a pod restart drops it
MSG = "Picture models not installed on this server"


def _tok(email):
    r = requests.post(f"{B}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    t = r.json()["token"]
    assert isinstance(t, str) and t
    return {"Authorization": f"Bearer {t}"}


@pytest.fixture(scope="module")
def cons():
    return _tok("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def owner():
    return _tok("owner@vvinterio.test")


# JRN-477 health + openapi
def test_health():
    r = requests.get(f"{B}/health", timeout=20)
    assert r.status_code == 200


def test_openapi_paths():
    r = requests.get(f"{B}/openapi.json", timeout=30)
    assert r.status_code == 200
    n = len(r.json()["paths"])
    print("openapi paths:", n)
    assert n >= 363 and "/api/paid-ai" in r.json()["paths"]


# JRN-477 families / indesign / review / selection pdf
def test_families_indesign_review_pdf(cons):
    fams = requests.get(f"{B}/families", headers=cons, timeout=30).json()["families"]
    assert len(fams) > 0
    conf = [f for f in fams if f["status"] == "Confirmed"]
    assert conf, "no Confirmed family"
    fid = conf[0]["id"]
    i = requests.get(f"{B}/families/{fid}/indesign", headers=cons, timeout=60)
    assert i.status_code == 200, i.text[:200]
    rv = requests.get(f"{B}/families/{fid}/review", headers=cons, timeout=30)
    assert rv.status_code == 200
    j = rv.json()
    v = j.get("versions") or j.get("version")
    ref = (v[-1] if isinstance(v, list) else v)["ref"]
    p = requests.get(f"{B}/families/{fid}/selections/{ref}/pdf", headers=cons, timeout=90)
    assert p.status_code == 200 and p.content[:4] == b"%PDF", p.status_code


# JRN-477 public design
def test_public_design():
    d = requests.get(f"{B}/public/designs/minimal-06", timeout=30)
    assert d.status_code == 200
    assert "Minimal 06" in d.text
    assert requests.get(f"{UI}/designs/minimal-06", timeout=30).status_code == 200


# JRN-479 models status / batch gating
def test_models_requires_auth():
    assert requests.get(f"{B}/pictures/models", timeout=20).status_code in (401, 403)


def test_models_status(owner):
    r = requests.get(f"{B}/pictures/models", headers=owner, timeout=20)
    assert r.status_code == 200
    if EXPECT == "missing":
        assert r.json() == {"installed": False, "message": MSG}
    else:
        assert r.json() == {"installed": True, "message": None}


def test_stats_classifier_flag(owner):
    r = requests.get(f"{B}/pictures/stats", headers=owner, timeout=30)
    if r.status_code == 404:
        pytest.skip("no stats route")
    assert r.status_code == 200
    assert r.json().get("classifier") is (EXPECT != "missing")


@pytest.mark.skipif(EXPECT != "missing", reason="batch only exercised while models are missing (no real sourcing run)")
def test_batch_409_when_missing(owner):
    r = requests.post(f"{B}/pictures/batch", json={"cap": 5}, headers=owner, timeout=20)
    assert r.status_code == 409
    assert MSG in r.text
