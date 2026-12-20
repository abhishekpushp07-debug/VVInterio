"""LIB1 — store the reviewed board crops (full run v3, free gates) once and file them: WebP ≤ 1200 px + card + thumb through the STO3 adapter,
pHash ≤ 6 collapse across boards (one file, ALL source boards as provenance). low_res crops (short side < 200 px at source) are stored for a
board's own product list only, never WoA aisle cards. Board originals are untouched; SEL1 room plans and board item lists are not changed.
Resumable. Run: python scripts/lib1_store_crops2.py"""
import asyncio
import io
import sys
import uuid

sys.path.insert(0, "/app/backend")
from PIL import Image  # noqa: E402

import diskguard  # noqa: E402
import gal1  # noqa: E402
import lib1  # noqa: E402
import taxonomy as tx  # noqa: E402
from core import db, now_iso  # noqa: E402
from pictures_quality import phash  # noqa: E402
from storage import get_object  # noqa: E402


def near(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1") <= 6


async def main():
    seen = [(c["phash"], c["id"]) async for c in db.lib1_crops2.find({}, {"_id": 0, "phash": 1, "id": 1})]
    done = set(await db.lib1_crops2.distinct("keys"))
    stored = merged = 0
    async for r in db.lib1_board_results.find({}, {"_id": 0}):
        crops = [("item", x) for x in r["items"]] + [("seen", x) for x in r["seen_products"]]
        crops = [(k, x) for k, x in crops if f"{r['asset_id']}:{x['box']}" not in done]
        if not crops:
            continue
        a = await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        orig = Image.open(io.BytesIO(await asyncio.to_thread(lambda: get_object((v.get("original") or v.get("large"))["path"])[0]))).convert("RGB")
        k_ = orig.width / ((v.get("large") or {}).get("w") or orig.width)
        b = await db.boards.find_one({"code": r["board"]}, {"_id": 0, "name": 1, "title": 1}) or {}
        bname = b.get("title") or b.get("name") or r["board"]
        for kind, x in crops:
            await diskguard.wait("LIB1 crops")
            key = f"{r['asset_id']}:{x['box']}"
            im = orig.crop(tuple(int(c * k_) for c in x["box"]))
            ph = phash(im)
            src = {"board": r["board"], "board_name": bname, "board_asset": r["asset_id"], "box": x["box"], "item": x.get("item"), "kind": kind}
            hit = next((i for h, i in seen if near(h, ph)), None)
            if hit:  # the same picture on another board → one file, more provenance
                await db.lib1_crops2.update_one({"id": hit}, {"$push": {"sources": src, "keys": key}})
                merged += 1
                continue
            buf = io.BytesIO()
            im.thumbnail((1200, 1200))
            im.save(buf, "WEBP", quality=86, method=4)
            st = await gal1.store_image(buf.getvalue(), {"kind": "lib1_board_crop_v2", "board": r["board"], "box": x["box"]}, derived=1200)
            asset = await db.assets.find_one({"id": st["asset_id"]}, {"_id": 0, "sha256": 1, "variants": 1})
            cid = uuid.uuid4().hex[:12]
            cat = x.get("category")
            await db.lib1_crops2.insert_one({"id": cid, "asset_id": st["asset_id"], "phash": ph, "category": cat, "rooms": x.get("rooms"), "low_res": x.get("low_res"),
                                             "conf": x.get("conf"), "sources": [src], "keys": [key], "credit": f"From the {bname} vibe", "at": now_iso()})
            seen.append((ph, cid))
            av = asset.get("variants") or {}
            meta = {"kind": "product" if cat else None, "category": cat, "conf": 0.9 if cat else 0, "method": "board crop", "title": x.get("item") or (tx.label(cat) if cat else "Board detail"),
                    "rooms": x.get("rooms") or [], "tags": [bname], "material": [], "credit": f"From the {bname} vibe"}
            cur = lib1.current({"meta": meta})
            await db.lib1_inventory.update_one({"id": asset["sha256"]}, {"$set": {
                "assets": [st["asset_id"]], "n_assets": 1, "sources": ["Board crop v2"], "refs": [{"source": "Board crop v2", "ref": r["board"]}], "w": im.width, "h": im.height,
                "path": (av.get("card") or av.get("large") or {}).get("path"), "owned": True, "meta": meta, "meta_at": now_iso(), "low_res": bool(x.get("low_res")),
                "board_vibe": {"board": r["board"], "name": bname, "item": x.get("item")}, **cur, "filed": lib1.filed(cur)},
                "$setOnInsert": {"id": asset["sha256"], "created_at": now_iso()}}, upsert=True)
            stored += 1
    print({"stored": stored, "collapsed": merged, "crops2": await db.lib1_crops2.count_documents({})}, flush=True)


if __name__ == "__main__":
    asyncio.run(main())
