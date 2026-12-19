"""REQ-2020 residue sweep: permanently delete every uitest/tscheck site, family, board and everything hanging off them (towers, flats, models, VV items,
sessions, selections, versions, shares, store-file rows). Real data is never matched: only ids reachable from names starting uitest/tscheck.
  python scripts/tst1_sweep.py          → dry run (counts)
  python scripts/tst1_sweep.py --apply  → delete, then verify 0 left and real counts unchanged"""
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
RX = {"$regex": sys.argv[sys.argv.index("--rx") + 1] if "--rx" in sys.argv else "^(uitest|tscheck)", "$options": "i"}  # FIX1: --rx "^TEST tscheck" for the 180 missed families
LINK_FIELDS = ["site_id", "family_id", "project_id", "unit_id", "owner_id", "tower_id", "model_id", "session_id", "board_id"]
SKIP = {"users", "ai_calls", "audit", "sync_versions", "supa1_state", "paid_ai_switch", "assets", "store_files"}


def test_ids():
    sites = set(db.sites.distinct("id", {"name": RX}))
    fams = set(db.projects.distinct("id", {"$or": [{"name": RX}, {"family.name": RX}]}))  # families, tombstones and other test projects
    towers = set(db.towers.distinct("id", {"site_id": {"$in": list(sites)}}))
    units = set(db.units.distinct("id", {"$or": [{"site_id": {"$in": list(sites)}}, {"tower_id": {"$in": list(towers)}}]}))
    models = set(db.models.distinct("id", {"$or": [{"site_id": {"$in": list(sites)}}, {"tower_id": {"$in": list(towers)}}]}))
    sessions = set(db.present_sessions.distinct("id", {"family_id": {"$in": list(fams)}}))
    boards = set(db.boards.distinct("id", {"$or": [{"id": RX}, {"code": RX}, {"name": RX}]}))
    return {"sites": sites, "families": fams, "towers": towers, "units": units, "models": models, "sessions": sessions, "boards": boards}


def real_counts(ids):
    f = list(ids["families"])
    return {"families": db.projects.count_documents({"kind": "family", "id": {"$nin": f}}), "visits": db.visits.count_documents({"name": {"$not": RX}}), "selections": db.card1_selections.count_documents({"family_id": {"$nin": f}}),
            "versions": db.pre5_versions.count_documents({"family_id": {"$nin": f}}), "shares": db.share_links.count_documents({"family_id": {"$nin": f}}),
            "sites": db.sites.count_documents({"id": {"$nin": list(ids["sites"])}}), "boards": db.boards.count_documents({"id": {"$nin": list(ids["boards"])}})}


def plan(ids):
    every = set().union(*ids.values())
    out = {}
    for c in db.list_collection_names():
        if c in SKIP:
            continue
        q = {"$or": [{"id": {"$in": list(every)}}] + [{f: {"$in": list(every)}} for f in LINK_FIELDS]}
        if c in ("visits", "spec_items", "leads"):
            q = {"$or": q["$or"] + [{"name": RX}, {"caption": RX}, {"title": RX}]}
        n = db[c].count_documents(q)
        if n:
            out[c] = (q, n)
    gone = set()
    for c in ("vv_items", "spec_items"):
        if c in out:
            gone |= {a for a in db[c].distinct("asset_id", out[c][0]) if a}
    live = set()
    for c, f in (("vv_items", "asset_id"), ("spec_items", "asset_id"), ("hj_items", "asset_id"), ("pictures", "asset_id"), ("boards", "render_asset"), ("pool_pictures", "asset_id")):
        live |= {a for a in db[c].distinct(f, {"$nor": [out[c][0]]} if c in out else {}) if a}
    orphan = sorted(gone - live)
    out["assets"] = ({"id": {"$in": orphan}}, db.assets.count_documents({"id": {"$in": orphan}}))
    keys = {"$or": [{"key": {"$regex": "^tscheck/"}}] + [{"key": {"$regex": a}} for a in orphan[:4000]]}
    out["store_files"] = (keys, db.store_files.count_documents(keys) if orphan else db.store_files.count_documents({"key": {"$regex": "^tscheck/"}}))
    return out


if __name__ == "__main__":
    ids = test_ids()
    before = real_counts(ids)
    p = plan(ids)
    print(json.dumps({"test_ids": {k: len(v) for k, v in ids.items()}, "delete": {c: n for c, (q, n) in p.items()}, "real_before": before}, indent=1))
    if "--apply" in sys.argv:
        for c, (q, n) in p.items():
            db[c].delete_many(q)
        left = {k: len(v) for k, v in test_ids().items()}
        after = real_counts(ids)
        print(json.dumps({"left": left, "real_after": after, "real_unchanged": after == before}, indent=1))
