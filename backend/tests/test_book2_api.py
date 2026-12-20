# BOOK2 — Draft book / draft PDF / Book options / older families filter / isolation / no prices (T1 regression)
import os
import re
import subprocess
import tempfile
import time

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for ln in open("/app/frontend/.env"):
        if ln.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = ln.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE_URL}/api"
SA, SB, SO = "272daee4b912", "3d20d9e02cc1", "46bb45511352"
FA, UA = "ded6ca02b224", "471dae3d8f0d"
FB, UB = "5a1c88effb78", "b5195ff31c8f"
FO, UO = "d4542db393ea", "e8cd3d70afcb"
PRICE = re.compile(r"₹|\bprice\b|\bmrp\b", re.I)


def login(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": "VVstudio#2026"}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def c():
    s = login("owner@vvinterio.test")
    yield s
    for f, u in ((FA, UA), (FO, UO)):  # leave defaults
        s.put(f"{API}/book2/options/{f}", json={"unit_id": u, "chapters": {}, "cover": None}, timeout=30)


def texts(b):
    return str(b)


class TestDraftBook:
    def test_draft_book_a(self, c):
        r = c.get(f"{API}/book2/{SA}/book", timeout=60)
        assert r.status_code == 200, r.text
        b = r.json()
        assert b.get("draft") and b.get("version") is None
        kinds = [p["kind"] for p in b["pages"]]
        assert kinds[0] == "cover" and kinds[1] == "home" and kinds[-1] == "closing"
        assert len(b["pages"][1]["rooms"]) == 8
        assert b["pages"][1].get("plan"), "2D plan missing on Your home"
        assert b["pages"][0].get("hero"), "cover photo missing"
        titles = [p["title"] for p in b["pages"]]
        assert any(t.startswith("InDesign · ") for t in titles)
        assert any(t.startswith("Inspiration · ") for t in titles)
        assert [p["n"] for p in b["pages"]] == list(range(1, b["total"] + 1))
        print("A pages", b["total"], titles)
        assert not PRICE.search(texts(b))

    def test_isolation_b(self, c):
        b = c.get(f"{API}/book2/{SB}/book", timeout=60).json()
        s = texts(b)
        assert "Only family B" in s
        assert "Hand-carved Sheesham" not in s
        assert not PRICE.search(s)

    def test_older_session_refused(self, c):
        r = c.get(f"{API}/book2/{SO}/book", timeout=30)
        assert r.status_code == 400

    def test_draft_pdf_time_and_mark(self, c):
        t = time.time()
        r = c.get(f"{API}/book2/{SA}/draft.pdf", timeout=60)
        dt = time.time() - t
        assert r.status_code == 200 and r.content[:4] == b"%PDF"
        print("draft pdf secs", round(dt, 1), len(r.content))
        assert dt < 20
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(r.content)
            f.flush()
            txt = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True).stdout
        pages = [p for p in txt.split("\f") if p.strip()]
        assert len(pages) >= 20
        assert all("draft" in p.lower() for p in pages), "a PDF page without Draft"
        assert not PRICE.search(txt)

    def test_no_auth(self):
        assert requests.get(f"{API}/book2/{SA}/book", timeout=30).status_code in (401, 403)


class TestOptions:
    def test_get_vv(self, c):
        o = c.get(f"{API}/book2/options/{FA}", params={"unit_id": UA}, timeout=60).json()
        assert o["vv"] is True and list(o["chapters"]) == ["home", "indesign", "rooms", "inspiration", "jewels", "closing"]  # HJ3 added Home Jewels
        assert len(o["covers"]) >= 1

    def test_unknown_chapter_and_foreign_unit(self, c):
        assert c.put(f"{API}/book2/options/{FA}", json={"unit_id": UA, "chapters": {"colours": False}}, timeout=30).status_code == 400
        assert c.put(f"{API}/book2/options/{FA}", json={"unit_id": UB, "chapters": {}}, timeout=30).status_code == 400
        assert c.get(f"{API}/book2/options/nonexist000", timeout=30).status_code == 404

    def test_toggle_indesign_and_cover(self, c):
        base = c.get(f"{API}/book2/{SA}/book", timeout=60).json()
        o = c.get(f"{API}/book2/options/{FA}", params={"unit_id": UA}, timeout=60).json()
        cov = o["covers"][-1]["asset_id"]
        r = c.put(f"{API}/book2/options/{FA}", json={"unit_id": UA, "chapters": {**o["chapters"], "indesign": False}, "cover": cov}, timeout=60)
        assert r.status_code == 200 and r.json()["chapters"]["indesign"] is False and r.json()["cover"] == cov
        b = c.get(f"{API}/book2/{SA}/book", timeout=60).json()
        assert not any(p["title"].startswith("InDesign") for p in b["pages"])
        assert b["pages"][0]["hero"] == cov
        c.put(f"{API}/book2/options/{FA}", json={"unit_id": UA, "chapters": {k: True for k in o["chapters"]}, "cover": None}, timeout=60)
        b2 = c.get(f"{API}/book2/{SA}/book", timeout=60).json()
        assert [p["title"] for p in b2["pages"]] == [p["title"] for p in base["pages"]]
        assert b2["pages"][0]["hero"] == base["pages"][0]["hero"]

    def test_older_filter_and_reset(self, c):
        base = c.get(f"{API}/book/families/{FO}", params={"unit_id": UO}, timeout=60)
        assert base.status_code == 200, base.text
        base = base.json()
        o = c.get(f"{API}/book2/options/{FO}", params={"unit_id": UO}, timeout=30).json()
        assert o["vv"] is False and set(o["chapters"]) == {"home", "rooms", "colours", "loved", "selections", "closing"}
        kinds = [p["kind"] for p in base["pages"]]
        print("older kinds", kinds)
        c.put(f"{API}/book2/options/{FO}", json={"unit_id": UO, "chapters": {"colours": False, "home": False}}, timeout=30)
        b = c.get(f"{API}/book/families/{FO}", params={"unit_id": UO}, timeout=60).json()
        assert not any(p["kind"] in ("palette", "home") for p in b["pages"])
        assert b["total"] == len(b["pages"]) == len([k for k in kinds if k not in ("palette", "home")])
        c.put(f"{API}/book2/options/{FO}", json={"unit_id": UO, "chapters": {}}, timeout=30)
        b2 = c.get(f"{API}/book/families/{FO}", params={"unit_id": UO}, timeout=60).json()
        assert b2["pages"] == base["pages"]
        p = c.get(f"{API}/book/families/{FO}/pdf", params={"unit_id": UO}, timeout=90)
        assert p.status_code == 200 and p.content[:4] == b"%PDF"
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(p.content)
            f.flush()
            txt = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True).stdout
        assert "draft" not in txt.lower()


class TestRoles:
    @pytest.mark.parametrize("email,ok", [("estimator@vvinterio.test", False), ("finance.maker@vvinterio.test", False), ("consultant@vvinterio.test", True)])
    def test_role_access(self, email, ok):
        s = login(email)
        r = s.get(f"{API}/book2/{SA}/book", timeout=60)
        print(email, r.status_code)
        assert (r.status_code == 200) == ok
