import random
import uuid

import httpx
import pytest

from conftest import BASE, client_for

NS = f"tscheck-cus1-{uuid.uuid4().hex[:6]}"
ROOMS = [{"tab": "living", "name": "Living", "L": 14, "W": 12}, {"tab": "master", "name": "Master bedroom", "L": 12, "W": 11},
         {"tab": "kitchen", "name": "Kitchen", "L": 10, "W": 8}]
S = {}


def mobile():
    return str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


@pytest.fixture(scope="module")
def fd():
    return client_for("frontdesk@vvinterio.test")


def test_plans_and_sim_flat(owner, fd):
    r = owner.post("/cus/plans", json={"name": f"{NS} 3 BHK Type 1", "rooms": ROOMS})
    assert r.status_code == 200, r.text
    S["plan"] = r.json()["id"]
    d = owner.post(f"/cus/plans/{S['plan']}/duplicate", json={"name": f"{NS} 3 BHK Type 2"})
    assert d.status_code == 200, d.text
    assert fd.post("/cus/plans", json={"name": f"{NS} fd", "rooms": ROOMS}).status_code == 403
    s = owner.post("/sim/societies", json={"name": f"{NS} Society", "city": "Pune"})
    assert s.status_code == 200, s.text
    S["soc"] = s.json()["id"]
    assert owner.post(f"/sim/societies/{S['soc']}/towers", json={"names": "T1"}).status_code == 200
    S["tower"] = [x for x in owner.get(f"/sim/societies/{S['soc']}").json()["towers"] if x["code"] == "T1"][0]["id"]
    f = owner.post(f"/sim/towers/{S['tower']}/flats", json={"code": "703", "rooms": ROOMS, "plan_id": S["plan"]})
    assert f.status_code == 200, f.text
    S["flat"] = f.json()["id"]
    before = owner.get(f"/sim/flats/{S['flat']}").json()["rooms"]
    e = owner.put(f"/cus/plans/{S['plan']}", json={"name": f"{NS} 3 BHK Type 1", "rooms": [dict(x, L=20) for x in ROOMS]})
    assert e.status_code == 200 and "keep their sizes" in e.json()["message"], e.text
    after = owner.get(f"/sim/flats/{S['flat']}").json()["rooms"]
    assert [x["L"] for x in before] == [x["L"] for x in after]
    fl = owner.get(f"/sim/towers/{S['tower']}").json()["flats"]
    assert any(x["code"] == "703" and x.get("plan_name") == f"{NS} 3 BHK Type 1" for x in fl)


def test_personal_homes_builtin(owner):
    assert owner.patch("/sim/societies/personal-homes", json={"name": "x", "city": ""}).status_code == 403
    assert owner.post("/sim/societies/personal-homes/towers", json={"names": "A"}).status_code == 400
    h = owner.post("/cus/homes", json={"code": f"{NS} Rose Villa", "rooms": ROOMS})
    assert h.status_code == 200 and h.json()["code"] == f"{NS} Rose Villa", h.text
    S["home"] = h.json()["id"]


def test_family_homes_main_notes(owner):
    f = owner.post("/families", json={"name": f"{NS} Family", "mobile": mobile(), "unit_id": S["home"], "consent": True})
    assert f.status_code in (200, 201), f.text
    S["fam"] = f.json().get("id") or f.json().get("family", {}).get("id")
    r = owner.post("/cus/homes", json={"code": "705", "rooms": ROOMS, "society_id": S["soc"], "tower_id": S["tower"], "family_id": S["fam"]})
    assert r.status_code == 200, r.text
    S["flat2"] = r.json()["id"]
    assert owner.post(f"/cus/families/{S['fam']}/main", json={"unit_id": S["flat2"]}).status_code == 200
    hs = owner.get(f"/cus/families/{S['fam']}/homes").json()
    assert hs["main"] == S["flat2"] and len(hs["homes"]) == 2
    assert not any("HOME-" in (x.get("label") or "") for x in hs["homes"])
    assert owner.post(f"/cus/families/{S['fam']}/notes", json={"text": "tscheck note"}).status_code == 200
    fl = owner.get("/cus/places/flats", params={"society_id": S["soc"], "tower_id": S["tower"], "q": "703"}).json()["flats"]
    assert [x["code"] for x in fl] == ["703"]


def test_measurement_family_copy_only(owner):
    fam = owner.get(f"/families/{S['fam']}").json()
    rid = [x for x in fam["flats"] if x["unit_id"] == S["flat2"]][0]["rooms"][0]["room_id"]
    before = owner.get(f"/sim/flats/{S['flat2']}").json()["rooms"]
    m = owner.post(f"/cus/families/{S['fam']}/measurements", json={"unit_id": S["flat2"], "date": "2026-12-01", "measured_by": "tscheck",
                                                                   "rooms": [{"room_id": rid, "name": "Living", "L": 15.5, "W": 12}]})
    assert m.status_code == 200, m.text
    hist = owner.get(f"/cus/families/{S['fam']}/measurements").json()["measurements"]
    assert [h for h in hist if h["id"] == m.json()["id"]][0]["rooms"][0]["dL"] == 1.5
    assert owner.post(f"/cus/measurements/{m.json()['id']}/apply").status_code == 200
    after = owner.get(f"/sim/flats/{S['flat2']}").json()["rooms"]
    assert [(x["L"], x["W"]) for x in before] == [(x["L"], x["W"]) for x in after]


def test_documents_and_privacy(owner):
    fid = S["fam"]
    r = owner.post(f"/cus/families/{fid}/docs", files={"file": ("tscheck.pdf", b"%PDF-1.4 t", "application/pdf")}, data={"category": "Plans"})
    assert r.status_code == 200, r.text
    did = r.json()["id"]
    j = owner.post(f"/cus/families/{fid}/docs", files={"file": ("tscheck.jpg", b"\xff\xd8\xff jpg", "image/jpeg")}, data={"category": "Photos"})
    assert j.status_code == 200, j.text
    exe = owner.post(f"/cus/families/{fid}/docs", files={"file": ("x.exe", b"MZ", "application/octet-stream")}, data={"category": "Other"})
    assert exe.status_code == 400 and "isn't supported" in exe.text
    big = owner.post(f"/cus/families/{fid}/docs", files={"file": ("big.pdf", b"0" * (30 * 1024 * 1024), "application/pdf")}, data={"category": "Other"})
    assert big.status_code == 413 and "max 25 MB" in big.text
    assert httpx.get(f"{BASE}/cus/docs/{did}/file").status_code == 401
    est = client_for("estimator@vvinterio.test")
    assert est.get(f"/cus/docs/{did}/file").status_code == 403
    assert est.get(f"/cus/families/{fid}/docs").status_code == 403
    p = owner.patch(f"/cus/docs/{did}", json={"name": "tscheck-renamed.pdf", "category": "Agreement"})
    assert p.status_code == 200 and p.json()["category"] == "Agreement"
    assert owner.post(f"/cus/docs/{did}/delete").status_code == 200
    assert owner.post(f"/cus/docs/{did}/restore").status_code == 200
    print("NS", NS, "fam", fid)
