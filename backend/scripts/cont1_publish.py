"""CONT1 publish (after CEO picks): approved AI concepts → object storage asset + an Approved library picture with its category tag,
so it shows in Inspirational and World of Aesthetics under that category (False ceiling: both tabs, INSP6 swap honoured), ranked first. Usage: cont1_publish.py picks.json"""
import asyncio
import json
import sys
import uuid

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import supa1  # noqa: E402
from core import db, now_iso  # noqa: E402
from cont1_ai import LABEL  # noqa: E402
from media import make_asset  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402

DIR = "/app/memory/product/cont1"
CAT = {"ceiling": ("tg-cat-false-ceiling", "False ceiling"), "bedside": ("tg-cat-bedside-table", "Bedside table"), "bed": ("tg-cat-bed", "Bed")}
ROOM = [("foyer", "foyer"), ("puja", "puja room"), ("kids", "kids bedroom"), ("guest", "guest bedroom"), ("master", "master bedroom"), ("dining", "dining"), ("living", "living room")]


def room_of(prompt):
    p = prompt.lower()
    return next((r for k, r in ROOM if k in p), "master bedroom")


def short(prompt, cat):
    p = prompt.split(". ", 1)[1] if ". " in prompt else prompt
    return f"{LABEL} · {CAT[cat][1]} · " + p.split(".")[0].replace("The false ceiling is the hero: ", "").replace("Close, hero-forward framing: ", "")[:70]


async def publish(r, src_dir, where):
    key = r["id"] if where in ("pilot", "scale") else f"{where}:{r['id']}"  # pilot / scale / gap reuse ids like ceiling_1
    if await db.pictures.find_one({"cont1_id": key}):
        return None
    data = open(f"{src_dir}/{r['id']}.png", "rb").read()
    a = await run_in_threadpool(make_asset, "cont1", f"cont1/{r['id']}" if key == r["id"] else f"cont1/{where}/{r['id']}", data, "image/png", {"cont1": r["id"], "label": LABEL}, put=supa1.asset_put("cont1"))
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    tag, name = CAT[r["cat"]]
    pid, at = uuid.uuid4().hex[:12], now_iso()
    await db.pictures.insert_one({"id": pid, "source": "vv", "source_id": a["id"], "asset_id": a["id"], "title": short(r["prompt"], r["cat"]), "width": r["size"][0], "height": r["size"][1],
                                  "room_class": room_of(r["prompt"]), "tags": ["AI-made", "AI concept"], "ai_made": True, "kind": "ai", "status": "Approved", "decided_at": at, "created_at": at,
                                  "quality": 0.97, "credit": {"text": LABEL, "name": LABEL}, "licence": {"code": "vv-ai-concept", "label": LABEL}, "cont1_id": key, "cont1": True,
                                  "model": r.get("model"), "prompt": r["prompt"]})
    await db.tag_usage.insert_one({"kind": "picture", "ref_id": pid, "tag_id": tag, "tag_id_seed": "manual", "field": "categories", "value": name, "at": at, "by": "CONT1 publish"})
    return pid


async def main():
    picks = json.load(open(sys.argv[1]))  # {"pilot": ["ceiling_1", ...], "scale": ["bedside_3", ...]}
    out, audit = [], uuid.uuid4().hex
    await db.cont1_audit.insert_one({"id": audit, "sheet": "publish", "by": "CEO picks, CONT1 publish", "at": now_iso(), "picks": picks, "state": "applying"})  # audit first
    for where, ids in picks.items():
        src = f"{DIR}/{where}"
        rows = json.load(open(f"{src}/{where}.json"))
        rows = {r["id"]: r for r in (rows if isinstance(rows, list) else rows.values())}
        for i in ids:
            out.append((i, await publish(rows[i], src, where)))
    bid = uuid.uuid4().hex
    await db.cont1_audit.update_one({"id": audit}, {"$set": {"published": [p for _, p in out if p], "state": "applied", "undo": {"pictures": [p for _, p in out if p], "set_status": "Withdrawn"}}})
    print("undo id", audit, bid[:0])
    print(len([p for _, p in out if p]), "published")


if __name__ == "__main__":
    asyncio.run(main())
