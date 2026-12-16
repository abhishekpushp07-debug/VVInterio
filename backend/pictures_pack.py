"""ID1 additive content pack (REQ-660, Q-438): approved picture metadata + their stored-copy asset records → seed_data/pictures_pack.json.gz.
Production imports it at boot by id only — inserts missing ids, never updates or deletes anything. Export (preview): python pictures_pack.py export"""
import gzip
import os

from bson import json_util

PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_data", "pictures_pack.json.gz")
VERSION = 5  # v5: + FM4-B visually reviewed free pictures; v4: + FM4-A visually reviewed free pictures; v2: + MB1 poster renders; v3: + ID2 designs, design recipes, design poster boards, design fields of the 15 original styles
SHOWN = ["Approved", "Pre-approved"]


async def insert_new(coll, docs):
    """Insert by id; a duplicate-id error (the other replica booting at the same moment inserted it) is not a failure."""
    from pymongo.errors import BulkWriteError
    try:
        await coll.insert_many(docs, ordered=False)
    except BulkWriteError as e:
        if any(w.get("code") != 11000 for w in e.details.get("writeErrors", [])):
            raise


def read_pack(path=PACK):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json_util.loads(f.read())


async def import_pack(target=None, path=PACK):
    from core import db as default_db, now_iso
    d = target if target is not None else default_db
    for keys in (["id"], ["source", "source_id"], ["status", "rank", "room_conf"], ["room_class", "style"], ["batch_id"]):
        await d.pictures.create_index([(k, 1) for k in keys], unique=keys == ["id"])
    await d.picture_vault.create_index("id", unique=True)
    await d.poster_renders.create_index("id", unique=True)
    await d.poster_renders.create_index([("board_code", 1), ("rendered_at", -1)])
    await d.poster_jobs.create_index("id", unique=True)
    if not os.path.exists(path):
        return "skipped — no pictures pack"
    from starlette.concurrency import run_in_threadpool
    p = await run_in_threadpool(read_pack, path)
    added = {}
    for name in ("assets", "pictures", "poster_renders"):
        docs = p["collections"].get(name) or []
        ids = [x["id"] for x in docs]
        have = set()
        for i in range(0, len(ids), 1000):
            have |= {x["id"] async for x in d[name].find({"id": {"$in": ids[i:i + 1000]}}, {"_id": 0, "id": 1})}
        new = [x for x in docs if x["id"] not in have]
        for i in range(0, len(new), 500):
            await insert_new(d[name], [dict(x) for x in new[i:i + 500]])
        added[name] = len(new)
    await d.boot_meta.update_one({"id": "pictures_pack"}, {"$set": {"id": "pictures_pack", "version": p["version"], "exported_at": p["exported_at"], "last_import_at": now_iso(), "last_added": added},
                                                           "$inc": {"imports": 1}}, upsert=True)
    return f"pictures pack v{p['version']}: added {added.get('pictures', 0)} pictures, {added.get('assets', 0)} assets, {added.get('poster_renders', 0)} posters (insert by id only)"


async def import_designs(target=None, path=PACK):
    """ID2: new designs, their recipes and design poster boards by id only; design fields on the 15 original styles only where missing."""
    from core import db as default_db
    d = target if target is not None else default_db
    if not os.path.exists(path):
        return "skipped — no pack"
    from starlette.concurrency import run_in_threadpool
    p = await run_in_threadpool(read_pack, path)
    c = p["collections"]
    added = {}
    for name in ("indesign_styles", "room_styles", "boards"):
        docs = c.get(name) or []
        have = {x["id"] async for x in d[name].find({"id": {"$in": [x["id"] for x in docs]}}, {"_id": 0, "id": 1})}
        new = [dict(x) for x in docs if x["id"] not in have]
        if new:
            await insert_new(d[name], new)
        added[name] = len(new)
    n = 0
    for f in c.get("design_fields") or []:
        cur = await d.indesign_styles.find_one({"id": f["id"]}, {"_id": 0})
        add = {k: v for k, v in f["fields"].items() if cur is not None and k not in cur}
        if add:
            await d.indesign_styles.update_one({"id": f["id"]}, {"$set": add})
            n += 1
    return f"designs pack: +{added.get('indesign_styles', 0)} designs, +{added.get('room_styles', 0)} recipes, +{added.get('boards', 0)} poster boards, {n} original styles given design fields"


def export(path=PACK):
    from datetime import datetime, timezone

    from dotenv import load_dotenv
    from pymongo import MongoClient
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    pics = list(d.pictures.find({"status": {"$in": SHOWN}, "source": {"$ne": "vault"}}, {"_id": 0, "emb": 0}))
    aids = [x["asset_id"] for x in pics if x.get("asset_id")]
    renders = list(d.poster_renders.find({"unsplash_in_file": False}, {"_id": 0}))
    aids += [r["asset_id"] for r in renders]
    assets = list(d.assets.find({"id": {"$in": aids}}, {"_id": 0}))
    new = list(d.indesign_styles.find({"order": {"$gte": 6}}, {"_id": 0}))
    ids = [x["id"] for x in new]
    keep = ("code", "number", "status", "palette_named", "materials", "mood_words", "signature", "keywords", "design_source", "rooms", "hero", "card_set", "scores",
            "missing", "coherence", "kitchen_shape", "exclude")
    fields = [{"id": x["id"], "fields": {k: x[k] for k in keep if k in x}} for x in d.indesign_styles.find({"order": {"$lte": 5}}, {"_id": 0})]
    designs = {"indesign_styles": new, "room_styles": list(d.room_styles.find({"style_id": {"$in": ids}}, {"_id": 0})),
               "boards": list(d.boards.find({"type": "design"}, {"_id": 0})), "design_fields": fields}
    b = {"version": VERSION, "exported_at": datetime.now(timezone.utc).isoformat(), "collections": {"pictures": pics, "assets": assets, "poster_renders": renders, **designs}}
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(json_util.dumps(b))
    return {"pictures": len(pics), "assets": len(assets), "poster_renders": len(renders), "bytes": os.path.getsize(path)}


if __name__ == "__main__":
    print(export())
