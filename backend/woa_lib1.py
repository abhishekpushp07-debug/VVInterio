"""LIB1-W: the LIB1 result served through the one World of Aesthetics. Filed library products and board crops become WoA items
(key crop:<sha> / lib:<sha>). They join their existing aisle when one corresponds, otherwise they form a new aisle (≥6 cards). Lighting forms
one "Lights" aisle. Owner switch 'woa_lib1' (default ON) turns them all off at once. Item-shaped docs live in db.woa_lib1."""
import time

from fastapi import APIRouter, Depends
from pydantic import BaseModel

import taxonomy as tx
from core import db, now_iso, owner_only

router = APIRouter(prefix="/api", tags=["LIB1-W"])
owner = owner_only("Only the owner can switch LIB1 in World of Aesthetics")
PUBLIC_RIGHTS = ["Own photo", "CC0", "Licensed"]
THEMES = ("minimal", "modern", "royal")
# taxonomy category → the existing WoA aisle (items.family) it joins; anything else becomes its own new aisle
JOIN = {"coffee_table": "coffee", "dining_table": "dining", "sofa": "sofas", "bed": "bframe", "bench": "benches", "chair": "chair", "bedside_table": "bedside",
        "tv_unit": "media", "false_ceiling": "falseceiling", "ottoman": "ottoman", "cushions": "pillows", "study_table": "desk", "kitchen_cabinets": "kitchenrun",
        "dresser": "dresser", "puja_unit": "mandir", "shoe_rack": "shoe", "wardrobe": "wardrobes", "vanity": "bathvanity", "bar_unit": "trolley",
        "bedding": "sheetsduvets", "throws": "blanketthrows"}
LIGHTS = {k for k in tx.T if tx.group(k) == "Lighting"}
MIN_NEW = 6
_mem = {"at": 0, "docs": None, "on": None}


def is_lib(key):
    return str(key or "").startswith(("crop:", "lib:"))


async def on():
    if _mem["on"] is None or time.time() - _mem["at"] > 30:
        s = await db.app_settings.find_one({"id": "woa_lib1"}, {"_id": 0, "on": 1})
        _mem["on"], _mem["at"] = (s or {}).get("on", True), time.time()
    return _mem["on"]


async def docs():
    """All LIB1 WoA docs (best first inside each aisle); [] when the Owner switch is off. Cached in memory."""
    if not await on():
        return []
    if _mem["docs"] is None:
        _mem["docs"] = [d async for d in db.woa_lib1.find({}, {"_id": 0}).sort([("family", 1), ("rank", 1)])]
    return _mem["docs"]


def forget():
    _mem.update(docs=None, on=None, at=0)
    import pre4
    pre4._cache.clear()


async def by_keys(keys, proj=None):
    ks = [k for k in keys if is_lib(k)]
    if not ks:
        return {}
    return {d["key"]: d async for d in db.woa_lib1.find({"key": {"$in": ks}}, proj or {"_id": 0})}


def family_of(tax):
    if tax in JOIN:
        return JOIN[tax], None
    if tax in LIGHTS:
        return "lib1:lights", "Lights"
    return f"lib1:{tax}", tx.label(tax)


async def build():
    """Rebuild db.woa_lib1 from the LIB1 taxonomy aisles (they already exclude hidden kinds, dupes, low_res, gate-rejected, tiny / blurry)."""
    from pre4 import same_room
    names = {x["_id"]: x["name"] async for x in db.items.aggregate([{"$group": {"_id": "$family", "name": {"$first": "$family_name"}}}])}
    hero = {i["hero_asset"] async for i in db.items.find({"hero_asset": {"$nin": [None, ""]}}, {"_id": 0, "hero_asset": 1})}
    item_sha = {a.get("sha256") async for a in db.assets.find({"id": {"$in": list(hero)}}, {"_id": 0, "sha256": 1})} - {None}
    areas = [a async for a in db.area_types.find({}, {"_id": 0, "code": 1, "name": 1})]
    out, n_by_fam = [], {}
    async for a in db.lib1_aisles.find({}, {"_id": 0, "key": 1, "members": 1}):
        rows = {r["id"]: r async for r in db.lib1_inventory.find({"id": {"$in": a["members"]}}, {"_id": 0, "clip": 0, "meta": 0})}
        for rank, mid in enumerate(a["members"]):
            r = rows.get(mid)
            if not r or r["id"] in item_sha or "Interior Library" in (r.get("sources") or []) or r.get("kind") != "product":
                continue  # already a WoA item (same picture) → the existing card stays, no duplicate
            d = doc_of(r, names, areas, rank, same_room)
            fam = d["family"]
            out.append(d)
            n_by_fam[fam] = n_by_fam.get(fam, 0) + 1
    out = [d for d in out if not d["new_aisle"] or n_by_fam[d["family"]] >= MIN_NEW]
    await crop_provenance(out)
    await public_flags(out)
    await db.woa_lib1.delete_many({})
    await db.woa_lib1_waiting.delete_many({"key": {"$in": [d["key"] for d in out]}})
    if out:
        await db.woa_lib1.insert_many([dict(d) for d in out])
    await db.woa_lib1.create_index("key", unique=True)
    await db.woa_lib1.create_index([("family", 1), ("rank", 1)])
    forget()
    await upsert([r["id"] async for r in db.lib1_inventory.find({"sources": "Meeting upload"}, {"_id": 0, "id": 1})])  # DRM1: meeting uploads stay in their aisles
    fams = {d["family"] for d in out}
    return {"docs": len(out), "crops": sum(d["source"] == "Board crop" for d in out), "joined_aisles": len([f for f in fams if not f.startswith("lib1:")]),
            "new_aisles": sorted(f for f in fams if f.startswith("lib1:")), "at": now_iso()}


def doc_of(r, names, areas, rank, same_room):
    """One LIB1 inventory row → its WoA item doc (key crop:<sha> / lib:<sha>)."""
    fam, label = family_of(r["category"])
    crop = "Board crop v2" in (r.get("sources") or [])
    meet = "Meeting upload" in (r.get("sources") or [])  # DRM1: the staff's caption + tags travel with the card
    pal = [p.get("name") for p in (r.get("palette") or []) if p.get("name")]
    rooms = r.get("rooms") or tx.rooms(r["category"])[:2]
    st = str(r.get("style") or "").split("-")[0]
    return {"key": f"{'crop' if crop else 'lib'}:{r['id']}", "inv_id": r["id"], "tax": r["category"], "family": fam,
                "family_name": names.get(fam) or label, "new_aisle": fam.startswith("lib1:"), "title": r.get("title") or tx.label(r["category"]),
                "hero_asset": (r.get("assets") or [None])[0], "images": [{"asset_id": (r.get("assets") or [None])[0], "w": r.get("w"), "h": r.get("h")}],
                "approved_themes": [st] if st in THEMES else [], "status": "live", "rooms": rooms,
                "areas": [x["code"] for x in areas if any(same_room(x["name"], rm) for rm in rooms)],
                "finish": " ".join(pal + (r.get("material") or [])).lower(), "palette": r.get("palette") or [], "material": r.get("material") or [],
                "tags": list(dict.fromkeys((r.get("tags") or []) + (r.get("drm_tags") or []))), "credit": r.get("credit"),
                "source": "Board crop" if crop else "Meeting upload" if meet else "Library", "rank": rank,
                "search_text": " ".join([r.get("title") or "", tx.label(r["category"]), " ".join((r.get("tags") or []) + (r.get("drm_tags") or [])), r.get("credit") or ""]).lower(),
                **({"drm1": list((r.get("drm1") or {}).values())[:5]} if meet else {})}


async def upsert(inv_ids):
    """LIB1-LIVE: add / refresh just these rows in WoA (no full rebuild). New aisles still need ≥6 cards before they show."""
    from pre4 import same_room
    names = {x["_id"]: x["name"] async for x in db.items.aggregate([{"$group": {"_id": "$family", "name": {"$first": "$family_name"}}}])}
    areas = [a async for a in db.area_types.find({}, {"_id": 0, "code": 1, "name": 1})]
    out = []
    async for r in db.lib1_inventory.find({"id": {"$in": list(inv_ids)}, "kind": "product", "filed": True, "category": {"$nin": [None, ""]}, "low_res": {"$ne": True}, "hidden": {"$ne": True},
                                           "dup_of": {"$exists": False}, "gate_rejected": {"$ne": True}}, {"_id": 0, "clip": 0, "meta": 0}):
        out.append(doc_of(r, names, areas, 10_000 + await db.woa_lib1.count_documents({}), same_room))
    if out:
        await crop_provenance(out)
        await public_flags(out)
        for d in out:  # a brand-new aisle stays hidden ("waiting for 6") until its category has MIN_NEW cards
            coll = db.woa_lib1
            if d["new_aisle"] and await db.woa_lib1.count_documents({"family": d["family"]}) == 0:
                coll = db.woa_lib1_waiting
            await coll.update_one({"key": d["key"]}, {"$set": d}, upsert=True)
        for fam in {d["family"] for d in out if d["new_aisle"]}:
            if await db.woa_lib1_waiting.count_documents({"family": fam}) >= MIN_NEW:
                async for w in db.woa_lib1_waiting.find({"family": fam}, {"_id": 0}):
                    await db.woa_lib1.update_one({"key": w["key"]}, {"$set": w}, upsert=True)
                await db.woa_lib1_waiting.delete_many({"family": fam})
        forget()
    return len(out)


async def waiting():
    """Studio → Image library: cards held back because their new aisle has fewer than 6 yet."""
    return {x["_id"]: x["n"] async for x in db.woa_lib1_waiting.aggregate([{"$group": {"_id": "$family_name", "n": {"$sum": 1}}}])}


async def crop_provenance(out):
    crops = [d for d in out if d["source"] == "Board crop"]
    got = {c["asset_id"]: c async for c in db.lib1_crops2.find({"asset_id": {"$in": [d["hero_asset"] for d in crops]}}, {"_id": 0, "asset_id": 1, "sources": 1})}
    for d in crops:
        src = (got.get(d["hero_asset"]) or {}).get("sources") or []
        names = list(dict.fromkeys(s.get("board_name") or s.get("board") for s in src))
        d["boards"] = list(dict.fromkeys(s.get("board") for s in src))
        d["board_assets"] = list(dict.fromkeys(s.get("board_asset") for s in src))
        d["credit"] = "From the " + " · ".join(n for n in names if n) + " vibe" + ("s" if len(names) > 1 else "") if names else d.get("credit")
        first = next((n for n in names if n), "")
        short = first if len(first) <= 18 else first[:17].rstrip() + "…"
        d["chip"] = f"From the {short} vibe" + (f" +{len(names) - 1}" if len(names) > 1 else "") if first else None  # meeting card label, fits the chip
        d["search_text"] += " " + " ".join(d["boards"]).lower()


async def public_flags(out):
    """public_safe: library → its own picture Public with rights; crop → every source board picture Public with rights (most restrictive wins)."""
    ids = {d["hero_asset"] for d in out if d["source"] in ("Library", "Meeting upload")} | {b for d in out for b in d.get("board_assets") or []}
    ok = {a["id"] async for a in db.assets.find({"id": {"$in": list(ids - {None})}, "audience": "Public", "rights": {"$in": PUBLIC_RIGHTS}}, {"_id": 0, "id": 1})}
    for d in out:
        src = d.get("board_assets") if d["source"] == "Board crop" else [d["hero_asset"]]
        d["public_safe"] = bool(src) and all(s in ok for s in src)


class SwitchIn(BaseModel):
    on: bool


@router.get("/woa/lib1-switch", summary="LIB1-W: is LIB1 shown in World of Aesthetics (Owner switch woa_lib1, default ON) + what it adds")
async def get_switch(user=Depends(owner)):
    fams = {}
    async for d in db.woa_lib1.find({}, {"_id": 0, "family": 1, "source": 1}):
        fams.setdefault(d["family"], 0)
        fams[d["family"]] += 1
    return {"on": await on(), "docs": sum(fams.values()), "crops": await db.woa_lib1.count_documents({"source": "Board crop"}),
            "new_aisles": sorted(f for f in fams if f.startswith("lib1:")), "joined_aisles": sorted(f for f in fams if not f.startswith("lib1:"))}


@router.put("/woa/lib1-switch", summary="LIB1-W: Owner turns LIB1 in World of Aesthetics on / off (off = exactly the old aisles, instantly)")
async def set_switch(b: SwitchIn, user=Depends(owner)):
    await db.app_settings.update_one({"id": "woa_lib1"}, {"$set": {"id": "woa_lib1", "on": b.on, "by": user["name"], "at": now_iso()}}, upsert=True)
    forget()
    return await get_switch(user)


@router.post("/woa/lib1-rebuild", summary="LIB1-W: Owner rebuilds the LIB1 WoA items from the current LIB1 aisles (free)")
async def rebuild(user=Depends(owner)):
    return await build()
