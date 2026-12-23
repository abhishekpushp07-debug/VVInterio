"""CONT1: display-only hides of weak pictures (CEO sheets). Records, assets, hearts, versions and PDFs are never changed.
A family that hearted a picture before the hide keeps seeing it. One audited batch + Undo per sheet; the audit is written first."""
import json
import re
import time
import uuid

from core import db, now_iso

OUT = "/app/memory/product/cont1"
_cache = {"at": 0, "keys": set(), "shas": set()}


_order = {"at": 0, "map": {}}
CATS = re.compile(r"bedside|\bbeds?\b|bed frames|headboard|false ceiling|ceiling", re.I)


def is_cont1_group(name):
    return bool(CATS.search(str(name or "")))


async def ai_order():
    """CTO (iter 167): published AI concepts lead the CONT1 categories; within the block, palettes and layouts are interleaved so look-alikes never sit together."""
    if time.time() - _order["at"] < 60:
        return _order["map"]
    rows = [r async for r in db.pictures.find({"cont1": True, "status": "Approved"}, {"_id": 0, "id": 1, "title": 1, "prompt": 1, "created_at": 1}).sort("created_at", 1)]
    pal = lambda r: (re.search(r"[Pp]alette:? ([a-z ]+?)(?:;|,|\.)", r.get("prompt") or "") or re.search(r"palette ([a-z ]+?),", r.get("prompt") or "") or [None, ""])[1].split(" and ")[0]  # noqa: E731
    shape = lambda r: (r.get("title") or "").split(" · ")[-1].split()[:3]  # noqa: E731
    out, by = {}, {}
    for r in rows:
        by.setdefault((r.get("title") or "").split(" · ")[1] if " · " in (r.get("title") or "") else "", []).append(r)
    for lst in by.values():
        prev, left, n = None, list(lst), 0
        while left:
            nxt = next((r for r in left if not prev or (pal(r) != pal(prev) and shape(r) != shape(prev))), left[0])
            left.remove(nxt)
            out[nxt["id"]] = n
            prev, n = nxt, n + 1
    _order.update(at=time.time(), map=out)
    return out


async def hidden():
    if time.time() - _cache["at"] > 30:
        rows = [r async for r in db.cont1_hides.find({"active": True}, {"_id": 0, "key": 1, "sha": 1})]
        _cache.update(at=time.time(), keys={r["key"] for r in rows}, shas={r["sha"] for r in rows if r.get("sha")})
    return _cache["keys"], _cache["shas"]


def keep(cards, hearts, keys, shas):
    return [c for c in cards if c["key"] in hearts or not (c["key"] in keys or (c.get("sha") and c["sha"] in shas))]


async def apply_sheet(sheet, tiles, by):
    """Hide exactly these tiles of cont1/<sheet>.json. Audit + undo first (REQ-2753), then the hides."""
    m = {t["tile"]: t for t in json.load(open(f"{OUT}/{sheet}.json"))}
    bad = [t for t in tiles if t not in m]
    if bad:
        raise ValueError(f"{sheet}: no tiles {bad}")
    bid, at = uuid.uuid4().hex, now_iso()
    rows = [{"key": m[t]["key"], "sha": m[t].get("sha"), "asset_id": m[t].get("asset_id"), "item_id": m[t].get("item_id"), "tile": t, "set": sheet.rsplit("_", 1)[0][6:],
             "sheet": sheet, "batch": bid, "by": by, "at": at, "active": True} for t in sorted(set(tiles))]
    await db.cont1_audit.insert_one({"id": bid, "sheet": sheet, "by": by, "at": at, "hide": [r["key"] for r in rows], "undo": {"batch": bid}, "state": "applying"})
    if rows:
        await db.cont1_hides.insert_many([dict(r) for r in rows])
    await db.cont1_audit.update_one({"id": bid}, {"$set": {"state": "applied"}})
    _cache["at"] = 0
    return {"sheet": sheet, "hidden": len(rows), "undo": bid}


async def undo_publish(bid, by):  # CONT1 publish Undo: the pictures leave Inspirational / WoA (kept, status Withdrawn)
    a = await db.cont1_audit.find_one({"id": bid, "sheet": "publish"})
    r = await db.pictures.update_many({"id": {"$in": a["undo"]["pictures"]}}, {"$set": {"status": "Withdrawn", "withdrawn_by": by, "withdrawn_at": now_iso()}})
    await db.cont1_audit.update_one({"id": bid}, {"$set": {"state": "undone", "undone_by": by}})
    return {"withdrawn": r.modified_count}


async def undo(bid, by):
    r = await db.cont1_hides.update_many({"batch": bid, "active": True}, {"$set": {"active": False, "undone_at": now_iso(), "undone_by": by}})
    await db.cont1_audit.update_one({"id": bid}, {"$set": {"state": "undone", "undone_by": by}})
    _cache["at"] = 0
    return {"undone": r.modified_count}
