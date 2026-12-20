"""LIB1 results bundle (REL3 transfer): what preview has read travels to live by SHA-256 / pHash, so live never pays to re-read it.
Export: inventory decisions (tags, category, kind, staff / ai / rule layers, palette), board results (flags, items, seen_products) keyed by the board
picture's sha, and crops by sb:// reference. Import is dry-run first; apply stages the bundle (lib1_bundle_*) and copies decisions onto rows that
already exist, recording every before-value so undo restores exactly. Functions take the database handle (tests use a throwaway DB)."""
import uuid

from core import db as main_db, now_iso

INV_F = ["kind", "category", "rooms", "style", "palette", "tags", "material", "title", "conf", "method", "staff", "ai", "rule", "filed", "phash"]
LAYERS = ["staff", "ai", "rule"]


def ham(a, b):
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except (TypeError, ValueError):
        return 99


async def export(db=main_db):
    shas = {}
    async for a in db.assets.find({}, {"_id": 0, "id": 1, "sha256": 1, "variants": 1}):
        shas[a["id"]] = a
    inv = [{"id": r["id"], "phash": (r.get("clip") or {}).get("phash"), **{k: r.get(k) for k in INV_F if k != "phash"}}
           async for r in db.lib1_inventory.find({"owned": True}, {"_id": 0, "meta": 0})]
    boards = []
    async for r in db.lib1_board_results.find({}, {"_id": 0}):
        a = shas.get(r["asset_id"]) or {}
        if a.get("sha256"):
            boards.append({"board": r["board"], "board_sha": a["sha256"], "source": r.get("source"), "flag": r.get("flag"), "items": r.get("items") or [],
                           "seen_products": r.get("seen_products") or [], "listed": r.get("listed")})
    crops = []
    async for c in db.lib1_crops2.find({}, {"_id": 0}):
        a = shas.get(c["asset_id"]) or {}
        if a.get("sha256"):
            crops.append({"sha": a["sha256"], "variants": {k: {"path": v.get("path"), "w": v.get("w"), "h": v.get("h")} for k, v in (a.get("variants") or {}).items()},
                          "phash": c.get("phash"), "category": c.get("category"), "rooms": c.get("rooms"), "low_res": c.get("low_res"), "conf": c.get("conf"),
                          "credit": c.get("credit"), "sources": [{**{k: s.get(k) for k in ("board", "board_name", "box", "item", "kind")},
                                                                  "board_sha": (shas.get(s.get("board_asset")) or {}).get("sha256")} for s in c.get("sources") or []]})
    return {"version": 1, "made_at": now_iso(), "inventory": inv, "boards": boards, "crops": crops}


async def import_(bundle, dry_run=True, db=main_db):
    """Dry run: what would change. Apply: stage everything + copy decision layers onto matching existing rows (exact sha), reversibly."""
    local = {r["id"]: r async for r in db.lib1_inventory.find({"id": {"$in": [r["id"] for r in bundle["inventory"]]}}, {"_id": 0, "id": 1, **{k: 1 for k in INV_F}})}
    upd = [r for r in bundle["inventory"] if r["id"] in local and not local[r["id"]].get("staff") and any(r.get(k) for k in LAYERS)
           and any(r.get(k) != local[r["id"]].get(k) for k in LAYERS)]
    plan = {"inventory": len(bundle["inventory"]), "match_existing": len(local), "decisions_to_copy": len(upd), "staged_for_later": len(bundle["inventory"]) - len(local),
            "boards": len(bundle["boards"]), "crops": len(bundle["crops"]), "dry_run": dry_run, "staff_rows_untouched": sum(1 for r in local.values() if r.get("staff"))}
    if dry_run:
        return plan
    batch = f"b-{uuid.uuid4().hex[:10]}"
    for coll, rows in (("lib1_bundle_inv", bundle["inventory"]), ("lib1_bundle_boards", bundle["boards"]), ("lib1_bundle_crops", bundle["crops"])):
        if rows:
            await db[coll].insert_many([{**r, "_batch": batch} for r in rows])
    import lib1
    for r in upd:
        before = {k: local[r["id"]].get(k) for k in LAYERS}
        await db.lib1_bundle_undo.insert_one({"batch": batch, "id": r["id"], "before": before})
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {k: r.get(k) for k in LAYERS if r.get(k)}})
    await _refresh(db, [r["id"] for r in upd], lib1)
    return {**plan, "batch": batch, "applied": len(upd)}


async def _refresh(db, ids, lib1):
    async for r in db.lib1_inventory.find({"id": {"$in": ids}}, {"_id": 0}):
        cur = lib1.current(r)
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {**cur, "filed": lib1.filed(cur)}})


async def undo(batch, db=main_db):
    import lib1
    n = 0
    async for u in db.lib1_bundle_undo.find({"batch": batch}, {"_id": 0}):
        await db.lib1_inventory.update_one({"id": u["id"]}, {"$set": {k: v for k, v in u["before"].items() if v is not None},
                                                             "$unset": {k: 1 for k, v in u["before"].items() if v is None}})
        n += 1
    ids = [u["id"] async for u in db.lib1_bundle_undo.find({"batch": batch}, {"_id": 0, "id": 1})]
    await _refresh(db, ids, lib1)
    for c in ("lib1_bundle_inv", "lib1_bundle_boards", "lib1_bundle_crops"):
        await db[c].delete_many({"_batch": batch})
    await db.lib1_bundle_undo.delete_many({"batch": batch})
    return {"batch": batch, "restored": n}


async def transfer(q, db=main_db):
    """Before any paid read: a staged bundle row with the same sha (or pHash ≤6 for images) → copy its result, no AI call."""
    import lib1
    import woa_lib1
    if q["kind"] == "image":
        r = await db.lib1_inventory.find_one({"id": q["inv_id"]}, {"_id": 0})
        if not r:
            return False
        b = await db.lib1_bundle_inv.find_one({"id": r["id"]}, {"_id": 0})
        ph = (r.get("clip") or {}).get("phash")
        if not b and ph:
            b = next((x async for x in db.lib1_bundle_inv.find({"phash": {"$nin": [None, ""]}}, {"_id": 0}) if ham(x["phash"], ph) <= 6), None)
        if not b or not any(b.get(k) for k in LAYERS):
            return False
        if not r.get("staff"):
            r.update({k: b[k] for k in LAYERS if b.get(k)})
            cur = lib1.current(r)
            await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {**{k: b[k] for k in LAYERS if b.get(k)}, **cur, "filed": lib1.filed(cur), "transferred": True}})
            await woa_lib1.upsert([r["id"]])
        return True
    a = await db.assets.find_one({"id": q["asset_id"]}, {"_id": 0, "sha256": 1})
    b = await db.lib1_bundle_boards.find_one({"board_sha": (a or {}).get("sha256")}, {"_id": 0})
    if not b:
        return False
    await db.lib1_board_results.update_one({"asset_id": q["asset_id"]}, {"$set": {"asset_id": q["asset_id"], "board": q["board"], "source": b.get("source"), "flag": b.get("flag"),
                                                                                 "items": b["items"], "seen_products": b["seen_products"], "listed": b.get("listed"),
                                                                                 "transferred": True, "at": now_iso()}}, upsert=True)
    ids = []
    async for c in db.lib1_bundle_crops.find({"sources.board_sha": b["board_sha"]}, {"_id": 0}):
        ids.append(await _crop_from_bundle(db, c, q))
    await woa_lib1.upsert([i for i in ids if i])
    return True


async def _crop_from_bundle(db, c, q):
    """The crop file stays where preview stored it (sb:// reference); live gets an asset + inventory row pointing at it."""
    import lib1
    if await db.lib1_inventory.find_one({"id": c["sha"]}, {"_id": 1}):
        return c["sha"]
    aid = str(uuid.uuid4())
    await db.assets.insert_one({"id": aid, "sha256": c["sha"], "source": "gal1", "variants": c["variants"], "meta": {"kind": "lib1_board_crop_v2", "board": q["board"], "bundle": True},
                                "created_at": now_iso()})
    src = [{**s, "board_asset": q["asset_id"] if s.get("board_sha") else None} for s in c["sources"]]
    await db.lib1_crops2.insert_one({"id": uuid.uuid4().hex[:12], "asset_id": aid, "phash": c.get("phash"), "category": c.get("category"), "rooms": c.get("rooms"),
                                     "low_res": c.get("low_res"), "conf": c.get("conf"), "sources": src, "keys": [f"{q['asset_id']}:{s['box']}" for s in src if s.get("box")],
                                     "credit": c.get("credit"), "transferred": True, "at": now_iso()})
    item = next((s.get("item") for s in c["sources"] if s.get("item")), None)
    meta = {"kind": "product", "category": c.get("category"), "conf": 0.9, "method": "board crop", "title": item or tx_label(c.get("category")), "rooms": c.get("rooms") or [],
            "tags": [], "material": [], "credit": c.get("credit")}
    cur = lib1.current({"meta": meta})
    path = (c["variants"].get("card") or c["variants"].get("large") or {}).get("path")
    await db.lib1_inventory.update_one({"id": c["sha"]}, {"$set": {"assets": [aid], "n_assets": 1, "sources": ["Board crop v2"], "path": path, "owned": True, "meta": meta,
                                                                   "low_res": bool(c.get("low_res")), **cur, "filed": lib1.filed(cur), "transferred": True},
                                                          "$setOnInsert": {"id": c["sha"], "created_at": now_iso()}}, upsert=True)
    return c["sha"]


def tx_label(cat):
    import taxonomy as tx
    return tx.label(cat) if cat else "Board detail"
