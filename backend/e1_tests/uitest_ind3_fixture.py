"""IND3 fixture 'uitest IND3': two VV families (A flat 103, B flat 104) on one test model with 8 spaces — no InDesigns uploaded yet.
Run: python e1_tests/uitest_ind3_fixture.py   ·   --drop removes exactly these records (incl. its InDesigns, copy batches, versions)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, make as make_card1  # noqa: E402
from uitest_hrt1_fixture import drop as drop_hrt1, vv_customers  # noqa: E402

NAME = "uitest IND3"
OUT = "/app/memory/product/ind3/fixture.json"
ROOMS = ["Living room", "Dining", "Master bedroom", "Kids' bedroom", "Guest bedroom", "Kitchen", "Study", "Balcony"]


def drop():
    fx = json.load(open(OUT)) if os.path.exists(OUT) else {}
    fids = [f["id"] for f in db.projects.find({"$or": [{"name": {"$regex": f"^{NAME}"}}, {"family.name": {"$regex": f"^{NAME}"}}]}, {"id": 1})]
    for c in ("pre5_versions", "meet3_pdf_jobs", "sum_notes", "step_notes"):
        db[c].delete_many({"family_id": {"$in": fids}})
    if fx.get("site"):
        db.vv_items.delete_many({"kind": "indesign", "site_id": fx["site"]})
        db.vv1_log.delete_many({"site_id": fx["site"], "kind": {"$in": ["indesign", "indesigns"]}})
        db.copy_batches.delete_many({"source_id": fx.get("model")})
    drop_hrt1(NAME)


def make():
    o = client_for("owner@vvinterio.test")
    d = make_card1(NAME)
    vc = vv_customers(d, NAME)
    mid = vc["A"]["model"]
    m = db.models.find_one({"id": mid}, {"_id": 0, "spaces": 1, "site_id": 1, "tower_id": 1})
    keep = [{"id": s["id"], "name": s["name"], "size_l": s.get("size_l"), "size_w": s.get("size_w")} for s in m["spaces"]]
    spaces = keep + [{"name": n, "size_l": 12, "size_w": 10} for i, n in enumerate(ROOMS) if i >= len(keep)]
    assert o.put(f"/vv/models/{mid}/spaces", json={"spaces": spaces}).status_code == 200
    out = {"model": mid, "site": m["site_id"], "tower": m["tower_id"], "a": vc["A"], "b": vc["B"], "project": d["project"]}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1)
    return out


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop()
        print(json.dumps({"dropped": NAME}))
    else:
        print(json.dumps(make(), indent=1))
