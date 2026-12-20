# Iteration 116: FIX1 PDF power-up (box/undo, AI estimate, confidence) + trust follow-ups, against the live preview 'uitest FIX1' fixture
import os
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
BASE = BASE.rstrip("/")
PW = "VVstudio#2026"


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE}/api/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def ctx(owner):
    projs = owner.get(f"{BASE}/api/vv/projects").json()
    projs = projs.get("projects", projs) if isinstance(projs, dict) else projs
    p = next(p for p in projs if p.get("name") == "uitest FIX1")
    return p


def find_jobs(owner, mid):
    r = owner.get(f"{BASE}/api/vv/models/{mid}/pdfs")
    assert r.status_code == 200
    d = r.json()
    return d.get("pdfs", d.get("jobs", d)) if isinstance(d, dict) else d


# health / openapi
def test_health_openapi():
    assert requests.get(f"{BASE}/api/health").status_code == 200
    r = requests.get(f"{BASE}/api/openapi.json")
    assert r.status_code == 200 and "/api/vv/pdfs/candidates/{cid}/box" in r.json()["paths"]


# paid-ai overview caps + currency split
def test_paid_ai_overview(owner):
    r = owner.get(f"{BASE}/api/paid-ai/overview")
    assert r.status_code == 200, r.text
    d = r.json()
    print(str(d)[:1500])
    s = str(d)
    assert "month_inr" in s and "month_usd" in s
    feats = d.get("features") or d.get("items") or []
    for f in feats:
        lab = f.get("label") or f.get("name") or ""
        if "₹" in lab:
            assert f.get("cap") is not None, f


JID = "pdf-eb76368341cd"  # 'uitest FIX1' · fix1-complex.pdf (live)
SIMPLE = "pdf-9131fda51bb1"  # 'uitest FIX1' · fix1-catalogue.pdf


def review(s, jid=JID):
    r = s.get(f"{BASE}/api/vv/pdfs/{jid}")
    assert r.status_code == 200, r.text
    return {g["page"]: g for g in r.json()["pages"]}


def emb(g):
    return [c for c in g["candidates"] if c["kind"] == "embedded"]


# free tier read of the complex catalogue
def test_complex_free_read(owner):
    p = review(owner)
    p2 = emb(p[2])
    assert len(p2) == 4 and {c["pick"]["name"] for c in p2} >= {"Aria lamp"} and "LA-300" in {c["suggested"].get("code") for c in p2}
    p3 = emb(p[3])
    assert len(p3) == 6 and all(c["pick"]["name"] for c in p3)
    p6 = emb(p[6])
    assert len(p6) == 3 and {c["pick"]["category"] for c in p6} == {"Cushion", "Lamp", "Vase"}
    p7 = emb(p[7])
    assert len(p7) == 1 and p7[0]["confidence"] < 0.6 and p7[0]["review"] is True


def test_complex_category_from_name_p3(owner):
    """Roshni clock should be category Clock (bug check)."""
    c = next(c for c in emb(review(owner)[3]) if c["pick"]["name"] == "Roshni clock")
    assert c["pick"]["category"] == "Clock", c["pick"]


# box set / undo
def test_box_set_and_undo(owner):
    c = emb(review(owner)[2])[0]
    cid, old = c["id"], c["pbox"]
    # clean any leftover history first
    while owner.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box/undo").status_code == 200:
        pass
    new = [0.07, 0.09, 0.44, 0.44]
    r = owner.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box", json={"box": new})
    assert r.status_code == 200, r.text
    assert r.json()["pbox"] == new and r.json()["undo"] is True
    got = next(x for x in emb(review(owner)[2]) if x["id"] == cid)
    assert got["pbox"] == new
    r = owner.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box/undo")
    assert r.status_code == 200 and r.json()["pbox"] == old and r.json()["undo"] is False
    r = owner.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box/undo")
    assert r.status_code == 409


@pytest.mark.parametrize("box", [[0.5, 0.1, 0.4, 0.3], [0, 0, 1.2, 0.5], [0.1, 0.1, 0.11, 0.5], [-0.1, 0, 0.5, 0.5]])
def test_box_bad(owner, box):
    cid = emb(review(owner)[2])[0]["id"]
    r = owner.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box", json={"box": box})
    assert r.status_code == 400, r.text


def test_box_wrong_len_422(owner):
    cid = emb(review(owner)[2])[0]["id"]
    r = owner.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box", json={"box": [0.1, 0.1, 0.5]})
    assert r.status_code in (400, 422)


def test_box_consultant_403(owner, consultant):
    cid = emb(review(owner)[2])[0]["id"]
    assert consultant.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box", json={"box": [0.1, 0.1, 0.5, 0.5]}).status_code == 403
    assert consultant.post(f"{BASE}/api/vv/pdfs/candidates/{cid}/box/undo").status_code == 403


def test_box_designer_ok(owner):
    d = login("designer@vvinterio.test")
    c = emb(review(owner)[2])[1]
    r = d.post(f"{BASE}/api/vv/pdfs/candidates/{c['id']}/box", json={"box": [0.5, 0.09, 0.88, 0.44]})
    assert r.status_code == 200
    assert d.post(f"{BASE}/api/vv/pdfs/candidates/{c['id']}/box/undo").json()["pbox"] == c["pbox"]


def test_box_unknown_404(owner):
    assert owner.post(f"{BASE}/api/vv/pdfs/candidates/pc-nope/box", json={"box": [0.1, 0.1, 0.5, 0.5]}).status_code == 404


# AI estimate (GET only, never run)
def test_ai_estimate(owner):
    r = owner.get(f"{BASE}/api/vv/pdfs/{JID}/ai")
    assert r.status_code == 200
    e = r.json()["estimate"]
    assert e["model"] == "Gemini 3 Flash vision" and e["pages"] > 0 and e["per_100_pages"] <= 0.5 and e["cap"] == 0.5
    assert e["up_to"] >= e["dollars"]


def test_simple_review(owner):
    p = review(owner, SIMPLE)
    assert sum(len(emb(g)) for g in p.values()) > 0


# FIX1 trust follow-up on model 07e6b8ade998
def test_model_gaps(owner):
    r = owner.get(f"{BASE}/api/vv/models/07e6b8ade998")
    assert r.status_code == 200, r.text
    m = r.json()
    print(m["gaps_list"])
    for g in m["gaps_list"]:
        assert "gallery link" not in str(g).lower() or "walkthrough or gallery" in str(g).lower()
