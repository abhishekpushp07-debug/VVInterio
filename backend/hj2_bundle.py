"""HJ2: one-time, reversible Home Jewels bundle for production (items + files by sha256 + credits). Never runs automatically.
Preview:    python hj2_bundle.py export [dir]          → seed_data/hj2_bundle/ (manifest.json.gz + files/<sha256>.<ext>)
Production: python hj2_bundle.py import [dir]          → inserts missing items / assets by id; prints the batch id
            python hj2_bundle.py revert <batch_id>     → removes exactly what that import inserted"""
import asyncio
import gzip
import hashlib
import os
import sys
import uuid

from bson import json_util

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_data", "hj2_bundle")
STATUSES = ["ready", "approved"]
EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


async def export(d, out=DIR, read=None):
    import media
    read = read or (lambda aid: media._serve(aid, "original"))
    os.makedirs(os.path.join(out, "files"), exist_ok=True)
    items = await d.hj_items.find({"status": {"$in": STATUSES}, "uitest": {"$exists": False}}, {"_id": 0, "ai": 0, "tag_raw": 0}).to_list(5000)
    assets = await d.assets.find({"id": {"$in": [i["asset_id"] for i in items]}}, {"_id": 0}).to_list(5000)
    files = {}
    for a in assets:
        data, _ = await read(a["id"])
        sha = hashlib.sha256(data).hexdigest()
        name = f"{sha}.{EXT.get(a.get('mime'), 'bin')}"
        with open(os.path.join(out, "files", name), "wb") as f:
            f.write(data)
        files[a["id"]] = {"file": name, "sha256": sha, "mime": a.get("mime")}
    cats = await d.hj_categories.find({}, {"_id": 0}).to_list(100)
    with gzip.open(os.path.join(out, "manifest.json.gz"), "wt", encoding="utf-8") as f:
        f.write(json_util.dumps({"version": 1, "items": items, "assets": assets, "files": files, "categories": cats}))
    return {"items": len(items), "assets": len(assets), "dir": out}


async def import_bundle(d, src=DIR, put=None, exists=None):
    """Insert-only by id; an asset whose stored object can't be read is re-made from the bundle file (sha256 checked)."""
    import media
    import supa1
    from core import now_iso
    with gzip.open(os.path.join(src, "manifest.json.gz"), "rt", encoding="utf-8") as f:
        m = json_util.loads(f.read())
    put = put or supa1.asset_put("hj")
    exists = exists or (lambda aid: media._serve(aid, "thumb"))
    batch = {"id": uuid.uuid4().hex, "items": [], "assets": [], "at": now_iso()}
    have_assets = set(await d.assets.distinct("id", {"id": {"$in": [a["id"] for a in m["assets"]]}}))
    for a in m["assets"]:
        if a["id"] in have_assets:
            continue
        fi = m["files"][a["id"]]
        with open(os.path.join(src, "files", fi["file"]), "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != fi["sha256"]:
            raise RuntimeError(f"bundle file {fi['file']} is damaged")
        await d.assets.insert_one(dict(a))
        try:
            await exists(a["id"])
        except Exception:  # noqa: BLE001 — not in this environment's storage: store it again from the bundle
            new = media.make_asset("hj", a["source_key"], data, fi["mime"], a.get("meta") or {}, put)
            await d.assets.update_one({"id": a["id"]}, {"$set": {"variants": new["variants"]}})
        batch["assets"].append(a["id"])
    have_items = set(await d.hj_items.distinct("id", {"id": {"$in": [i["id"] for i in m["items"]]}}))
    for i in m["items"]:
        if i["id"] not in have_items:
            await d.hj_items.insert_one(dict(i))
            batch["items"].append(i["id"])
    for c in m["categories"]:
        await d.hj_categories.update_one({"key": c["key"]}, {"$setOnInsert": c}, upsert=True)
    await d.hj_bundle_imports.insert_one(dict(batch))
    return {"batch": batch["id"], "items": len(batch["items"]), "assets": len(batch["assets"])}


async def revert(d, batch_id):
    b = await d.hj_bundle_imports.find_one({"id": batch_id})
    if not b or b.get("reverted_at"):
        return {"reverted": 0}
    await d.hj_items.delete_many({"id": {"$in": b["items"]}})
    await d.assets.delete_many({"id": {"$in": b["assets"]}})
    from core import now_iso
    await d.hj_bundle_imports.update_one({"id": batch_id}, {"$set": {"reverted_at": now_iso()}})
    return {"reverted": len(b["items"]), "assets": len(b["assets"])}


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    from core import db
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "export":
        print(asyncio.run(export(db, sys.argv[2] if len(sys.argv) > 2 else DIR)))
    elif cmd == "import":
        print(asyncio.run(import_bundle(db, sys.argv[2] if len(sys.argv) > 2 else DIR)))
    elif cmd == "revert":
        print(asyncio.run(revert(db, sys.argv[2])))
    else:
        print(__doc__)


# ---------- evening release: by-reference bundle (same Supabase bucket; no file copies) ----------
async def export_ref(d):
    """APPROVED jewels only, with their asset records (files stay where they are: sb:// paths in the shared bucket), categories, hj3 palettes."""
    items = await d.hj_items.find({"status": "approved", "uitest": {"$exists": False}, "fixture": {"$exists": False}}, {"_id": 0, "ai": 0, "tag_raw": 0}).to_list(5000)
    assets = await d.assets.find({"id": {"$in": [i["asset_id"] for i in items]}}, {"_id": 0}).to_list(5000)
    ok = {a["id"] for a in assets if all(str((v or {}).get("path", "")).startswith("sb://") for v in (a.get("variants") or {}).values()) and a.get("variants")}
    items = [i for i in items if i["asset_id"] in ok]  # only jewels whose files live in the shared bucket
    assets = [a for a in assets if a["id"] in ok]
    pals = await d.hj3_palettes.find({}, {"_id": 0}).to_list(20000)
    return {"version": 2, "kind": "hj", "items": items, "assets": assets, "categories": await d.hj_categories.find({}, {"_id": 0}).to_list(100), "palettes": pals}


async def import_ref(d, m, dry_run=True):
    """Insert-only by id (never overwrites a jewel / asset / palette already there); one batch, reverted exactly by revert()."""
    from core import now_iso
    have_a = set(await d.assets.distinct("id", {"id": {"$in": [a["id"] for a in m["assets"]]}}))
    have_i = set(await d.hj_items.distinct("id", {"id": {"$in": [i["id"] for i in m["items"]]}}))
    have_p = set(await d.hj3_palettes.distinct("asset_id", {"asset_id": {"$in": [p["asset_id"] for p in m.get("palettes") or []]}}))
    new_a = [a for a in m["assets"] if a["id"] not in have_a]
    new_i = [i for i in m["items"] if i["id"] not in have_i]
    new_p = [p for p in m.get("palettes") or [] if p.get("asset_id") and p["asset_id"] not in have_p]
    new_c = [c for c in m.get("categories") or [] if not await d.hj_categories.find_one({"key": c["key"]}, {"_id": 1})]
    rep = {"jewels_in_bundle": len(m["items"]), "jewels_already_here": len(have_i), "jewels_to_add": len(new_i), "assets_to_add": len(new_a),
           "palettes_to_add": len(new_p), "categories_to_add": len(new_c), "dry_run": dry_run}
    if dry_run:
        return rep
    batch = {"id": uuid.uuid4().hex, "items": [i["id"] for i in new_i], "assets": [a["id"] for a in new_a], "palettes": [p["asset_id"] for p in new_p],
             "categories": [c["key"] for c in new_c], "at": now_iso(), "kind": "by_reference"}
    await d.hj_bundle_imports.insert_one(dict(batch))  # first: an interrupted import is still revertible
    if new_a:
        await d.assets.insert_many([dict(a) for a in new_a])
    if new_i:
        await d.hj_items.insert_many([dict(i) for i in new_i])
    if new_p:
        await d.hj3_palettes.insert_many([dict(p) for p in new_p])
    if new_c:
        await d.hj_categories.insert_many([dict(c) for c in new_c])
    return {**rep, "batch": batch["id"]}


async def revert_ref(d, batch_id):
    b = await d.hj_bundle_imports.find_one({"id": batch_id})
    if not b or b.get("reverted_at"):
        return {"reverted": 0}
    from core import now_iso
    await d.hj_items.delete_many({"id": {"$in": b["items"]}})
    await d.assets.delete_many({"id": {"$in": b["assets"]}})
    await d.hj3_palettes.delete_many({"asset_id": {"$in": b.get("palettes") or []}})
    await d.hj_categories.delete_many({"key": {"$in": b.get("categories") or []}})
    await d.hj_bundle_imports.update_one({"id": batch_id}, {"$set": {"reverted_at": now_iso()}})
    return {"reverted": len(b["items"]), "assets": len(b["assets"])}
