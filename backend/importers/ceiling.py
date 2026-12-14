import base64
import json
import re

from starlette.concurrency import run_in_threadpool

from core import db, fold, now_iso, stable_id
from importers.legacy import CEILING, check_path, file_digest, store_images

FAMILY = {"key": "falseceiling", "name": "False ceiling"}
DATA_URI = re.compile(rb"data:image/(\w+);base64,([A-Za-z0-9+/=]+)")


def _value_after(txt: str, marker: str):
    i = txt.index(marker) + len(marker)
    while txt[i].isspace():
        i += 1
    return json.JSONDecoder().raw_decode(txt, i)[0]


def parse(path: str) -> dict:
    with open(path, "rb") as f:
        raw = f.read()
    imgs = []

    def rep(m):
        imgs.append((m.group(1).decode(), m.group(2)))
        return b"@@IMG%d@@" % len(imgs)
    txt = DATA_URI.sub(rep, raw).decode("utf-8")
    D = _value_after(txt, "var D =")
    hd = _value_after(txt, "hdSources =")
    num = lambda s: int(re.match(r"@@IMG(\d+)@@", s).group(1))
    return {"items": D["items"], "imgs": [num(s) for s in D["imgs"]],
            "hd": {int(k): {"n": num(v["src"]), "shape": v.get("shape")} for k, v in hd.items()}, "blobs": imgs}


async def run(job: dict, progress) -> dict:
    path = check_path(job["params"].get("source_path"), CEILING, ".html")
    await progress(stage="Reading Ceiling Studio", done=0, total=0)
    sha, size = await run_in_threadpool(file_digest, path)
    data = await run_in_threadpool(parse, path)
    blobs = data["blobs"]
    total = len(blobs)
    stored = {d["source_key"] async for d in db.assets.find({"source": "ceiling", "status": "stored"}, {"source_key": 1})}
    todo = [(f"ceiling:IMG{n}", n, {"imgn": f"IMG{n}"}) for n in range(1, total + 1) if f"ceiling:IMG{n}" not in stored]

    def read(n):
        mime, b64 = blobs[n - 1]
        return base64.b64decode(b64), f"image/{mime}", {}
    new_images, failed = await store_images(job["id"], "ceiling", todo, read, progress,
                                            done_offset=total - len(todo), total=total)
    assets = {d["meta"]["imgn"]: d async for d in db.assets.find({"source": "ceiling"}, {"_id": 0, "id": 1, "meta": 1, "variants.card": 1})}
    tiers = sorted({i["tier"] for i in data["items"]})
    subs = sorted({i["family"] for i in data["items"]})
    r = await db.families.update_one({"key": FAMILY["key"]}, {"$setOnInsert": {
        "id": stable_id("family", FAMILY["key"]), **FAMILY, "origin": "ceiling", "order": 999,
        "source_path": "Ceiling Studio · var D.items", "parent": "CEILINGS", "created_at": now_iso()},
        "$set": {"aliases": ["Ceiling Studio", "False ceiling", "Ceiling", "POP ceiling", "Gypsum ceiling"],
                 "collections": tiers, "sub_collections": subs, "source_count": len(data["items"])}}, upsert=True)
    new_family = 1 if r.upserted_id else 0
    new_items, broken, linked = 0, list(failed), set()
    for it in data["items"]:
        imgs = []
        main_n = data["imgs"][it["img"]] if 0 <= it["img"] < len(data["imgs"]) else None
        views = [(main_n, "Design view")]
        if it["img"] in data["hd"]:
            views.append((data["hd"][it["img"]]["n"], "High-resolution view"))
        for n, role in views:
            a = assets.get(f"IMG{n}") if n else None
            if not a:
                broken.append({"item_id": f"{FAMILY['key']}:{it['key']}", "imgn": f"IMG{n}" if n else None, "reason": "Image not stored"})
                continue
            linked.add(n)
            imgs.append({"asset_id": a["id"], "imgn": f"IMG{n}", "role": role,
                         "w": a["variants"]["card"]["w"], "h": a["variants"]["card"]["h"]})
        key = f"{FAMILY['key']}:{it['key']}"
        rooms = it.get("rooms") or [it.get("bestfor")]
        doc = {"id": stable_id("item", key), "key": key, "family": FAMILY["key"], "family_name": FAMILY["name"],
               "string_id": it["key"], "family_order": 999, "title": it["title"], "source_room": rooms[0], "rooms": rooms,
               "form": it.get("family"), "finish": it.get("materials"), "collection": it.get("tier"),
               "sub_collection": it.get("family"), "dimension_text": None, "detail": it.get("detail"),
               "raw_text": json.dumps({k: v for k, v in it.items() if k not in ("lo", "hi")}, ensure_ascii=False),
               "status": "unreviewed", "theme": "unassigned", "audience": "private", "source": "ceiling",
               "source_label": "Legacy Ceiling Studio", "created_at": now_iso()}
        search = fold(" | ".join([doc["title"], doc["finish"] or "", doc["form"] or "", " ".join(rooms), it.get("tier", ""),
                                  it.get("detail", ""), "False ceiling Ceiling Studio ceiling", key]))
        r = await db.items.update_one({"family": FAMILY["key"], "string_id": it["key"]}, {
            "$setOnInsert": doc, "$set": {"images": imgs, "image_count": len(imgs),
                                          "hero_asset": imgs[0]["asset_id"] if imgs else None, "search_text": search}}, upsert=True)
        new_items += 1 if r.upserted_id else 0
    orphaned = [{"imgn": f"IMG{n}", "reason": "Image not referenced by any ceiling design"} for n in range(1, total + 1) if n not in linked]
    count = await db.items.count_documents({"family": FAMILY["key"]})
    return {"source": {"path": path, "sha256": sha, "bytes": size},
            "totals": {"source_designs": len(data["items"]), "source_images": total, "imported_designs": count,
                       "stored_images": await db.assets.count_documents({"source": "ceiling", "status": "stored"}),
                       "new_designs": new_items, "new_images": new_images, "new_family": new_family,
                       "collections": len(tiers), "sub_collections": len(subs)},
            "collections": tiers, "broken": broken, "orphaned": orphaned}
