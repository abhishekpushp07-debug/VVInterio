"""PRE1 UI fixture: (re)creates 'uitest PRE1' — a VV test project + four families, each with a Present meeting, covering every walkthrough case:
  A · flat on Model 101 whose walkthrough is VV-hosted (/experience/marine) → in-app viewer Auto walk
  B · flat on Model 102 whose walkthrough is an external link → its auto-walk deep link (?view=walk&auto=1)
  C · flat with no model, tower link only (Olive)                → tower link
  D · flat with nothing (Pearl)                                   → VV Experience Centre walkthrough (preview) / the old welcome film (production)
  cd /app/backend && python e1_tests/uitest_pre1_fixture.py        → resets, prints present URLs
  cd /app/backend && python e1_tests/uitest_pre1_fixture.py --drop → removes it (never the real Veena Vatika project)"""
import json
import os
import random
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from conftest import client_for  # noqa: E402

NAME = "uitest PRE1"
EXTERNAL = "https://vv-interio-marine.quick-hare-6379.chatgpt.site/"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def drop(name=NAME):
    for s in db.sites.find({"vv1": True, "test_only": True, "name": name}):
        sid = s["id"]
        client_for("owner@vvinterio.test").post(f"/storage/supabase/trial/drop-site/{sid}")  # PRE4: only this fixture's Supabase files + records
        ids = [t["id"] for t in db.towers.find({"site_id": sid})] + [m["id"] for m in db.models.find({"site_id": sid})] + [sid]
        units = [u["id"] for u in db.units.find({"site_id": sid})]
        fams = [f["id"] for f in db.projects.find({"kind": "family", "flats.unit_id": {"$in": units}})]
        sess = [x["id"] for x in db.present_sessions.find({"family_id": {"$in": fams}})]
        db.tv_links.delete_many({"session_id": {"$in": sess}})
        db.present_sessions.delete_many({"id": {"$in": sess}})
        db.projects.delete_many({"id": {"$in": fams}, "kind": "family"})
        for ln in db.tour_links.find({"target_id": {"$in": ids + units}, "vv1": True}):
            db.tours.delete_one({"id": ln["tour_id"], "vv1": True})
        db.tour_links.delete_many({"target_id": {"$in": ids + units}, "vv1": True})
        for c in ("units", "floors", "towers", "vv1_log", "models"):
            db[c].delete_many({"site_id": sid})
        db.sites.delete_one({"id": sid})


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    fl = {}
    for t, codes in (("Aqua", "101\n102"), ("Olive", "201"), ("Pearl", "301")):
        o.post(f"/vv/towers/{tw[t]}/paste", json={"text": codes})
        fl.update({x["code"]: x["id"] for f in o.get(f"/vv/towers/{tw[t]}").json()["floors"] for x in f["flats"]})
    for code, url in (("101", "/experience/marine"), ("102", EXTERNAL)):
        m = o.post(f"/vv/towers/{tw['Aqua']}/models", json={"ref_unit_id": fl[code]}).json()
        o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room", "size_l": 14, "size_w": 11}, {"name": "Master bedroom", "size_l": 12, "size_w": 10.5}]})
        o.put(f"/vv/models/{m['id']}/walkthrough", json={"url": url})
    o.put(f"/vv/towers/{tw['Olive']}/walkthrough", json={"url": EXTERNAL + "?tower=olive"})
    out = {"project": p["project"]["id"], "families": {}}
    for case, code in (("A", "101"), ("B", "102"), ("C", "201"), ("D", "301")):
        f = o.post("/families", json={"name": f"{name} {case}", "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": fl[code], "consent": True}).json()
        fid = f.get("id") or f.get("family", {}).get("id")
        s = o.post(f"/families/{fid}/present").json()
        out["families"][case] = {"family": fid, "flat": code, "present": f"/present/{s['id']}", "session": s["id"]}
    return out


if __name__ == "__main__":
    drop()
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
