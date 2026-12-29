"""TEST-ONLY: keep the uitest HOME1 families at their fixed set of 6 hearted Home designs (latest first; family B always keeps its newest real OLIVE capture).
Frozen version copies are never touched. Run after the browser checks: python e1_tests/home_tidy.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
for k in ("a", "a2", "b", "c"):
    f = FX[k]["family"]
    ds = list(db.home_designs.find({"family_id": f}, {"_id": 0, "id": 1, "source": 1}).sort("at", -1))
    hearted = {r["key"] for r in db.card1_selections.find({"family_id": f, "kind": "home"}, {"key": 1})}
    live = [d for d in ds if f"hdesign:{d['id']}" in hearted]
    cap = [d["id"] for d in live if d.get("source") == "capture"][:1]
    keep = cap + [d["id"] for d in live if d["id"] not in cap][:6 - len(cap)]
    drop = [d["id"] for d in ds if d["id"] not in keep]
    db.card1_selections.delete_many({"family_id": f, "key": {"$in": [f"hdesign:{i}" for i in drop]}})
    db.home_designs.delete_many({"id": {"$in": drop}})
    print(k, "kept", len(keep), "dropped", len(drop))
