"""VVC1 fixture: 'uitest VVC1' — a VV project with Olive 101–124 on floors 1–6 (144 flats), Pearl 201–224 on floors 2–4 (72), a few in the other towers,
600 VV customers (bulk, mixed stages; the first 200 own one flat each — Olive 116 and Pearl 202 stay free), 'uitest VVC1 Mehta family' (phone 6100000001,
Olive 101), 'uitest VVC1 Kapoor family' with a confirmed version (Olive 102), and 'uitest VVC1 outside family' in the main Families list (for Move into VV).
  cd /app/backend && python e1_tests/uitest_vvc1_fixture.py        → resets, prints ids
  cd /app/backend && python e1_tests/uitest_vvc1_fixture.py --drop → removes it"""
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop as drop_site  # noqa: E402

NAME = "uitest VVC1"
STAGES = ["Lead", "Visit booked", "Presented", "Confirmed", "Handover"]
SURNAMES = ["Sharma", "Verma", "Gupta", "Iyer", "Nair", "Reddy", "Patel", "Shah", "Joshi", "Kulkarni", "Bose", "Das", "Khan", "Singh", "Rao", "Menon", "Pillai", "Chopra"]


def mobile(n, pre="61"):
    return f"{pre}{n:08d}"


def register(name, kind, ids):
    """LIVE1 P38 test hygiene: every record this fixture makes is registered by exact id; drop() deletes only those."""
    ids = [i for i in ids if i]
    if ids:
        db.fixture_registry.update_one({"fixture": name}, {"$addToSet": {kind: {"$each": ids}}}, upsert=True)
        if kind == "families":  # the app's TEST WRITE GUARD only lets a test write to families in test_registry (the old 409 "Request refused")
            for i in ids:
                db.test_registry.update_one({"id": i}, {"$set": {"id": i, "by": f"fixture {name}"}}, upsert=True)


def drop(name=NAME):
    """LIVE1 P38: deletes only exact registered ids — the fixture's own test-only site(s) and the families it registered or that live on that site."""
    reg = db.fixture_registry.find_one({"fixture": name}) or {}
    sids = [x["id"] for x in db.sites.find({"id": {"$in": reg.get("sites", [])}, "vv1": True, "test_only": True}, {"id": 1})]
    fids = [f["id"] for f in db.projects.find({"$or": [{"id": {"$in": reg.get("families", [])}}, {"project_scope": {"$in": sids}}], "kind": {"$in": ["family", "family_deleted"]}}, {"id": 1})]
    db.pre5_versions.delete_many({"family_id": {"$in": fids}})
    db.visits.delete_many({"family_id": {"$in": fids}})
    sess = db.present_sessions.distinct("id", {"family_id": {"$in": fids}})
    db.tv_links.delete_many({"session_id": {"$in": sess}})
    db.present_sessions.delete_many({"id": {"$in": sess}})
    db.projects.delete_many({"id": {"$in": fids}})
    drop_site(name, site_ids=sids)
    db.test_registry.delete_many({"id": {"$in": fids}})
    db.fixture_registry.delete_one({"fixture": name})


def version_pdf(vid, family):
    """GAL1 carry-over: a real 2-page PDF for the fixture's confirmed version, so profile → Open PDF is testable."""
    import pymupdf
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from storage import put_object
    doc = pymupdf.open()
    for n in (1, 2):
        pg = doc.new_page(width=595, height=842)
        pg.insert_text((60, 90), f"{family} · Version 1 · page {n}", fontsize=18)
        pg.draw_rect(pymupdf.Rect(60, 120, 535, 760), color=(0.6, 0.15, 0.2), width=2)
    path = put_object(f"vv-interio/tscheck/vvc1/{vid}.pdf", doc.tobytes(), "application/pdf")["path"]
    db.pre5_versions.update_one({"id": vid}, {"$set": {"pdf_path": path, "pdf_pages": 2}})
    return path


def brief(u, t, site):
    return {"unit_id": u["id"], "label": u["label"], "project": {"name": site["name"], "id": site["id"]}, "flat_type": None}


def make(name=NAME, n=600, models=True):
    drop(name)
    # each fixture name gets its own phone prefix, so the uitest fixture, test runs and testers' fixtures never collide on phones
    pre = "61" if name == NAME else str(70 + int(hashlib.md5(name.encode()).hexdigest(), 16) % 30)
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    plan = {"Olive": [f"{f}{k:02d}" for f in range(1, 7) for k in range(1, 25)], "Pearl": [f"{f}{k:02d}" for f in range(2, 5) for k in range(1, 25)],
            "Aqua": ["101", "102"], "Marine": ["101"], "Aries": ["101"], "Orion": ["101"]}
    for t, codes in plan.items():
        r = o.post(f"/vv/towers/{tw[t]}/paste", json={"text": "\n".join(codes), "anyway": True})
        assert r.status_code == 200, r.text
    site = db.sites.find_one({"id": p["project"]["id"]}, {"_id": 0})
    units = {(t, u["number"]): u for t in plan for u in db.units.find({"tower_id": tw[t]}, {"_id": 0})}
    free = {("Olive", "116"), ("Pearl", "202"), ("Olive", "101"), ("Olive", "102"), ("Olive", "120"), ("Olive", "121"), ("Pearl", "205")}
    linkable = [k for k in units if k not in free and k[0] in ("Olive", "Pearl")]
    r = random.Random(14)
    now = datetime.now(timezone.utc)
    docs = []
    for i in range(n):
        sur = SURNAMES[i % len(SURNAMES)]
        at = (now - timedelta(minutes=i)).isoformat()
        st = STAGES[i % 5]
        fl = [brief(units[linkable[i]], linkable[i][0], site)] if i < 200 else []
        docs.append({"id": f"vvc1{'' if pre == '61' else hashlib.md5(name.encode()).hexdigest()[:3]}{i:08d}", "kind": "family", "ref": f"VVC1-{i:05d}", "name": f"{name} {sur} {i} family", "status": "New", "archived": False,
                     "family": {"name": f"{name} {sur} {i}", "mobile": mobile(1000 + i, pre), "city": "Gurugram", "members": [{"name": f"{sur} {i}", "relation": "Self", "decision_maker": True,
                                "phone": mobile(1000 + i, pre), "email": "", "primary": True}], "language": "EN", "source": "", "budget_band": "", "move_in": "", "brief": "", "consent_at": None},
                     "flats": fl, "rooms": {}, "timeline": [], "project_scope": site["id"],
                     "vv": {"stage": st, "stage_log": [{"stage": st, "from": None, "by": "fixture", "at": at}], "log": [], "files": []},
                     "created_by": "fixture", "created_at": at, "updated_at": at})
        _ = r
    db.projects.insert_many(docs)
    register(name, "sites", [site["id"]])
    register(name, "families", [d["id"] for d in docs])
    mk = lambda body: o.post(f"/vv/projects/{site['id']}/customers", json=body)  # noqa: E731
    me = mk({"name": f"{name} Mehta", "mobile": f"{pre}00000001", "members": [{"name": "Raj Mehta", "relation": "Self", "phone": f"{pre}00000001", "primary": True},
                                                                         {"name": "Asha Mehta", "relation": "Spouse", "email": "asha@example.com"}], "unit_id": units[("Olive", "101")]["id"]})
    assert me.status_code == 200, me.text
    ka = mk({"name": f"{name} Kapoor", "mobile": f"{pre}00000002", "unit_id": units[("Olive", "102")]["id"]}).json()
    db.pre5_versions.insert_one({"id": f"vvc1v{ka['id'][:7]}", "family_id": ka["id"], "unit_id": units[("Olive", "102")]["id"], "n": 1, "at": now.isoformat(), "by": "fixture",
                                 "counts": {"picked": 0, "default": 0, "missing": 0}, "snapshot": {}, "hash": "fixture", "book": {}, "pdf_path": None, "test_only": True})
    version_pdf(f"vvc1v{ka['id'][:7]}", ka["name"])
    out_f = o.post("/families", json={"name": f"{name} outside", "mobile": f"{pre}00000003"}).json()
    register(name, "families", [me.json().get("id"), ka.get("id"), out_f.get("id")])
    out = {}
    if models:  # VVC2: Olive / Pearl / Marine models with their own walkthrough and spaces, so wrong-flat content is easy to spot
        from uitest_audit1_fixture import files
        for k, (t, ref, extra, flats) in enumerate([("Olive", "121", "Study", ["101", "102", "116", "120", "121"]), ("Pearl", "205", "Balcony", ["202", "205"]),
                                                    ("Marine", "101", "Puja room", ["101"])]):
            m = o.post(f"/vv/towers/{tw[t]}/models", json={"ref_unit_id": units[(t, ref)]["id"]}).json()
            m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room"}, {"name": extra}]}).json()
            sp = {x["name"]: x["id"] for x in m["spaces"]}
            o.post(f"/vv/models/{m['id']}/spaces/{sp[extra]}/patterns", files=files(1, 9100 + 10 * k))
            o.put(f"/vv/models/{m['id']}/walkthrough", json={"url": f"https://vv-{t.lower()}-walk.example.com/", "default_mode": "auto_walk"})
            r = o.post(f"/vv/towers/{tw[t]}/apply-model", json={"ids": [units[(t, c)]["id"] for c in flats], "model_id": m["id"]})
            assert r.status_code == 200, r.text
            out[t] = {"model": m["id"], "space": extra, "walk": f"https://vv-{t.lower()}-walk.example.com/"}
        two = mk({"name": f"{name} Two-flat", "mobile": f"{pre}00000004", "unit_id": units[("Olive", "121")]["id"]}).json()
        register(name, "families", [two.get("id")])
        o.post(f"/vv/customers/{two['id']}/flats", json={"unit_id": units[("Pearl", "205")]["id"]})
        ma = mk({"name": f"{name} Marine", "mobile": f"{pre}00000005", "unit_id": units[("Marine", "101")]["id"]}).json()
        out.update(two_flat=two["id"], marine=ma["id"], olive_121=units[("Olive", "121")]["id"], pearl_205=units[("Pearl", "205")]["id"], marine_101=units[("Marine", "101")]["id"])
    return {**out, "project": site["id"], "url": f"/vv/customers?project={site['id']}", "towers": tw, "olive_116": units[("Olive", "116")]["id"], "pearl_202": units[("Pearl", "202")]["id"],
            "olive_120": units[("Olive", "120")]["id"], "mehta": me.json()["id"], "kapoor_confirmed": ka["id"], "outside": out_f["id"], "bulk": n, "pre": pre}


if __name__ == "__main__":
    if "--version-pdf" in sys.argv:  # add the PDF to the already-seeded fixture without resetting it
        v = db.pre5_versions.find_one({"family_id": db.projects.find_one({"name": f"{NAME} Kapoor family"}, {"id": 1})["id"]}, {"id": 1})
        print(json.dumps({"version": v["id"], "pdf_path": version_pdf(v["id"], f"{NAME} Kapoor family")}))
        sys.exit(0)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
