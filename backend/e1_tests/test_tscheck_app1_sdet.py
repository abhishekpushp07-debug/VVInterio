"""App1 (mobile) API lane: sign-in, search, money roles, measurement+note, share."""
import random
import uuid

from conftest import client_for, login

UNIT = "5c8e99951de3"  # Green Meadows C-1102


def _family(owner, tag):
    name = f"tscheck-app1sdet-{tag}-{uuid.uuid4().hex[:6]} family"
    mob = str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    r = owner.post("/families", json={"name": name, "mobile": mob, "consent": True, "unit_id": UNIT})
    assert r.status_code == 200, r.text
    j = r.json()
    return (j.get("id") or j["family"]["id"]), name


def test_signin_ok_and_wrong_password():
    assert login("consultant@vvinterio.test").status_code == 200
    r = login("consultant@vvinterio.test", "wrong-pass-123")
    assert r.status_code in (400, 401), r.text


def test_search_by_flat_and_name(owner, consultant):
    fid, name = _family(consultant, "search")
    ids = [f["id"] for f in consultant.get("/families", params={"q": name}).json()["families"]]
    assert fid in ids
    r = consultant.get("/families", params={"q": "C-1102"}).json()["families"]
    assert r and all("C-1102" in (f.get("flats") or []) or "C-1102" in f["name"] for f in r[:20])


def test_money_roles(owner, consultant):
    fid, _ = _family(owner, "money")
    assert owner.put(f"/cus2/families/{fid}/deal", json={"unit_id": UNIT, "value": 850000, "discount": 50000, "gst_pct": 18, "milestones": []}).status_code == 200
    assert owner.post(f"/cus2/families/{fid}/payments", json={"amount": 100000, "date": "2026-12-15", "mode": "UPI", "reference": "UTR1", "received_by": "tscheck", "unit_id": UNIT}).status_code == 200
    m = consultant.get(f"/cus2/families/{fid}/money")
    assert m.status_code == 200
    d = m.json()["deal"]
    assert d["total"] == 94400000 and d["paid_total"] == 10000000
    for email in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(email)
        r = c.get(f"/cus2/families/{fid}/money")
        assert r.status_code in (401, 403, 404), (email, r.status_code, r.text[:200])
        q = c.get(f"/families/{fid}/quotations")
        assert q.status_code in (401, 403, 404), (email, q.status_code, q.text[:200])


def test_measurement_and_note(owner, consultant):
    fid, _ = _family(owner, "meas")
    body = {"unit_id": UNIT, "date": "2026-12-16", "measured_by": "tscheck", "notes": "tscheck",
            "rooms": [{"room_id": "MBR01", "L": 16.5, "W": 14.25}, {"room_id": "BED01", "L": 13.0, "W": 12.5}]}
    r = consultant.post(f"/cus/families/{fid}/measurements", json=body)
    assert r.status_code == 200, r.text
    g = consultant.get(f"/cus/families/{fid}/measurements")
    assert g.status_code == 200 and "14.25" in g.text
    txt = f"tscheck-note-{uuid.uuid4().hex[:6]}"
    n = consultant.post(f"/cus/families/{fid}/notes", json={"text": txt})
    assert n.status_code == 200, n.text
    f = consultant.get(f"/families/{fid}")
    assert txt in f.text


def test_share_link(owner):
    fid, _ = _family(owner, "share")
    r = owner.post(f"/families/{fid}/shares", json={"unit_id": UNIT})
    assert r.status_code == 200, r.text
    lst = owner.get(f"/families/{fid}/shares")
    assert lst.status_code == 200 and len(lst.json().get("shares", lst.json())) >= 1
