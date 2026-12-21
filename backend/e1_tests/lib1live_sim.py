"""LIB1-LIVE simulation on a THROWAWAY database (DB_NAME set by the caller), fake store, AI replaced by a test double (0 paid calls).
python lib1live_sim.py live <bundle_out.json>   |   python lib1live_sim.py bundle <bundle_in.json>   → JSON on stdout."""
import asyncio
import io
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app/backend")
assert os.environ["DB_NAME"].startswith("vvtest_"), "throwaway DB only"
os.environ.pop("EMERGENT_LLM_KEY", None)
from PIL import Image, ImageDraw  # noqa: E402

import lib1_ai  # noqa: E402
from core import db, now_iso  # noqa: E402

CALLS = []
BOARD_OUT = {"products": [{"name": "Sapphire velvet sofa", "category": "sofa", "box_2d": [444, 83, 888, 500], "confidence": 0.9},
                          {"name": "Oak coffee table", "category": "coffee_table", "box_2d": [667, 542, 888, 833], "confidence": 0.9},
                          {"name": "Rattan pendant", "category": "pendant", "box_2d": [55, 667, 333, 792], "confidence": 0.85},
                          {"name": "Brass floor lamp", "category": "floor_lamp", "box_2d": [100, 80, 400, 250], "confidence": 0.8}]}


async def fake_call(kind, prompt, data, side=512, max_tokens=400, switch="lib1", cap_fn=None):
    import paid_ai
    if switch and not await paid_ai.is_on(switch):
        raise lib1_ai.Stop("paused")
    if cap_fn and (m := await cap_fn()):
        raise lib1_ai.Stop(m)
    inr = {"lib1_live_board": 0.5, "lib1_live_tag": 0.05}.get(kind, 0.01)
    CALLS.append(kind)
    await db.ai_calls.insert_one({"kind": kind, "cost_inr": inr, "ok": True, "fake": True, "at": now_iso()})
    if kind.endswith("_board"):
        return dict(BOARD_OUT), inr
    if kind.endswith("_verify"):
        return {"is": True, "conf": 0.9, "material_ok": True}, inr
    return {"kind": "product", "category": "sofa", "rooms": ["Living"], "conf": 0.9, "tags": ["velvet"]}, inr


fake_call.mocked = True
lib1_ai.call = fake_call


def board_png(seed=0):
    im = Image.new("RGB", (1200, 900), (236, 230, 220))
    d = ImageDraw.Draw(im)
    d.rectangle((100, 400, 600, 800), fill=(20, 40, 120))
    d.rectangle((650, 600, 1000, 800), fill=(150, 105, 60))
    d.rectangle((800, 50, 950, 300), fill=(200, 170, 120))
    d.rectangle((80, 100, 250, 400), fill=(180, 150, 60 + seed))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def lib_png():
    im = Image.new("RGB", (800, 600), (90, 110, 70))
    ImageDraw.Draw(im).ellipse((200, 150, 600, 450), fill=(230, 220, 200))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


async def seed(code, seed_n=0):
    import gal1
    await db.boards.update_one({"code": code}, {"$set": {"code": code, "name": f"Live test {code}", "furniture": ["Sapphire velvet sofa", "Oak coffee table"],
                                                       "lighting": ["Rattan pendant"], "decor": []}}, upsert=True)
    st = await gal1.store_image(board_png(seed_n), {"kind": "poster"}, derived=1200)
    await db.assets.update_one({"id": st["asset_id"]}, {"$set": {"source": "poster", "meta.poster": {"board": code}, "created_at": now_iso()}})
    return st["asset_id"]


async def live(out):
    import lib1_bundle
    import lib1_live
    r = {"month_start_ist": lib1_live.month_start(datetime(2026, 12, 31, 19, 0, tzinfo=timezone.utc))}
    await seed("LT-1")
    import gal1
    await gal1.store_image(lib_png(), {"kind": "gallery"}, derived=1200)
    await db.settings.update_one({"id": "lib1_live_baseline"}, {"$set": {"at": "2000-01-01T00:00:00+00:00"}}, upsert=True)  # deploy baseline: these sim pictures arrive after it
    r["ingest"] = await lib1_live.ingest()
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1_live": False}}, upsert=True)
    r["off"] = await lib1_live.run_queue(10)
    r["calls_off"] = len(CALLS)
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1_live": True}}, upsert=True)
    r["on"] = await lib1_live.run_queue(10)
    r["calls_on"] = list(CALLS)
    br = await db.lib1_board_results.find_one({"board": "LT-1"}, {"_id": 0})
    r["board"] = {"flag": br["flag"], "items": [i["item"] for i in br["items"]], "seen": len(br["seen_products"])}
    r["crops"] = await db.lib1_crops2.count_documents({})
    r["woa"] = await db.woa_lib1.count_documents({})
    r["woa_families"] = sorted(await db.woa_lib1.distinct("family"))
    r["waiting"] = sorted(await db.woa_lib1_waiting.distinct("family"))
    import woa_lib1
    for i in range(6):  # five more Lights cards arrive → the Lights aisle appears with all six
        await db.lib1_inventory.insert_one({"id": f"simlight{i:02d}", "kind": "product", "category": "pendant", "filed": True, "owned": True, "assets": [f"simasset{i}"],
                                            "title": f"Sim pendant {i}", "rooms": ["Living"], "sources": ["Gallery"], "w": 600, "h": 600})
        await woa_lib1.upsert([f"simlight{i:02d}"])
        if i == 3:
            r["waiting_at_5"] = await db.woa_lib1_waiting.count_documents({"family": "lib1:lights"})
    r["lights_visible"] = await db.woa_lib1.count_documents({"family": "lib1:lights"})
    r["waiting_after"] = await db.woa_lib1_waiting.count_documents({})
    r["image_ai"] = await db.lib1_inventory.count_documents({"ai": {"$exists": True}, "sources": {"$ne": "Board crop v2"}})
    await db.ai_calls.insert_one({"kind": "lib1_live_board", "cost_inr": 200.0, "fake": True, "at": now_iso()})  # the month is now past ₹200
    await seed("LT-2", 40)
    r["ingest2"] = await lib1_live.ingest()
    n0 = len(CALLS)
    r["capped"] = await lib1_live.run_queue(10)
    r["calls_capped"] = len(CALLS) - n0
    q = await db.lib1_live_queue.find_one({"board": "LT-2"}, {"_id": 0})
    r["queued_why"] = q.get("why")
    r["queue_after_cap"] = q["status"]
    r["status"] = await lib1_live.status()
    r["read_now"] = await lib1_live.process(q, force=True)
    r["after_read_now"] = (await db.lib1_live_queue.find_one({"id": q["id"]}, {"_id": 0, "status": 1}))["status"]
    json.dump(await lib1_bundle.export(), open(out, "w"), default=str)
    print(json.dumps(r, default=str))


async def bundle(path):
    import lib1_bundle
    import lib1_live
    b = json.load(open(path))
    r = {"bundle": {k: len(b[k]) for k in ("inventory", "boards", "crops")}}
    await seed("LT-1")  # the same board picture (same sha) is added on "live"
    import gal1
    await gal1.store_image(lib_png(), {"kind": "gallery"}, derived=1200)
    await db.settings.update_one({"id": "lib1_live_baseline"}, {"$set": {"at": "2000-01-01T00:00:00+00:00"}}, upsert=True)  # deploy baseline: these sim pictures arrive after it
    r["ingest"] = await lib1_live.ingest()
    before = {x["id"]: {k: x.get(k) for k in ("ai", "staff", "rule", "category", "method")} async for x in db.lib1_inventory.find({}, {"_id": 0})}
    r["dry"] = await lib1_bundle.import_(b, dry_run=True)
    r["dry_wrote"] = await db.lib1_bundle_inv.count_documents({}) + await db.lib1_bundle_undo.count_documents({})
    r["apply"] = await lib1_bundle.import_(b, dry_run=False)
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1_live": True}}, upsert=True)
    r["run"] = await lib1_live.run_queue(10)
    r["calls"] = len(CALLS)
    br = await db.lib1_board_results.find_one({"board": "LT-1"}, {"_id": 0})
    r["board_transferred"] = bool(br and br.get("transferred")) and [i["item"] for i in br["items"]]
    r["crops"] = await db.lib1_crops2.count_documents({"transferred": True})
    r["undo"] = await lib1_bundle.undo(r["apply"]["batch"])
    after = {x["id"]: {k: x.get(k) for k in ("ai", "staff", "rule", "category", "method")} async for x in db.lib1_inventory.find({"id": {"$in": list(before)}}, {"_id": 0})}
    r["undo_exact_for_imported_rows"] = all(after[i] == before[i] for i in before if i in after)
    r["staged_left"] = sum([await db[c].count_documents({}) for c in ("lib1_bundle_inv", "lib1_bundle_boards", "lib1_bundle_crops", "lib1_bundle_undo")])
    print(json.dumps(r, default=str))


if __name__ == "__main__":
    asyncio.run(live(sys.argv[2]) if sys.argv[1] == "live" else bundle(sys.argv[2]))
