"""VB1 pocket 1 — data audit (read only) + the phase snapshot (hearts / selections / versions / board-file sha).
PYTHONPATH=. python scripts/vb1_audit.py → /app/memory/product/vb1/audit.json + snap_p1.json"""
import asyncio
import hashlib
import json
import sys
from collections import Counter

sys.path.insert(0, "/app/backend")
import taxonomy as tx  # noqa: E402
from core import db  # noqa: E402

OUT = "/app/memory/product/vb1"
PALETTE_COLLECTIONS = None  # colour collections = boards with roles but no item lists and a colour-family collection name


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


def hidden(b):
    return str(b.get("hidden")).lower() in ("true", "1", "yes")


def source_of(b):
    if b.get("collection") == "Board library":
        return "inspirational"
    if b.get("collection") == "Editorial" or b.get("type") == "design" or not b.get("collection"):
        return "curated"
    return "palette"


async def main():
    import insp1
    import lib1
    boards = [b async for b in db.boards.find({}, {"_id": 0})]
    shown = {r["code"] for r in await insp1.gallery_rows()}
    src = Counter(source_of(b) for b in boards)
    live = Counter(source_of(b) for b in boards if source_of(b) != "inspirational" and str(b.get("status", "")).lower() == "approved" and not hidden(b)
                   or b.get("code") in shown)
    items = [n for b in boards for p in ("furniture", "lighting", "decor") for n in b.get(p) or []]
    per = [sum(len(b.get(p) or []) for p in ("furniture", "lighting", "decor")) for b in boards if source_of(b) != "palette"]
    cat = Counter(bool(tx.of(n)) for n in items)
    # duplicates: same name + palette across sources, and the same picture sha
    key = Counter((b.get("name") or "").strip().lower() + "|" + h(b.get("roles")) for b in boards if b.get("roles") and (b.get("code") in shown or source_of(b) != "inspirational"))
    shas = Counter()
    sizes = Counter()
    async for r in db.lib1_board_results.find({}, {"_id": 0, "asset_id": 1}):
        a = await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "sha256": 1, "width": 1, "height": 1})
        if a:
            shas[a.get("sha256")] += 1
            w = min(a.get("width") or 0, a.get("height") or 0)
            sizes["<800" if w < 800 else "800–1599" if w < 1600 else "≥1600"] += 1
    # Q-2015: % of shown products (listed + seen) with a real picture, on the boards the Inspirational tab shows
    real = tot = seen_n = 0
    for code in sorted(shown):
        d = await lib1.board_items(code, None)
        tot += len(d["items"]) + len(d["seen_products"])
        seen_n += len(d["seen_products"])
        real += sum(1 for i in d["items"] if i["thumb"]["how"] != "name tile") + len(d["seen_products"])
    rep = {"boards_by_source": dict(src), "boards_shown_by_source": dict(live), "inspirational_shown": len(shown),
           "items_listed": len(items), "items_per_board": {"min": min(per), "median": sorted(per)[len(per) // 2], "max": max(per)},
           "items_with_taxonomy_category": f"{cat[True]}/{len(items)} ({100 * cat[True] // max(1, len(items))}%)",
           "duplicate_name_palette": sum(v - 1 for v in key.values() if v > 1), "duplicate_picture_sha": sum(v - 1 for v in shas.values() if v > 1),
           "board_picture_short_side": dict(sizes),
           "shown_products_on_inspirational": tot, "of_which_seen": seen_n, "with_real_picture": real, "real_picture_pct": round(100 * real / max(1, tot), 1)}
    json.dump(rep, open(f"{OUT}/audit.json", "w"), indent=1)
    snap = {"hearts": {r["id"]: h(r) async for r in db.card1_selections.find({}, {"_id": 0})},
            "sels": {p["id"]: h(p.get("sels")) async for p in db.projects.find({"kind": "family"}, {"_id": 0, "id": 1, "sels": 1})},
            "versions": {v["id"]: v.get("pdf_sha256") async for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})},
            "board_files": {r["asset_id"]: (await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "sha256": 1}) or {}).get("sha256")
                            async for r in db.lib1_board_results.find({}, {"_id": 0, "asset_id": 1})}}
    import woa_snap
    snap["woa"] = await woa_snap.cards(db)  # title / category / rooms / image / aisle per card → a diff names the field
    json.dump(snap, open(f"{OUT}/snap_p1.json", "w"))
    print(json.dumps(rep, ensure_ascii=False), {k: len(v) for k, v in snap.items()})


if __name__ == "__main__":
    asyncio.run(main())
