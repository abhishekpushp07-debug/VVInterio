"""Cycle 10.5a · navigation (quick finder, breadcrumbs) + DEMO data (counts, isolation, archive / restore). Assumes demo data is loaded; restores the state it found."""
import sys
import time

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

LOCAL = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def tok():
    t = {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "estimator")}
    if not db.sites.count_documents({"demo": True, "archived": {"$ne": True}}):
        call("POST", "/demo/load", token=t["owner"])
        wait(t)
    yield t
    call("PATCH", "/demo/settings", {"include_demo": False}, token=t["owner"])


def wait(t):
    for _ in range(90):
        if call("GET", "/demo", token=t["owner"])[1]["job"]["state"] != "running":
            return
        time.sleep(2)


def test_jrn396_finder_c1102_fast_and_role_aware(tok):
    ms = []
    for _ in range(5):
        t0 = time.perf_counter()
        s, d = call("GET", "/nav/find?q=C-1102", token=tok["owner"])
        ms.append(time.perf_counter() - t0)
        assert s == 200
    assert max(ms) <= 0.5, ms
    assert d["results"][0]["title"] == "Green Meadows C-1102" and d["results"][0]["to"].endswith("/flats/C-1102")
    fam = call("GET", "/nav/find?q=Arjun", token=tok["owner"])[1]["results"]
    assert any(r["kind"] == "family" and r["demo"] for r in fam) and all("*" in r["sub"] or "98000" not in r["sub"] for r in fam)
    assert not any(r["kind"] in ("family", "lead") for r in call("GET", "/nav/find?q=Arjun", token=tok["estimator"])[1]["results"])
    assert call("GET", "/nav/find?q=a", token=tok["owner"])[1]["results"] == []
    assert requests.get(f"{LOCAL}/nav/find?q=C-1102", timeout=20).status_code == 401


def test_jrn394_breadcrumbs(tok):
    c = call("GET", "/nav/crumbs?path=/societies/dcd379aacebe/flats/C-1102", token=tok["consultant"])[1]["crumbs"]
    assert [x["label"] for x in c][:2] == ["Societies", "Green Meadows"] and c[-1]["label"] == "C-1102" and c[2]["label"].startswith("Tower C")
    assert call("GET", "/nav/crumbs?path=/studio/home", token=tok["consultant"])[1]["crumbs"] == []


def test_jrn400_402_403_demo_dataset(tok):
    import archive_residue  # REL3: like c10_3_step0, residue older than 10 min (earlier suite chunks) is archived first
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    archive_residue.run(db, before=(_dt.now(_tz.utc) - _td(minutes=10)).isoformat(), keep_fixtures=True)
    names = [p["name"] for p in call("GET", "/masters/projects", token=tok["owner"])[1]["projects"]]
    # QA1 (stale): later phases added real projects (e.g. the Owner's plan projects); the demo dataset is still all there
    assert {"Aranya Heights", "Green Meadows", "Lotus Crest", "Skyline Residency", "Palm Grove", "Sea Breeze Towers"} <= set(names)
    from datetime import datetime, timedelta, timezone
    from bson import ObjectId  # QA1 (isolation): tscheck projects made by the other worker during this run are archived at the end
    fresh = {x["name"] for x in db.sites.find({"_id": {"$gte": ObjectId.from_datetime(datetime.now(timezone.utc) - timedelta(minutes=30))}}, {"name": 1})}
    standing = set(db.sites.distinct("name", {"test_only": True}))  # REL3: exact-id e1 fixtures (test_only) stand between runs by design
    assert not any("tscheck" in n.lower() for n in names if n not in fresh and n not in standing)
    fams = [f for f in call("GET", "/families", token=tok["consultant"])[1]["families"] if f["demo"]]
    assert len(fams) == 12 and {f["status"] for f in fams} == {"New", "In meeting", "Selected", "Confirmed"}
    conf = [f for f in fams if f["status"] == "Confirmed"]
    assert len(conf) == 4
    rv = call("GET", f"/families/{conf[0]['id']}/review", token=tok["consultant"])[1]
    v = rv["version"] if isinstance(rv["version"], list) else rv.get("versions") or rv["version"]
    ref = (v[-1] if isinstance(v, list) else v)["ref"]
    r = requests.get(f"{LOCAL}/families/{conf[0]['id']}/selections/{ref}/pdf", headers={"Authorization": f"Bearer {tok['consultant']}"}, timeout=60)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    leads = [x for x in call("GET", "/leads", token=tok["owner"])[1]["leads"] if x["demo"]]
    assert len(leads) == 20 and {x["stage"] for x in leads} >= {"New", "Contacted", "Visit booked", "Visited", "Selected", "Quoted", "Won", "Lost"}
    assert {x["source"] for x in leads} == {"website", "calculator", "walk-in", "phone"}
    vs = list(db.visits.find({"demo": True, "archived": {"$ne": True}}))
    assert len(vs) == 15 and sum(v["status"] == "No-show" for v in vs) == 1 and sum(v["status"] == "Checked in" for v in vs) >= 1
    ids = [s["id"] for s in db.sites.find({"demo": True})]
    for sid in ids:
        assert db.packages.count_documents({"layout_id": {"$in": db.layouts.distinct("id", {"site_id": sid})}, "active_rev": {"$ne": None}}) >= 3
    pub = [s["name"] for s in requests.get(f"{LOCAL}/public/site", timeout=30).json()["societies"]]
    assert {"Lotus Crest", "Skyline Residency", "Palm Grove", "Sea Breeze Towers"} <= set(pub)
    fam = db.projects.find_one({"kind": "family", "demo": {"$ne": True}, "archived": {"$ne": True}, "flats.0": {"$exists": True}}, {"id": 1})
    if fam:
        off = call("GET", f"/families/{fam['id']}/offer", token=tok["consultant"])[1]["offer"]
        assert not off or not db.offers.find_one({"id": off["id"], "demo": True})


def test_jrn405_407_isolation(tok):
    o = tok["owner"]
    call("PATCH", "/demo/settings", {"include_demo": False}, token=o)
    off = call("GET", "/families", token=o)[1]["counts"]
    call("PATCH", "/demo/settings", {"include_demo": True}, token=o)
    on = call("GET", "/families", token=o)[1]["counts"]
    assert on["Confirmed"] == off["Confirmed"] + 4
    call("PATCH", "/demo/settings", {"include_demo": False}, token=o)
    assert call("PATCH", "/demo/settings", {"include_demo": True}, token=tok["consultant"])[0] == 403
    lid = db.enquiries.find_one({"demo": True, "archived": {"$ne": True}})["id"]
    n = db.outbox.count_documents({"lead_id": lid})
    s, r = call("POST", f"/leads/{lid}/message", {"template": "callback"}, token=o)
    if s == 400:
        s, r = call("POST", f"/leads/{lid}/message", {"template": next(iter(r.get("templates", ["call-back"])), "call-back")}, token=o)
    row = db.outbox.find_one({"lead_id": lid}, sort=[("created_at", -1)])
    assert db.outbox.count_documents({"lead_id": lid}) >= n and row["status"] == "Not sent (outbox only)" and row["subject"].startswith("[DEMO]") and row.get("demo")
    db.outbox.delete_one({"id": row["id"]})


def test_jrn406_remove_and_restore_without_duplicates(tok):
    o = tok["owner"]
    demo_sites = db.sites.count_documents({"demo": True})  # QA1: snapshot (was a fixed 4)
    st = call("GET", "/demo", token=o)[1]["counts"]["live"]
    total = sum(st[k] for k in ("sites", "projects", "enquiries", "visits", "offers", "testimonials", "referrals"))
    assert call("POST", "/demo/remove", {"confirm_count": total - 1}, token=o)[0] == 400
    assert call("POST", "/demo/remove", {"confirm_count": total}, token=tok["consultant"])[0] == 403
    s, r = call("POST", "/demo/remove", {"confirm_count": total}, token=o)
    assert s == 200 and sum(r["counts"]["live"][k] for k in ("sites", "projects", "enquiries", "visits")) == 0
    assert not any(p.get("demo") for p in call("GET", "/masters/projects", token=o)[1]["projects"])
    assert not any(f["demo"] for f in call("GET", "/families", token=o)[1]["families"])
    assert "Lotus Crest" not in [x["name"] for x in requests.get(f"{LOCAL}/public/site", timeout=30).json()["societies"]]
    assert call("GET", "/demo/tour", token=o)[1]["available"] is False
    call("POST", "/demo/load", token=o)
    wait(tok)
    after = call("GET", "/demo", token=o)[1]["counts"]["live"]
    assert {k: after[k] for k in ("sites", "projects", "enquiries", "visits", "offers", "testimonials")} == {k: st[k] for k in ("sites", "projects", "enquiries", "visits", "offers", "testimonials")}
    assert db.sites.count_documents({"demo": True}) == demo_sites
    t = call("GET", "/demo/tour", token=tok["consultant"])[1]
    assert t["available"] and len(t["steps"]) == 10 and [x["title"] for x in t["steps"]][3:8] == ["Present", "InDesign", "Customise", "Mood boards", "Review"]


def test_include_demo_reports_audit(tok):
    """Owner reports/counts leave DEMO out by default and add it back only with Include demo on."""
    o = tok["owner"]
    from datetime import date, timedelta
    lo, hi = date.today().isoformat(), (date.today() + timedelta(days=13)).isoformat()

    def snap():
        u = call("GET", f"/visits-utilisation?start={lo}&end={hi}", token=o)[1]
        booked = sum(p.get("booked_hours", 0) for p in u.get("consultants", u.get("people", [])))
        tiles = call("GET", "/leads", token=o)[1]["tiles"]
        sid = db.sites.find_one({"name": "Lotus Crest", "demo": True})["id"]
        proof = call("GET", f"/societies/{sid}/proof", token=o)[1]
        return booked, tiles["new"], proof
    call("PATCH", "/demo/settings", {"include_demo": False}, token=o)
    assert call("GET", "/demo", token=o)[1]["include_demo"] is False
    b0, n0, p0 = snap()
    call("PATCH", "/demo/settings", {"include_demo": True}, token=o)
    b1, n1, p1 = snap()
    call("PATCH", "/demo/settings", {"include_demo": False}, token=o)
    assert b1 > b0 and n1 > n0, (b0, b1, n0, n1)
    assert p0.get("count") is None
