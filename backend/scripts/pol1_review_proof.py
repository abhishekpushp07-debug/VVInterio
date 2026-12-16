"""POL1 P1.3 proof: review edits change picture-card metadata only. Hash every placement / meeting / Present collection before and after
real review calls (fill + confirm on a tscheck card; confirm + undo on a real flagged card), diff, and diff the real card's tag fields."""
import hashlib
import json
import os
import sys
import uuid

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "e1_tests"))
from conftest import client_for  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PLACED = ["fit_rooms", "indesign_styles", "room_styles", "boards", "board_cutouts", "board_materials", "guest_boards", "poster_renders", "pictures", "assets", "eng0_cards",
          "eng0_pictures", "picture_reviews", "packages", "package_revs", "slot_claims", "film_links", "tour_links", "discovery_links", "fm1_meta", "present_sessions", "tv_links", "share_links"]
TAGS = ("quality", "materials", "colours", "level", "style", "camera_angle", "india_fit")


def snap():
    out = {}
    for n in PLACED:
        h = hashlib.sha256()
        for d in db[n].find({}).sort("_id", 1):
            h.update(json_util.dumps(d, sort_keys=True).encode())
        out[n] = {"docs": db[n].count_documents({}), "sha256": h.hexdigest()}
    return out


def main(out):
    o = client_for("owner@vvinterio.test")
    before = snap()
    tid = f"tscheck-pol1-proof-{uuid.uuid4().hex[:6]}"
    db.fit_cards.insert_one({"id": tid, "kind": "db", "room": "living", "level": "modern", "style": "modern-1", "camera_angle": "wide", "quality": 0.8, "india_fit": 0.6,
                             "materials": [], "colours": ["Greige"], "needs_review": ["materials", "colours"]})
    steps = [o.post(f"/asset1/review/{tid}", json={"field": "materials", "value": ["teak wood", "brass"]}).json(),
             o.post(f"/asset1/review/{tid}", json={"field": "colours", "confirm": True}).json()]
    real = next(c for c in db.fit_cards.find({"archived": {"$ne": True}, "needs_review": "materials", "materials.0": {"$exists": True}}, {"_id": 0}))
    tags0 = {k: real.get(k) for k in TAGS + ("needs_review",)}
    steps += [o.post(f"/asset1/review/{real['id']}", json={"field": "materials", "confirm": True}).json(), o.post(f"/asset1/review/{real['id']}/undo").json()]
    after_card = db.fit_cards.find_one({"id": real["id"]}, {"_id": 0})
    db.card_reviews.update_many({"card_id": real["id"], "by": steps[2]["by"], "undone_at": {"$ne": None}, "archived": {"$ne": True}}, {"$set": {"archived": True, "archived_reason": "tscheck proof"}})
    after = snap()
    diff = [n for n in PLACED if before[n] != after[n]]
    res = {"placement_collections": len(PLACED), "changed": diff, "before": before, "after": after, "steps": steps,
           "real_card": {"id": real["id"], "tags_before": tags0, "tags_after_undo": {k: after_card.get(k) for k in TAGS + ("needs_review",)},
                         "identical": tags0 == {k: after_card.get(k) for k in TAGS + ("needs_review",)}}, "tscheck_card": tid}
    json.dump(res, open(out, "w"), indent=1, default=str)
    print(json.dumps({"changed": diff, "real_card_identical": res["real_card"]["identical"], "tscheck_done": steps[1].get("done")}))
    return not diff and res["real_card"]["identical"]


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1] if len(sys.argv) > 1 else "/app/memory/product/pol1/p13_placements_diff.json") else 1)
