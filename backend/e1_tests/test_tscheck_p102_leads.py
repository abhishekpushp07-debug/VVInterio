from datetime import date, timedelta
import pytest
from conftest import client_for
from p102_helpers import phone, name, anon, outbox


@pytest.fixture(scope="module")
def desk():
    return client_for("frontdesk@vvinterio.test")


def new_web(slug):
    nm, ph = name(slug), phone()
    r = anon().post("/public/enquiry", json={"name": nm, "phone": ph, "society": "Green Meadows", "flat": "C-1102", "visit_type": "site", "message": "tscheck"})
    assert r.status_code == 200, r.text
    client_for("owner@vvinterio.test").get("/leads", params={"q": nm})  # lazy lead migration of new public enquiries
    return r.json()["id"], nm, ph


def test_website_enquiry_in_leads_and_migration(owner):
    before = owner.get("/leads/migration").json()["runs"][0]
    lid, nm, _ = new_web("web")
    x = owner.get(f"/leads/{lid}").json()
    assert x["source"] == "website" and x["society"] == "Green Meadows" and x["flat"] == "C-1102" and x["visit_type"] == "site" and x["stage"] == "New"
    assert x["timer"]["due_at"]
    runs = owner.get("/leads/migration").json()["runs"]
    base = runs[:1]  # run triggered by this test (suite run serially: -n0)
    assert base and all(r["before"] == r["after"] for r in base), base
    calc = owner.get("/leads", params={"source": "calculator"}).json()["leads"]
    assert any(l["estimate_ref"] for l in calc)


def test_walkin_duplicate_merge(owner):
    r = owner.post("/leads", json={"name": name("walk"), "phone": "", "source": "walk-in"})
    assert r.status_code == 400 and "10-digit mobile" in r.text
    ph = phone()
    a = owner.post("/leads", json={"name": name("walk"), "phone": ph, "source": "walk-in"}).json()
    assert a["source"] == "walk-in"
    b = owner.post("/leads", json={"name": name("walk2"), "phone": ph, "source": "phone"}).json()
    assert b["possible_duplicate"] is True
    owner.post(f"/leads/{b['id']}/notes", json={"text": "tscheck note B"})
    m = owner.post(f"/leads/{a['id']}/merge", json={"other_id": b["id"]})
    assert m.status_code == 200, m.text
    texts = " ".join(h["text"] for h in m.json()["history"])
    assert "Merged" in texts and ("tscheck note B" in texts or any("tscheck note B" in n.get("text", "") for n in m.json()["notes"]))


def test_assign_call_followups_overdue(owner, consultant):
    cid = consultant.get("/auth/me").json().get("id") if consultant.get("/auth/me").status_code == 200 else None
    lid, nm, _ = new_web("assign")
    lst = owner.get("/leads").json()
    cid = cid or next(c["id"] for c in lst["consultants"] if c["name"] == "Rohan Mehta")
    assert owner.patch(f"/leads/{lid}", json={"assigned_to": cid}).status_code == 200
    tom = (date.today() + timedelta(days=1)).isoformat()
    r = owner.post(f"/leads/{lid}/calls", json={"outcome": "No answer", "duration_min": 1, "next_step": "Call again", "follow_up": tom})
    assert r.status_code == 200, r.text
    x = owner.get(f"/leads/{lid}").json()
    assert x["calls"] and x["follow_up"].startswith(tom)
    lid2, _, _ = new_web("overdue")
    y = (date.today() - timedelta(days=2)).isoformat()
    assert owner.patch(f"/leads/{lid2}", json={"follow_up": y}).status_code == 200
    o = owner.get("/leads", params={"overdue": True}).json()
    assert any(l["id"] == lid2 and l["overdue"] for l in o["leads"]) and o["tiles"]["overdue"] >= 1


def test_lost_reason_required(owner):
    lid, _, _ = new_web("lost")
    r = owner.patch(f"/leads/{lid}", json={"stage": "Lost"})
    assert r.status_code == 400, r.text
    r = owner.patch(f"/leads/{lid}", json={"stage": "Lost", "lost_reason": "Budget"})
    assert r.status_code == 200 and r.json()["lost_reason"] == "Budget"


def test_privacy_other_consultant_and_masking(owner, desk):
    import uuid
    nm_ = f"tscheck-p102-other-{uuid.uuid4().hex[:6]}"  # own consultant (tscheck users are hidden from the picker since the leads clean-up, so take the id from /people)
    pr = owner.post("/people", json={"name": nm_, "email": f"{nm_}@vvinterio.test", "role": "Consultant", "branch": "Main showroom"})
    assert pr.status_code == 200, pr.text
    other = pr.json()["person"]["id"]
    lid, nm, ph = new_web("priv")
    assert owner.patch(f"/leads/{lid}", json={"assigned_to": other}).status_code == 200
    con = client_for("consultant@vvinterio.test")
    assert con.get(f"/leads/{lid}").status_code == 403
    assert all(l["id"] != lid for l in con.get("/leads", params={"q": nm}).json()["leads"])
    row = next(l for l in desk.get("/leads", params={"q": nm}).json()["leads"] if l["id"] == lid)
    assert row["phone_masked"] and "•" in row["phone"] and row["phone"].startswith(ph[:2]) and row["phone"].endswith(ph[-4:])


def test_convert_to_family(owner):
    lid, nm, ph = new_web("conv")
    r = owner.post(f"/leads/{lid}/convert")
    assert r.status_code == 200, r.text
    f = owner.get(f"/families/{r.json()['family_id']}").json()
    s = str(f)
    assert nm in s and ph in s and "Green Meadows" in s and "1102" in s
    x = owner.get(f"/leads/{lid}").json()
    assert x["family_id"] == r.json()["family_id"]


def test_template_csv_score(owner, consultant):
    lid, nm, _ = new_web("tmpl")
    r = owner.post(f"/leads/{lid}/message", json={"template": "callback"})
    assert r.status_code == 200, r.text
    msgs = outbox(owner, nm.split("-")[0] and nm)
    assert msgs and all("Not sent" in m["status"] for m in msgs)
    c = owner.get("/leads/export.csv")
    assert c.status_code == 200 and "text/csv" in c.headers["content-type"] and nm in c.text
    assert consultant.get("/leads/export.csv").status_code == 403
    l = owner.get("/leads", params={"q": nm}).json()
    assert l["leads"][0]["score_band"] in ("Hot", "Warm", "Cold") and set(l["tiles"]) >= {"new", "overdue"}
