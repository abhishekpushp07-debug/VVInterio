"""S1.6: SPEC1 guard — build a tscheck society (2 towers × 3 flats), wait until its flats are ready, hash every collection films, walkthroughs, plans,
meetings, fit results and placements live in, run every SPEC1 write (upload at all three levels, edit, bulk, hide, restore, archive, restore), hash again.
python scripts/spec1_guard.py → memory/product/spec1/guard.json (must be 0 changed collections)."""
import asyncio
import hashlib
import json
import os
import sys
import uuid

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(HERE, "e1_tests"), HERE, os.path.join(HERE, "scripts")]
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
from conftest import client_for  # noqa: E402
from spec1_helpers import cat, jpg, resolved_ids, room, society, up, wait_ready  # noqa: E402
from core import db  # noqa: E402

GUARD = ["films", "film_links", "tours", "tour_links", "plan_files", "present_sessions", "meetings", "fit_cur", "fit_data", "fit_flat", "fit_layouts", "fit_rooms", "fit_cards",
         "fit_kits", "slot_claims", "placements", "units", "towers", "floors", "sites", "layouts", "pictures", "boards", "tag_usage"]


KEYS = ("id", "site_id", "tower_id", "unit_id", "layout_id", "target_id")


async def snap(own):
    """Content hash per collection, leaving out the guard's own new tscheck society (its flats' fit build runs in the background)."""
    out = {}
    for c in GUARD:
        hs = sorted([hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest() async for d in db[c].find({}, {"_id": 0}) if not any(d.get(k) in own for k in KEYS)])
        out[c] = [len(hs), hashlib.sha256("".join(hs).encode()).hexdigest()[:16]]
    return out


def main():
    o = client_for("owner@vvinterio.test")
    S = society(o, f"guard-{uuid.uuid4().hex[:4]}")
    wait_ready(o, [f for fl in S["flats"].values() for f in fl.values()])
    own = {S["sid"], *S["towers"].values(), *[f for fl in S["flats"].values() for f in fl.values()]}
    loop = asyncio.get_event_loop()  # one loop: the Motor client is bound to it
    own |= set(loop.run_until_complete(db.units.distinct("layout_id", {"id": {"$in": list(own)}})))
    a = loop.run_until_complete(snap(own))
    w, ceil, bed = cat(o, "Wardrobe")["id"], cat(o, "False ceiling")["id"], cat(o, "Bed")["id"]
    t1 = S["towers"]["T1"]
    tw = [x["id"] for x in up(o, "tower", t1, w, [(f"g{i}.jpg", jpg(100 + i), "image/jpeg") for i in range(3)])["items"]]
    pj = up(o, "project", S["sid"], ceil, [("p.jpg", jpg(200), "image/jpeg")])["items"][0]["id"]
    up(o, "flat", S["flats"]["T1"]["101"], bed, [("f.jpg", jpg(300), "image/jpeg")])
    o.patch(f"/spec/items/{tw[0]}", json={"category_id": bed, "room_id": room(o, "Kids room")["id"], "caption": "tscheck guard"})
    o.post("/spec/items/bulk", json={"ids": tw, "level": "luxe"})
    o.post(f"/spec/items/{tw[1]}/hide", json={"flats": [S["flats"]["T1"]["101"], S["flats"]["T1"]["201"]]})
    o.post(f"/spec/items/{tw[1]}/hide", json={"flats": [S["flats"]["T1"]["201"]], "hidden": False})
    o.post(f"/spec/items/{pj}/archive")
    o.post(f"/spec/items/{pj}/restore")
    seen = {f: len(resolved_ids(o, f)) for fl in S["flats"].values() for f in fl.values()}
    b = loop.run_until_complete(snap(own))
    res = {"collections": GUARD, "excluded": "the guard's own new tscheck society, towers, flats and flat type", "changed": [c for c in GUARD if a[c] != b[c]], "before": a, "after": b, "society": S["sid"], "resolved_counts": seen}
    json.dump(res, open("/app/memory/product/spec1/guard.json", "w"), indent=1)
    print({"changed": res["changed"], "resolved_counts": list(seen.values())})


if __name__ == "__main__":
    main()
