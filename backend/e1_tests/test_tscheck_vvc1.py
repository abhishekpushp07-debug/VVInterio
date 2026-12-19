"""VVC1 — Customers inside Veena Vatika (REQ-2075..2093, Q-1909/1911/1912): list + search + filters, add + duplicate phone, profile, notes / log,
stage log, connect flat, one owner per flat (Move here: Owner / Sales Manager only, Undo), several flats, unlink, flat dialog lookup, main list hides VV,
adopt + Undo, delete refused with a confirmed book / soft delete + Undo, attachments in storage, roles, no prices."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

NAME = "tscheck VVC1"


@pytest.fixture(scope="module")
def fx():
    from uitest_vvc1_fixture import drop, make
    out = make(NAME, n=600)
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fd():
    return client_for("frontdesk@vvinterio.test")


@pytest.fixture(scope="module")
def sm():
    return client_for("sales.manager@vvinterio.test")


def test_list_search_filters_and_speed(fx, o):  # REQ-2075, Q-1909
    P = fx["project"]
    times = []
    for _ in range(5):
        t = time.time()
        d = o.get("/vv/customers", params={"project": P}).json()
        times.append(time.time() - t)
    assert d["total"] == 602 and sorted(times)[2] < 0.4, times
    s = lambda **k: o.get("/vv/customers", params={"project": P, **k}).json()  # noqa: E731
    assert [c["name"] for c in s(q=f"{fx['pre']}00000001")["customers"]] == [f"{NAME} Mehta family"]
    assert [c["name"] for c in s(q="Olive 101")["customers"]] == [f"{NAME} Mehta family"] and s(q="mehta")["shown"] == 1
    d = s(tower=fx["towers"]["Olive"], stage="Lead")
    assert d["shown"] == d["counts"]["Lead"] > 0 and all(c["stage"] == "Lead" and any(f["tower_id"] == fx["towers"]["Olive"] for f in c["flats"]) for c in d["customers"])
    assert "•" in d["customers"][0]["phone"]


def test_add_duplicate_profile_log_stage(fx, fd, o):  # REQ-2076..2080, JRN-1561/1562/1566
    P = fx["project"]
    r = fd.post(f"/vv/projects/{P}/customers", json={"name": f"{NAME} Sharma", "mobile": f"{fx['pre']}00000099", "members": [
        {"name": "Ravi Sharma", "relation": "Self", "phone": f"{fx['pre']}00000099", "primary": True}, {"name": "Sita Sharma", "relation": "Spouse", "email": "sita@example.com"}]})
    assert r.status_code == 200, r.text
    c = r.json()
    assert c["stage"] == "Lead" and c["primary"]["name"] == "Ravi Sharma" and len(c["members"]) == 2 and c["project"]["id"] == P
    assert db.projects.find_one({"id": c["id"]})["project_scope"] == P
    d = fd.post(f"/vv/projects/{P}/customers", json={"name": "Other", "mobile": f"{fx['pre']}00000099"})
    assert d.status_code == 409 and d.json()["error"]["message"] == f"This phone belongs to {NAME} Sharma family ({NAME})" and f"existing:{c['id']}" in d.json()["error"]["fields"]
    assert db.projects.count_documents({"kind": "family", "family.mobile": fx["pre"] + "00000099"}) == 1
    out = fd.post(f"/vv/projects/{P}/customers", json={"name": "Other", "mobile": f"{fx['pre']}00000003"})  # the outside family's phone (main Families)
    assert out.status_code == 409 and f"existing:{fx['outside']}" in out.json()["error"]["fields"]
    e = fd.post(f"/vv/customers/{c['id']}/log", json={"kind": "call", "text": "Called — visit on Sunday"}).json()
    assert e["by"] == "Neha Joshi" and e["at"]
    p = fd.post(f"/vv/customers/{c['id']}/stage", json={"stage": "Visit booked"}).json()
    assert p["stage"] == "Visit booked" and p["stage_log"][-1]["from"] == "Lead" and p["stage_log"][-1]["by"] == "Neha Joshi"
    assert p["log"][0]["text"] == "Called — visit on Sunday" and any("Stage Lead → Visit booked" in t["text"] for t in p["timeline"])
    assert fd.patch(f"/vv/customers/{c['id']}", json={"mobile": f"{fx['pre']}00000001"}).status_code == 409
    assert fd.post(f"/vv/projects/{P}/customers", json={"name": "Typo", "mobile": f"{fx['pre']}000005551"}).status_code == 400  # 11 digits
    assert fd.post(f"/vv/projects/{P}/customers", json={"name": "Typo", "mobile": f"+91 {fx['pre']}00000099"}).status_code == 409  # +91 is the same phone
    fx["sharma"] = c["id"]


def test_connect_move_undo_unlink(fx, fd, sm, o):  # REQ-2081..2085, JRN-1563/1564/1565, Q-1911
    sh, me = fx["sharma"], fx["mehta"]
    r = fd.post(f"/vv/customers/{sh}/flats", json={"unit_id": fx["olive_116"]})
    assert r.status_code == 200 and [f["name"] for f in r.json()["flats"]] == ["Olive 116"]
    u = o.get(f"/vv/units/{fx['olive_116']}/customer").json()
    assert u["family"]["id"] == sh and u["name"] == "Olive 116"
    no = fd.post(f"/vv/customers/{me}/flats", json={"unit_id": fx["olive_116"]})
    assert no.status_code == 409 and "can_move:0" in no.json()["error"]["fields"] and "only the Owner or a Sales Manager" in no.json()["error"]["message"]
    assert fd.post(f"/vv/customers/{me}/flats", json={"unit_id": fx["olive_116"], "move": True}).status_code == 403
    ask = sm.post(f"/vv/customers/{me}/flats", json={"unit_id": fx["olive_116"]})
    assert ask.status_code == 409 and ask.json()["error"]["message"] == f"Olive 116 belongs to {NAME} Sharma family — Move here?"
    mv = sm.post(f"/vv/customers/{me}/flats", json={"unit_id": fx["olive_116"], "move": True}).json()
    assert mv["undo"] == {"kind": "move", "unit_id": fx["olive_116"], "from": sh, "from_name": f"{NAME} Sharma family"}
    assert db.projects.count_documents({"kind": "family", "flats.unit_id": fx["olive_116"]}) == 1
    sm.post(f"/vv/customers/{me}/flats/{fx['olive_116']}/undo-move", json={"back_to": sh})
    assert o.get(f"/vv/units/{fx['olive_116']}/customer").json()["family"]["id"] == sh
    two = fd.post(f"/vv/customers/{sh}/flats", json={"unit_id": fx["pearl_202"]}).json()
    assert sorted(f["name"] for f in two["flats"]) == ["Olive 116", "Pearl 202"]
    un = fd.post(f"/vv/customers/{sh}/flats/{fx['pearl_202']}/unlink").json()
    assert [f["name"] for f in un["flats"]] == ["Olive 116"] and un["undo"]["kind"] == "unlink"
    assert o.get(f"/vv/units/{fx['pearl_202']}/customer").json()["family"] is None
    pk = o.get(f"/vv/projects/{fx['project']}/flat-picker", params={"tower": fx["towers"]["Olive"], "q": "116"}).json()["flats"]
    assert [(x["name"], x["owner"]["id"]) for x in pk] == [("Olive 116", sh)]
    used = {x["code"]: x["used"] for f in o.get(f"/vv/towers/{fx['towers']['Olive']}").json()["floors"] for x in f["flats"]}
    assert used["116"] == f"Used by {NAME} Sharma family"
    owners = {}
    for f in db.projects.find({"kind": "family", "project_scope": fx["project"]}, {"flats.unit_id": 1}):
        for x in f.get("flats") or []:
            owners[x["unit_id"]] = owners.get(x["unit_id"], 0) + 1
    assert max(owners.values()) == 1  # Q-1911: no flat with two owner families


def test_main_list_hides_vv_and_adopt_undo(fx, o):  # REQ-2086/2087/2089
    lst = o.get("/families").json()
    ids = {r["id"] for r in lst["families"]}
    assert fx["mehta"] not in ids and fx["outside"] in ids and lst["vv_hidden"]["count"] >= 602 and "managed in Veena Vatika → Customers" in lst["vv_hidden"]["text"]
    assert o.get(f"/families/{fx['mehta']}").json()["project_scope"] == fx["project"]  # the old URL redirects in the app from this
    cand = o.get(f"/vv/projects/{fx['project']}/adoptable", params={"q": f"{NAME} outside"}).json()["families"]
    assert [c["id"] for c in cand] == [fx["outside"]]
    before = db.projects.find_one({"id": fx["outside"]}, {"_id": 0, "timeline": 0, "updated_at": 0})
    assert o.post(f"/vv/projects/{fx['project']}/customers/adopt", json={"family_id": fx["outside"]}).status_code == 200
    after = db.projects.find_one({"id": fx["outside"]}, {"_id": 0, "timeline": 0, "updated_at": 0})
    assert {k for k in set(before) | set(after) if before.get(k) != after.get(k)} == {"project_scope"}  # scope only
    assert fx["outside"] not in {r["id"] for r in o.get("/families").json()["families"]}
    assert client_for("sales.manager@vvinterio.test").post(f"/vv/customers/{fx['outside']}/unadopt").status_code == 403
    o.post(f"/vv/customers/{fx['outside']}/flats", json={"unit_id": fx["olive_120"]})
    r = o.post(f"/vv/customers/{fx['outside']}/unadopt")
    assert r.status_code == 409 and "Unlink Olive 120 first" in r.text  # flats connected inside VV stay in VV
    o.post(f"/vv/customers/{fx['outside']}/flats/{fx['olive_120']}/unlink")
    assert o.post(f"/vv/customers/{fx['mehta']}/unadopt").status_code == 409  # created in VV
    assert o.post(f"/vv/customers/{fx['outside']}/unadopt").status_code == 200
    assert "project_scope" not in db.projects.find_one({"id": fx["outside"]})


def test_delete_rules_and_undo(fx, o, fd, sm):  # REQ-2090
    r = o.post(f"/vv/customers/{fx['kapoor_confirmed']}/delete")
    assert r.status_code == 409 and r.json()["error"]["message"] == "Has a confirmed book — archive instead"
    assert fd.post(f"/vv/customers/{fx['mehta']}/delete").status_code == 403
    assert sm.post(f"/vv/customers/{fx['mehta']}/delete").status_code == 200
    assert db.projects.find_one({"id": fx["mehta"]})["kind"] == "family_deleted"
    assert fx["mehta"] not in {c["id"] for c in o.get("/vv/customers", params={"project": fx["project"]}).json()["customers"]}
    assert sm.post(f"/vv/customers/{fx['mehta']}/restore").status_code == 200
    assert o.get(f"/vv/customers/{fx['mehta']}").status_code == 200
    assert sm.post(f"/vv/customers/{fx['kapoor_confirmed']}/archive", json={"archived": True}).json()["archived"] is True
    assert fx["kapoor_confirmed"] not in {c["id"] for c in o.get("/vv/customers", params={"project": fx["project"]}).json()["customers"]}
    sm.post(f"/vv/customers/{fx['kapoor_confirmed']}/archive", json={"archived": False})


def test_attachments_in_storage(fx, fd):  # REQ-2091
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
    x = fd.post(f"/vv/customers/{fx['mehta']}/files", files={"file": ("plan.pdf", pdf, "application/pdf")}).json()
    doc = db.projects.find_one({"id": fx["mehta"]})["vv"]["files"][-1]
    assert doc["path"].startswith(f"vvc1/{fx['mehta']}/") and "data" not in doc and len(str(doc)) < 400
    g = fd.get(f"/vv/customers/{fx['mehta']}/files/{x['id']}")
    assert g.status_code == 200 and g.content == pdf and g.headers["content-type"] == "application/pdf" and g.headers["content-disposition"].startswith("inline")
    assert fd.post(f"/vv/customers/{fx['mehta']}/files", files={"file": ("x.txt", b"hi", "text/plain")}).status_code == 400
    assert fd.delete(f"/vv/customers/{fx['mehta']}/files/{x['id']}").status_code == 200


def test_roles_and_no_prices(fx):  # REQ-2092, JRN-1573
    est = client_for("estimator@vvinterio.test")
    d = est.get("/vv/customers", params={"project": fx["project"]}).json()
    assert d["can_edit"] is False and d["total"] >= 600
    p = est.get(f"/vv/customers/{fx['mehta']}").json()
    assert p["can_edit"] is False and p["can_move"] is False and "•" in p["phone"] and all("•" in m["phone"] for m in p["members"] if m["phone"])
    assert est.post(f"/vv/customers/{fx['mehta']}/log", json={"kind": "note", "text": "x"}).status_code == 403
    assert est.post(f"/vv/projects/{fx['project']}/customers", json={"name": "x", "mobile": f"{fx['pre']}00000555"}).status_code == 403
    assert client_for("designer@vvinterio.test").post(f"/vv/customers/{fx['mehta']}/stage", json={"stage": "Lead"}).status_code == 403
    blob = str(p).lower() + str(d).lower()
    assert not any(w in blob for w in ("₹", "price", "budget_band", "quotation", "estimate_ref"))
