"""HJ5 Pinterest sheet 2+ (CEO): dry run → bring into review (hj5 ON for this run only) → 48-tile sheets per board with suggested rooms. Approves nothing."""
import asyncio
import io
import json
import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import hj1  # noqa: E402
import hj3  # noqa: E402
import hj5  # noqa: E402
import pinterest_src as ps  # noqa: E402
from core import db, now_iso  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402

OUT = "/app/memory/product/hj5"
SAME = 12  # pHash bits: two pins this close are the same styled scene
GATE = {"small", "duplicate", "prefilter", "fetch", "text", "watermark", "phone"}  # gate rejects stay off the sheets (counted only)


def rooms_for(cat, ai):
    return list(dict.fromkeys([*(ai or {}).get("rooms", []), *hj3.CAT_ROOMS.get(cat, ["Living room"])]))


async def sheets(run_id, rep):
    sent = []
    for b in rep["boards"]:
        rows = [r async for r in db.hj_items.find({"hj5_run": run_id, "source": "pinterest", **({"category": b["category"]} if b.get("category") else {}), "$or": [{"status": "ready"}, {"status": "rejected", "reason": {"$nin": list(GATE)}}]}, {"_id": 0}).sort("created_at", 1)]
        ok = lambda r: r["status"] == "ready" or ((r.get("ai") or {}).get("fit") or 0) >= 7 and ((r.get("ai") or {}).get("beauty") or 0) >= 7  # noqa: E731 — CEO: READY first, then AI rejects f≥7 b≥7
        b["low_ai_hidden"] = sum(not ok(r) for r in rows)
        rows, keep = [r for r in rows if ok(r)], []
        for r in sorted(rows, key=lambda r: (r["status"] != "ready", -((r.get("ai") or {}).get("fit") or 0) - ((r.get("ai") or {}).get("beauty") or 0))):  # CEO: same styled scene → best one only
            if not any(bin(int(r.get("phash") or "0", 16) ^ int(k.get("phash") or "0", 16)).count("1") <= SAME for k in keep if r.get("phash") and k.get("phash")):
                keep.append(r)
        b["same_scene_hidden"] = len(rows) - len(keep)
        rows = sorted(keep, key=lambda r: (r["status"] != "ready", r["created_at"]))
        slug = b.get("slug") or b["category"]
        for f in os.listdir(OUT):
            if f.startswith(f"review_pin_{slug}_") and f[len(f"review_pin_{slug}_"):].split(".")[0].isdigit():
                os.remove(f"{OUT}/{f}")
        for k in range(0, len(rows), 48):
            part, tiles, mp = rows[k:k + 48], [], []
            for n, r in enumerate(part, 1):
                try:
                    data = await run_in_threadpool(hj1._download, {"store_url": r.get("image_url"), "source": "pinterest"})
                except Exception:
                    continue
                ai = r.get("ai") or {}
                sug = rooms_for(r["category"], ai)
                await db.hj_items.update_one({"id": r["id"]}, {"$set": {"suggested_rooms": sug}})
                out = "READY" if r["status"] == "ready" else f"AI {r.get('reason')}"
                tiles.append((n, data, f"{out} f{ai.get('fit', '?')} b{ai.get('beauty', '?')}"))
                mp.append({"tile": n, "item_id": r["id"], "pin": r["source_id"], "link": r.get("source_url"), "board": b["name"], "category": r["category"], "status": r["status"],
                           "reason": r.get("reason"), "fit": ai.get("fit"), "beauty": ai.get("beauty"), "suggested_rooms": sug})
            name = f"review_pin_{slug}_{k // 48 + 1}"
            hj5.sheet(tiles, f"{OUT}/{name}.png")
            json.dump(mp, open(f"{OUT}/{name}.json", "w"), indent=1)
            sent.append(name)
        b["sheets"] = [x for x in sent if x.startswith(f"review_pin_{slug}_")]
        b["on_sheets"] = len(rows)


async def main():
    rep, todo = await ps._sorted(False)
    json.dump(rep, open(f"{OUT}/pin_dry_run_2.json", "w"), indent=1)
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj5": True}}, upsert=True)
    if os.path.exists("/tmp/hj5.stop"):
        os.remove("/tmp/hj5.stop")
    try:
        for b in rep["boards"]:
            run_id = "pin-" + os.urandom(4).hex()
            mine = [r for r in todo if r["hj_category"] == b["category"]] if todo and "hj_category" in todo[0] else [r for r in todo if r.get("category") == b["category"]]
            await db.hj_runs.insert_one({"id": run_id, "kind": "hj5_pinterest", "state": "running", "queued": len(mine), "board": b["name"], "by": "CEO sheet 2+ (script)", "at": now_iso()})
            await ps.bring_run(run_id, mine)
            b["run"] = await db.hj_runs.find_one({"id": run_id}, {"_id": 0})
            await sheets(run_id, {"boards": [b]})
            json.dump(rep, open(f"{OUT}/pin_run2_status.json", "w"), indent=1, default=str)
            if b["run"].get("stopped"):
                break
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj5": False}}, upsert=True)
        open("/tmp/hj5.stop", "w").close()
    rep["done"] = True
    json.dump(rep, open(f"{OUT}/pin_run2_status.json", "w"), indent=1, default=str)


async def part2():
    """CEO: pins the old title words blocked (Pinterest only) → AI check → one 'part 2' sheet; each keeps its board's category."""
    runs = [r["id"] async for r in db.hj_runs.find({"by": "CEO sheet 2+ (script)"}, {"id": 1})]
    old = [r async for r in db.hj_items.find({"hj5_run": {"$in": runs}, "reason": "prefilter", "source": "pinterest"}, {"_id": 0})]
    redo = [r for r in old if hj5.PIN_OK.search(r.get("title") or "") and not (hj1.BAD_WORDS.search(hj5.PIN_OK.sub(" ", hj5.LET5.sub(" ", r["title"]))) or hj5.BAD5.search(r["title"]))]
    pins = {}
    for b in await ps.boards():
        for p in await ps.pins(b):
            pins[p["id"]] = (p, b["category"])
    todo = [ps.row_of(*pins[r["source_id"]]) for r in redo if r["source_id"] in pins]
    await db.hj_items.update_many({"id": {"$in": [r["id"] for r in redo]}}, {"$set": {"status": "superseded", "superseded_by": "part2 (CEO gate call)"}, "$unset": {"sha256": "", "phash": "", "hj5_run": ""}})
    run_id = "pin-" + os.urandom(4).hex()
    await db.hj_runs.insert_one({"id": run_id, "kind": "hj5_pinterest", "state": "running", "queued": len(todo), "board": "part 2 (title words)", "by": "CEO sheet 2+ part 2", "at": now_iso()})
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj5": True}}, upsert=True)
    if os.path.exists("/tmp/hj5.stop"):
        os.remove("/tmp/hj5.stop")
    try:
        await ps.bring_run(run_id, todo)
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj5": False}}, upsert=True)
        open("/tmp/hj5.stop", "w").close()
    b = {"slug": "part2", "name": "part 2", "run": await db.hj_runs.find_one({"id": run_id}, {"_id": 0})}
    await sheets(run_id, {"boards": [b]})
    print(len(old), len(redo), len(todo), json.dumps({k: b.get(k) for k in ("on_sheets", "low_ai_hidden", "same_scene_hidden", "sheets")}), {k: b["run"].get(k) for k in ("ready", "rejected", "spent_inr")})


async def regen(cat):
    run = await db.hj_runs.find_one({"kind": "hj5_pinterest", "by": "CEO sheet 2+ (script)", "state": {"$in": ["done", "stopped"]}, "queued": {"$gt": 0},
                                     "board": next(b["name"] for b in json.load(open(f"{OUT}/pin_dry_run_2.json"))["boards"] if b["category"] == cat)}, {"_id": 0}, sort=[("at", -1)])
    b = {"category": cat, "name": run["board"], "run": run}
    await sheets(run["id"], {"boards": [b]})
    print(json.dumps({k: b.get(k) for k in ("name", "on_sheets", "low_ai_hidden", "same_scene_hidden", "sheets")}), {k: run.get(k) for k in ("queued", "ready", "rejected", "spent_inr")})


asyncio.run(regen(sys.argv[2]) if sys.argv[1:2] == ["--sheets"] else part2() if sys.argv[1:2] == ["--part2"] else main())
