import httpx
from conftest import BASE


def test_ledger_counts(owner):
    d = owner.get("/ledger").json()
    assert len(d["phases"]) == 32
    assert sum(len(p["pockets"]) for p in d["phases"]) == 800


def test_ledger_rejections(owner, consultant):
    r = owner.patch("/ledger/P32.25", json={"status": "Verified", "note": ""})
    assert r.status_code == 400, r.text
    r = owner.patch("/ledger/P32.25", json={"status": "Blocked", "note": ""})
    assert r.status_code == 400
    assert "Add the reason and missing input" in r.text
    r = consultant.patch("/ledger/P32.25", json={"status": "Active", "note": "tscheck"})
    assert r.status_code == 403


def test_openapi():
    assert httpx.get(f"{BASE}/openapi.json").status_code == 200
