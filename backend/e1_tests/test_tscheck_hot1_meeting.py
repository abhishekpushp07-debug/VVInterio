"""HOT1: new flat type is meeting-ready; status sticks; End meeting; unready hidden."""
import time
import uuid
import pytest
from pymongo import MongoClient
from dotenv import dotenv_values

ENV = dotenv_values("/app/backend/.env")
db = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
ROOMS = [("Living", "living", 16, 12), ("Kitchen", "kitchen", 10, 8), ("Master bedroom", "master_bedroom", 14, 12),
         ("Bedroom 2", "bedroom", 12, 11), ("Bath", "common_washroom", 8, 5), ("Balcony", "balcony", 10, 5)]


@pytest.fixture(scope="module")
def world(owner):
    sfx = uuid.uuid4().hex[:6]
    p = owner.post("/masters/projects", json={"name": f"tscheck-hot1-{sfx}", "city": "Pune"})
    assert p.status_code in (200, 201), p.text
    sid = p.json()["id"]
    code = "T" + sfx[:3].upper()
    f = owner.post(f"/societies/{sid}/flat-types", json={"code": code, "name": f"tscheck {code}", "bhk": "2BHK", "carpet_sqft": 1000,
                   "rooms": [{"name": n, "area_type": a, "L": L, "W": W} for n, a, L, W in ROOMS]})
    assert f.status_code in (200, 201), f.text
    fid = f.json()["id"]
    tw = owner.post(f"/masters/projects/{sid}/towers", json={"code": "Q", "name": "tscheck tower", "floor_from": 1, "floor_to": 1,
                    "flats_per_floor": 1, "stacks": {"01": code}, "confirm": True})
    assert tw.status_code in (200, 201), tw.text
    unit = db.units.find_one({"site_id": sid, "layout_id": fid}, {"_id": 0, "id": 1, "label": 1})
    assert unit, "no unit created for flat type"
    fam = owner.post("/families", json={"name": f"tscheck-hot1-{sfx} family", "mobile": "98765" + str(int(sfx[:5], 16) % 100000).zfill(5), "unit_id": unit["id"]})
    assert fam.status_code in (200, 201), fam.text
    w = {"sid": sid, "fid": fid, "unit": unit, "fam": fam.json()["id"], "famname": f"tscheck-hot1-{sfx} family"}
    yield w
    # cleanup only own rows
    lays = [x["id"] for x in db.layouts.find({"site_id": sid}, {"id": 1})]
    pk = [x["id"] for x in db.packages.find({"layout_id": {"$in": lays}}, {"id": 1})]
    sess = [x["id"] for x in db.present_sessions.find({"family_id": w["fam"]}, {"id": 1})]
    db.package_revs.delete_many({"package_id": {"$in": pk}}); db.packages.delete_many({"id": {"$in": pk}})
    db.layout_revs.delete_many({"layout_id": {"$in": lays}}); db.layouts.delete_many({"id": {"$in": lays}})
    for c in ("units", "floors", "towers"):
        db[c].delete_many({"site_id": sid})
    db.sites.delete_one({"id": sid}); db.projects.delete_one({"id": w["fam"]})
    db.present_sessions.delete_many({"id": {"$in": sess}}); db.tv_links.delete_many({"session_id": {"$in": sess}})


def test_jrn524_525_meeting_ready_and_pdf(owner, world):
    fam = world["fam"]
    ses = owner.post(f"/families/{fam}/present", json={})
    assert ses.status_code in (200, 201), ses.text
    for th in ("minimal", "modern", "royal"):
        d = None
        for _ in range(60):
            d = owner.get(f"/families/{fam}/indesign?theme={th}").json()
            if d["styles"] and all(s["prepared"] for s in d["styles"]) and not d.get("preparing_note"):
                break
            time.sleep(1)
        assert d["styles"], f"{th}: no designs"
        assert all(s["prepared"] for s in d["styles"]), f"{th}: unprepared shown"
    ind = owner.get(f"/families/{fam}/indesign?theme=minimal").json()
    st = next((s for s in ind["styles"] if s.get("code") == "MIN-06"), ind["styles"][0])
    ch = owner.patch(f"/families/{fam}/selection", json={"unit_id": world["unit"]["id"], "version": ind["version"], "op": "choose", "style_id": st["style_id"]})
    assert ch.status_code == 200, ch.text
    cu = owner.get(f"/families/{fam}/customise")
    assert cu.status_code == 200, cu.text
    rv = owner.get(f"/families/{fam}/review")
    assert rv.status_code == 200, rv.text
    j = rv.json()
    ref = j.get("ref") or (j.get("selection") or {}).get("ref") or j.get("selection_ref")
    if not ref:
        c = owner.post(f"/families/{fam}/confirm", json={})
        assert c.status_code in (200, 201), c.text
        cj = c.json()
        ref = cj.get("ref") or (cj.get("selection") or {}).get("ref")
    assert ref, f"no ref: {str(j)[:300]}"
    pdf = owner.get(f"/families/{fam}/selections/{ref}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF", pdf.text[:200]


def test_jrn529_530_status_sticks_and_end(owner, world):
    fam = world["fam"]
    owner.post(f"/families/{fam}/present", json={})
    r = owner.patch(f"/families/{fam}", json={"status": "New"})
    assert r.status_code == 200, r.text
    assert owner.get(f"/families/{fam}").json()["status"] == "New"
    assert db.present_sessions.count_documents({"family_id": fam, "ended_at": None}) == 0
    s3 = owner.post(f"/families/{fam}/present", json={}).json()
    owner.patch(f"/families/{fam}", json={"status": "Selected"})
    s3 = db.present_sessions.find_one({"family_id": fam, "ended_at": None}) or s3
    e = owner.post(f"/present/{s3['id']}/end", json={})
    assert e.status_code == 200, e.text
    assert owner.get(f"/families/{fam}").json()["status"] == "Selected"


def test_jrn531_unready_hidden(owner, world):
    fam = world["fam"]
    p = db.packages.find_one({"layout_id": world["fid"], "theme": "minimal", "style_no": 2})
    assert p
    db.packages.update_one({"id": p["id"]}, {"$set": {"active_rev": None, "draft_rev": 1}})
    db.package_revs.update_one({"package_id": p["id"], "rev": 1}, {"$set": {"status": "draft", "rooms.0.scene_asset": None}})
    d = owner.get(f"/families/{fam}/indesign?theme=minimal").json()
    assert all(s["prepared"] for s in d["styles"])
    assert d.get("preparing_note") == "Getting designs ready…", d.get("preparing_note")  # SIM2: the meeting opens at once with this note (was "being prepared")
