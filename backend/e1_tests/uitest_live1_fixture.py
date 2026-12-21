"""LIVE1 fixture (exact ids, idempotent; re-run restores): two assets whose stored object is removed (test-only fake:// paths with no file),
an inventory row + a heart on the DRM1 fixture family that use the first one, 600 inventory rows for the import, and a fixture bundle
(2,400 inventory · 800 crops · 400 boards) for the import job. Run: cd /app/backend && python e1_tests/uitest_live1_fixture.py"""
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/memory/product/live1"
MISSING = ["live1-missing-1", "live1-missing-2"]
TITLES = {"live1-missing-1": "Brass floor lamp (fixture)", "live1-missing-2": "Cane side chair (fixture)"}
N_LOCAL, N_INV, N_CROPS, N_BOARDS = 600, 2400, 800, 400


def gone_variants(aid):
    return {k: {"path": f"fake://supabase/tscheck/live1/removed/{aid}/{k}.webp", "w": 960, "h": 960, "mime": "image/webp", "store": "supabase"}
            for k in ("original", "card", "thumb", "large")}


def fixture_family():
    """(family, unit, Living room id) of the DRM1 VB1 fixture family."""
    p = "/app/memory/product/drm1/fixture.json"
    if not os.path.exists(p):
        return None, None, None
    f = json.load(open(p))["vb1"]
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import asyncio
    import roomplan
    _, rooms, _ = asyncio.run(roomplan.rooms_of(f["family"], f["unit"]))
    return f["family"], f["unit"], next((r["id"] for r in rooms if r["name"] == "Living room"), None)


def standing():
    jobs = db.lib1_import_jobs.distinct("id", {"test": True})
    for c in ("lib1_bundle_inv", "lib1_bundle_crops", "lib1_bundle_boards", "vb1_lookalikes"):
        db[c].delete_many({"_batch": {"$in": jobs}})
    db.lib1_bundle_undo.delete_many({"batch": {"$in": jobs}})
    db.lib1_import_lock.delete_many({"job": {"$in": jobs}})
    db.settings.delete_many({"id": "lib1_bundle_imported", "batch": {"$in": jobs}})
    db.lib1_import_jobs.delete_many({"test": True})
    for aid in MISSING:
        db.assets.update_one({"id": aid}, {"$set": {"id": aid, "source": "live1", "source_key": f"live1/fixture/{aid}", "sha256": f"live1fixture{aid}", "mime": "image/webp",
                                                    "width": 960, "height": 960, "variants": gone_variants(aid), "audience": "Private", "status": "stored",
                                                    "meta": {"title": TITLES[aid], "fixture": "live1"}, "created_at": "2026-12-21T00:00:00+00:00"},
                                           "$unset": {"gone": 1, "gone_why": 1, "live1_rev": 1, "live1_file_sha256": 1, "repointed_from": 1}}, upsert=True)
    db.media_missing.delete_many({"asset_id": {"$in": MISSING}})
    db.live1_reuploads.delete_many({"asset_id": {"$in": MISSING}})
    db.lib1_inventory.update_one({"id": "live1-inv-missing"}, {"$set": {"id": "live1-inv-missing", "assets": ["live1-missing-1"], "n_assets": 1, "owned": True,
                                                                       "path": gone_variants("live1-missing-1")["card"]["path"], "kind": "product", "category": "floor_lamp",
                                                                       "title": TITLES["live1-missing-1"], "sources": ["LIVE1 fixture"], "created_at": "2026-12-21T00:00:00+00:00"}}, upsert=True)
    fam, unit, room = fixture_family()
    if fam:
        db.card1_selections.update_one({"id": "live1-heart-1"}, {"$set": {"id": "live1-heart-1", "family_id": fam, "unit_id": unit, "key": "product:live1-missing-1", "kind": "product",
                                                                          "asset_id": "live1-missing-1", "img": "/api/media/live1-missing-1/card", "title": TITLES["live1-missing-1"],
                                                                          "room": "Living room", "room_id": room, "category": None, "at": "2026-12-21T00:00:00+00:00", "by": "LIVE1 fixture"}}, upsert=True)
    from pymongo import UpdateOne
    db.lib1_inventory.bulk_write([UpdateOne({"id": f"live1-inv-{i:04d}"}, {"$set": {"id": f"live1-inv-{i:04d}", "owned": False, "kind": "product", "category": "vase",
                                                                                  "ai": None, "rule": {"category": "vase"}, "staff": None, "assets": [], "fixture": "live1"}}, upsert=True)
                                  for i in range(N_LOCAL)])
    inv = [{"id": f"live1-inv-{i:04d}" if i < N_LOCAL else f"live1-new-{i:04d}", "phash": None, "kind": "product", "category": "vase",
            "ai": {"category": "vase", "tags": ["fixture", f"t{i % 7}"]}, "rule": None, "staff": None} for i in range(N_INV)]
    crops = [{"sha": f"live1-crop-{i:04d}", "variants": {}, "phash": None, "category": "vase", "rooms": ["Living room"], "sources": []} for i in range(N_CROPS)]
    boards = [{"board": f"LIVE1-{i:04d}", "board_sha": f"live1-board-{i:04d}", "items": [], "seen_products": []} for i in range(N_BOARDS)]
    os.makedirs(OUT, exist_ok=True)
    json.dump({"version": 1, "made_at": "2026-12-21T00:00:00+00:00", "inventory": inv, "boards": boards, "crops": crops, "lookalikes": []}, open(f"{OUT}/fixture_bundle.json", "w"))
    return {"missing": MISSING, "inventory_row": "live1-inv-missing", "heart": "live1-heart-1" if fam else None, "family": fam,
            "bundle": {"inventory": N_INV, "match_existing": N_LOCAL, "crops": N_CROPS, "boards": N_BOARDS}}


if __name__ == "__main__":
    print(json.dumps(standing(), indent=1))
    sys.exit(0)
