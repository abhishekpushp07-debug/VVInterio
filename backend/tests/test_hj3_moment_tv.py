# HJ3 — Room complete moment + TV mirror (regression, T1). Run fixture --reset before.
import os
import time

import pytest
import requests

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
SID = "42762828a734"


@pytest.fixture(scope="module")
def s():
    x = requests.Session()
    r = x.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    assert r.status_code == 200
    x.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return x


def study(s):
    d = s.get(f"{BASE}/hj3/{SID}/store", timeout=60).json()
    return next(r["id"] for r in d["rooms"] if r["name"] == "Study")


def tv(s):
    code = s.post(f"{BASE}/present/{SID}/tv", timeout=30).json()["code"]
    return requests.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]


# Room complete moment: once per room per meeting, 4 s on TV, never on load
def test_moment(s):
    rid = study(s)
    t = tv(s)
    assert "moment" not in requests.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()
    pick = {"key": "uhj3:wallart", "kind": "specific", "title": "Wall art pick", "rooms": [rid], "category_name": "Wall art"}
    r = s.post(f"{BASE}/card1/{SID}/heart", json=pick, timeout=60)
    assert r.status_code == 200, r.text
    c = r.json()["complete"]
    assert c and c["message"] == "Study is complete — see Home Jewels for Study"
    st = requests.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()
    assert st["moment"]["text"] == "Study is complete"
    t0 = time.time()  # REL3: poll instead of fixed sleeps (under suite load one TV read can take > 2 s)
    while "moment" in requests.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json():
        assert time.time() - t0 < 20, "the moment never cleared"
        time.sleep(0.5)
    assert time.time() - t0 >= 2, "the moment cleared too early"
    s.post(f"{BASE}/card1/{SID}/unheart", json={"key": "uhj3:wallart"}, timeout=60)
    assert s.post(f"{BASE}/card1/{SID}/heart", json=pick, timeout=60).json()["complete"] is None
    s.post(f"{BASE}/card1/{SID}/unheart", json={"key": "uhj3:wallart"}, timeout=60)


# TV mirrors jewels room; unapproved never on TV
def test_tv_jewels(s):
    rid = study(s)
    s.patch(f"{BASE}/present/{SID}", json={"chapter": "jewels", "focus": {"jewel_room": rid}}, timeout=30)
    t = tv(s)
    j = requests.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()["jewels"]
    assert j["line"] == "Little things that make Study yours"
    keys = {c["key"] for c in j["cards"]}
    assert "jewel:uhj3-14" not in keys and "jewel:uhj3-15" not in keys
    w = s.get(f"{BASE}/hj3/{SID}/store?room=whole", timeout=60).json()
    ids = {c["id"] for c in w["items"]}
    assert "uhj3-14" not in ids and "uhj3-15" not in ids
    assert "₹" not in str(w)


# Settings: designer forbidden; unauth
def test_settings_perms(s):
    d = requests.post(f"{BASE}/auth/login", json={"email": "designer@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    assert requests.put(f"{BASE}/hj3/settings", json={"chapter": False}, headers={"Authorization": f"Bearer {d}"}, timeout=30).status_code == 403
    assert requests.get(f"{BASE}/hj3/settings", timeout=30).status_code in (401, 403)
    assert s.get(f"{BASE}/hj3/settings", timeout=30).json()["chapter"] is True
