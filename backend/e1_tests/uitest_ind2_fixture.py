"""IND2 fixture: 'uitest IND2'
  · an older (non-VV) family 'uitest IND2 Older family' on an Aranya 3 BHK flat with earlier InDesign reactions: Love × 2, Maybe × 1, No × 1 (only ever read)
  · a VV project 'uitest IND2' — Olive tower, model with 3 bedrooms (InDesign type auto-guessed → 3 BHK), customer 'uitest IND2 VV family' on Olive 101
  cd /app/backend && python e1_tests/uitest_ind2_fixture.py        → resets, prints ids
  cd /app/backend && python e1_tests/uitest_ind2_fixture.py --drop → removes it"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_vvc1_fixture import drop as drop_vv  # noqa: E402

NAME = "uitest IND2"
SPACES = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Guest/Child room", "Balconies"]


def older_unit():
    """A free Aranya 3 BHK flat whose flat type has InDesign looks ready."""
    ready = set(db.packages.distinct("layout_id", {"active_rev": {"$ne": None}}))
    lays = [x["id"] for x in db.layouts.find({"bhk": "3 BHK", "variant_of": None, "name": {"$regex": "^Aranya"}}, {"id": 1}).sort("code", 1) if x["id"] in ready]
    taken = set(db.projects.distinct("flats.unit_id", {"kind": "family"}))
    for u in db.units.find({"layout_id": {"$in": lays}}, {"_id": 0, "id": 1, "label": 1}).sort("label", 1):
        if u["id"] not in taken:
            return u
    raise SystemExit("no free Aranya 3 BHK flat")


def drop(name=NAME):
    o = client_for("owner@vvinterio.test")
    for f in db.projects.find({"kind": "family", "name": f"{name} Older family", "project_scope": {"$exists": False}}, {"id": 1}):  # exactly the family make() created
        db.present_sessions.delete_many({"family_id": f["id"]})
        db.card1_selections.delete_many({"family_id": f["id"]})
        db.tv_links.delete_many({"family_id": f["id"]})
        db.projects.delete_one({"id": f["id"]})
    drop_vv(name)
    return o


def make(name=NAME, pre="65"):
    o = drop(name)
    u = older_unit()
    f = o.post("/families", json={"name": f"{name} Older family", "mobile": f"{pre}{random.SystemRandom().randint(10000000, 99999999)}", "unit_id": u["id"], "consent": True})
    assert f.status_code == 200, f.text
    fid = f.json()["id"]
    d = o.get(f"/families/{fid}/indesign", params={"theme": "minimal", "unit_id": u["id"]}).json()
    ver, st = d["version"], [s["style_id"] for s in d["styles"]]
    for sid_, v in zip(st, ["love", "love", "maybe", "no"]):  # earlier reactions, the classic way
        r = o.patch(f"/families/{fid}/selection", json={"unit_id": u["id"], "version": ver, "op": "react", "style_id": sid_, "value": v})
        assert r.status_code == 200, r.text
        ver = r.json()["version"]
    out = {"older": {"family": fid, "unit": u["id"], "flat": u["label"], "love": st[:2], "maybe": st[2], "no": st[3]}}
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    assert o.post(f"/vv/towers/{tw['Olive']}/paste", json={"text": "101\n102", "anyway": True}).status_code == 200
    units = {x["number"]: x["id"] for x in db.units.find({"tower_id": tw["Olive"]}, {"_id": 0, "id": 1, "number": 1})}
    m = o.post(f"/vv/towers/{tw['Olive']}/models", json={"ref_unit_id": units["101"]}).json()
    o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": x, "size_l": 11, "size_w": 12} for x in SPACES]})
    assert o.post(f"/vv/towers/{tw['Olive']}/apply-model", json={"ids": [units["101"], units["102"]], "model_id": m["id"]}).status_code == 200
    c = o.post(f"/vv/projects/{p['project']['id']}/customers", json={"name": f"{name} VV family", "mobile": f"{pre}00000001", "unit_id": units["101"]})
    assert c.status_code == 200, c.text
    out["vv"] = {"project": p["project"]["id"], "model": m["id"], "unit": units["101"], "customer": c.json()["id"], "indesign_type": o.get(f"/vv/models/{m['id']}/indesign-type").json()["label"]}
    return out


if __name__ == "__main__":
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
