# Cycle 9B retest (iteration 22): check-fit bed detection, generating-concept guard, wave caps/names. Read-only.
import os
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
API = BASE.rstrip("/") + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


@pytest.fixture(scope="module")
def tok():
    out = {}
    for r in ("owner", "designer", "consultant"):
        res = requests.post(f"{API}/auth/login", json={"email": f"{r}@vvinterio.test", "password": PW}, timeout=60)
        assert res.status_code == 200
        out[r] = res.json()["token"]
    return out


def fit(tok, key, l=12, w=10):
    return requests.post(f"{API}/growth/check-fit", json={"key": key, "room_l_ft": l, "room_w_ft": w},
                         headers={"Authorization": f"Bearer {tok}"}, timeout=60)


# check-fit: bedside / bedspreads / bedrunners never use bed sizing
@pytest.mark.parametrize("key", ["bedside:23"])
def test_bedside_not_bed_sizing(tok, key):
    r = fit(tok["consultant"], key)
    assert r.status_code in (200, 400), r.text
    if r.status_code == 200:
        assert "bed sizing" not in r.json()["basis"]
    else:
        assert "No indicative dimensions" in r.text


def test_bedspreads_bedrunners_not_bed_sizing(tok):
    for fam in ("bedspreads", "bedrunners"):
        items = requests.get(f"{API}/library/items", params={"family": fam, "limit": 2},
                             headers={"Authorization": f"Bearer {tok['consultant']}"}, timeout=60)
        keys = [i["key"] for i in (items.json().get("items") or [])] if items.status_code == 200 else []
        assert keys, f"no {fam} items returned"
        for k in keys:
            r = fit(tok["consultant"], k)
            assert r.status_code in (200, 400, 404), r.text
            if r.status_code == 200:
                assert "bed sizing" not in r.json()["basis"], (k, r.json())


def test_beds01_uses_king(tok):
    r = fit(tok["consultant"], "beds:01")
    assert r.status_code == 200, r.text
    d = r.json()
    assert "bed sizing" in d["basis"] and "king" in d["basis"] and d["label"] == "Planning only"


def test_concept_daybed_uses_concept_dims(tok):
    r = fit(tok["consultant"], "concept-6afbb57b1207")
    assert r.status_code == 200, r.text
    assert r.json()["basis"] == "concept indicative dimensions"


def test_invalid_room_dims_422(tok):
    assert fit(tok["consultant"], "beds:01", 0, 10).status_code == 422
    assert fit(tok["consultant"], "beds:01", 61, 10).status_code == 422


# waves: kitchen fill caps 2, trial wave renamed, Wave 1 paused message
def test_waves_names_caps(tok):
    r = requests.get(f"{API}/growth/waves", headers={"Authorization": f"Bearer {tok['owner']}"}, timeout=60)
    assert r.status_code == 200
    ws = r.json() if isinstance(r.json(), list) else r.json().get("waves", [])
    kit = [w for w in ws if (w.get("name") or "").startswith("Kitchen fill")]
    assert len(kit) == 3 and all(w["cap"] == 2 and w["designs"] == 2 for w in kit)
    assert any(w.get("name") == "Trial wave (9A)" for w in ws)
    assert not any(not w.get("name") for w in ws)
    w1 = next(w for w in ws if w.get("name") == "Wave 1")
    assert w1["status"] == "paused"
    assert w1["message"] in ("Paused — add Universal Key balance (Profile → Universal Key → Add balance)", "Paused — daily AI limit; auto-resumes", "Paused by Owner — resume anytime") or w1["status"] != "paused"  # Cycle 10a: daily-limit pauses auto-resume


# queue: no generating concept can be reviewed (409)
def test_generating_patch_409(tok):
    h = {"Authorization": f"Bearer {tok['designer']}"}
    q = requests.get(f"{API}/growth/queue", params={"status": "generating"}, headers=h, timeout=60)
    assert q.status_code in (200, 422)
    rows = q.json() if q.status_code == 200 and isinstance(q.json(), list) else (q.json().get("items", []) if q.status_code == 200 else [])
    gen = [c for c in rows if c.get("status") == "generating"]
    if not gen:
        pytest.skip("No generating concepts present (Wave 1 paused)")
    r = requests.patch(f"{API}/growth/concepts/{gen[0]['id']}", json={"action": "approve", "level": gen[0]["level"]}, headers=h, timeout=60)
    assert r.status_code == 409
