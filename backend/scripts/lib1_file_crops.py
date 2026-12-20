"""LIB1: store each board crop once via the storage adapter (the board picture itself is never touched) and file it in the inventory:
title = the board item name, its taxonomy category, the board's style / credit and a 'From the <board> vibe' link. Crops CLIP could not
place go to Need a look. Idempotent (one asset per sha256). Run after curation_env/lib1_crops.py: python scripts/lib1_file_crops.py"""
import asyncio
import io
import sys

sys.path.insert(0, "/app/backend")


async def main():
    from PIL import Image
    import gal1
    import lib1
    import taxonomy as tx
    from core import db, now_iso
    from storage import get_object
    src_cache, n = {}, 0
    import diskguard
    async for c in db.lib1_board_crops.find({"box": {"$ne": None}, "asset_id": {"$exists": False}}, {"_id": 0}):
        await diskguard.wait("LIB1 crops")
        if c["source_asset"] not in src_cache:
            a = await db.assets.find_one({"id": c["source_asset"]}, {"_id": 0, "variants": 1})
            v = (a or {}).get("variants") or {}
            src_cache = {c["source_asset"]: Image.open(io.BytesIO(get_object((v.get("large") or v.get("original"))["path"])[0])).convert("RGB")}
        im = src_cache[c["source_asset"]].crop(tuple(c["box"]))
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=88, method=4)
        a = await gal1.store_image(buf.getvalue(), {"kind": "lib1_board_crop", "board": c["board"], "box": c["box"]}, derived=1200)  # STO3: WebP only, ≤ 1200 px
        title = c.get("name") or (tx.label(c["category"]) if c.get("category") else "Board detail")
        meta = {"kind": "product" if c["how"] != "need a look" else None, "category": c.get("category"), "conf": 0.9 if c["how"] == "assigned" else (c.get("score") or 0),
                "method": "board crop", "title": title, "rooms": tx.rooms(c["category"])[:2] if c.get("category") else [], "style": c.get("style"), "tags": [t for t in (c.get("style"), c.get("board_name")) if t],
                "material": [], "credit": f"From the {c.get('board_name') or c['board']} vibe"}
        sha = (await db.assets.find_one({"id": a["asset_id"]}, {"_id": 0, "sha256": 1, "variants": 1}))
        v = sha.get("variants") or {}
        doc = {"assets": [a["asset_id"]], "n_assets": 1, "sources": ["Board crop"], "refs": [{"source": "Board crop", "ref": c["board"]}], "w": im.width, "h": im.height,
               "path": (v.get("card") or v.get("large") or v.get("original") or {}).get("path"), "owned": True, "meta": meta, "meta_at": now_iso(),
               "board_vibe": {"board": c["board"], "name": c.get("board_name"), "item": c.get("name")}}
        cur = lib1.current({"meta": meta})
        await db.lib1_inventory.update_one({"id": sha["sha256"]}, {"$set": {**doc, **cur, "filed": lib1.filed(cur)}, "$setOnInsert": {"id": sha["sha256"], "created_at": now_iso()}}, upsert=True)
        await db.lib1_board_crops.update_one({"id": c["id"]}, {"$set": {"asset_id": a["asset_id"], "sha": sha["sha256"]}})
        bw, bh = c["box"][2] - c["box"][0], c["box"][3] - c["box"][1]
        if c["how"] == "assigned" and (c.get("score") or 0) >= 0.9 and max(bw, bh) <= 2.2 * min(bw, bh):  # the crop is that item's board thumbnail (after a staff override); strips of several pictures are not
            await db.lib1_board_pictures.update_one({"board": c["board"], "name": c["name"], "how": "board crop"}, {"$set": {"asset_id": a["asset_id"], "how": "board crop", "score": c.get("score"),
                                                                                                    "category": c.get("category"), "board": c["board"], "name": c["name"]}}, upsert=True)
        n += 1
    print("filed crops", n)


asyncio.run(main())
