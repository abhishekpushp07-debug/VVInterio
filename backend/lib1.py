"""LIB1 — the image inventory: one row per stored image (sha256) across all libraries, with kind, taxonomy category, rooms, style, palette,
material, tags, confidence and method. Pass 1 (metadata, this file) reads titles, captions, aisles, HJ2 tags and board item lists; pass 2–3
(palette + local CLIP) run in the preview curation venv (curation_env/lib1_clip.py) and only write stored tags. Production reads stored tags."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from pymongo import UpdateOne

import taxonomy as tx
from core import AppError, db, now_iso
from routes_studio import roles_only
from families import front

router = APIRouter(prefix="/api/lib1", tags=["lib1"])
filer = roles_only(["Owner", "Designer"], "Only the owner or a designer can file library images")
ACCEPT = 0.6
KINDS = ["product", "room_scene", "board", "swatch", "plan", "other"]
ROOMS = {"living": "Living", "bedroom": "Bedroom", "master": "Master bedroom", "kids": "Kids room", "dining": "Dining", "kitchen": "Kitchen",
         "bath": "Bathroom", "balcony": "Balcony", "study": "Study", "puja": "Puja", "foyer": "Foyer", "ceiling": None}


def room_name(r):
    r = (r or "").lower()
    return next((v for k, v in ROOMS.items() if k in r), (r or "").capitalize() or None)


def hint(source, ref, title, kind, category=None, conf=0.0, rooms=(), style=None, tags=(), credit=None, material=()):
    return {"source": source, "ref": ref, "title": (title or "")[:140], "kind": kind, "category": category, "conf": conf, "rooms": [x for x in rooms if x],
            "style": style, "tags": [t for t in tags if t][:20], "credit": credit, "material": list(material)[:6]}


def cat_hint(text, explicit=None):
    """(category, confidence): an explicit aisle / category name is strong; a title alone is weaker."""
    c = tx.of(explicit) if explicit else None
    if c:
        return c, 0.9
    c = tx.of(text)
    return (c, 0.7) if c else (None, 0.0)


async def owner_hints():
    """asset id → [hints] from every owner of images."""
    H = {}
    add = lambda aid, h: aid and H.setdefault(aid, []).append(h)  # noqa: E731
    async for i in db.items.find({}, {"_id": 0, "key": 1, "title": 1, "family_name": 1, "images.asset_id": 1, "rooms": 1, "status": 1}):
        c, cf = cat_hint(i.get("title"), i.get("family_name"))
        for im in i.get("images") or []:
            add(im.get("asset_id"), hint("Interior Library", i["key"], i.get("title"), "product", c, cf, [room_name(r) for r in i.get("rooms") or []]))
    async for p in db.pictures.find({"asset_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "asset_id": 1, "title": 1, "room_class": 1, "room_conf": 1, "not_room": 1,
                                                                        "style": 1, "tags": 1, "materials": 1, "credit": 1, "status": 1}):
        scene = (p.get("not_room") or 0) < 0.5
        c, cf = (None, round(1 - (p.get("not_room") or 0), 3)) if scene else cat_hint(p.get("title"))  # a scene's kind is what's filed; its room may stay uncertain
        add(p["asset_id"], hint("Inspiration pool", p["id"], p.get("title"), "room_scene" if scene else "product", c, cf, [room_name(p.get("room_class"))],
                                p.get("style"), p.get("tags") or [], (p.get("credit") or {}).get("name"), p.get("materials") or []))
    async for b in db.boards.find({}, {"_id": 0, "code": 1, "name": 1, "style": 1, "images": 1, "hero_room": 1}):
        st = b.get("style") or b.get("name")
        for im in b.get("images") or []:
            k = im.get("kind")
            if k == "product":
                c, cf = cat_hint(im.get("label"))
                add(im.get("asset_id"), hint("Board", b["code"], im.get("label"), "product", c, max(cf, 0.75) if c else 0.0, [room_name(b.get("hero_room"))], st,
                                             credit=im.get("credit")))
            elif k in ("tile", "flatlay"):
                add(im.get("asset_id"), hint("Board", b["code"], im.get("caption") or "Material", "swatch", None, 0.9, style=st, material=[im.get("caption")] if im.get("caption") else []))
            elif k == "room":
                add(im.get("asset_id"), hint("Board", b["code"], im.get("caption"), "room_scene", None, 0.9, [room_name(im.get("caption"))], st))
    async for j in db.hj_items.find({"asset_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "asset_id": 1, "category": 1, "jewel_title": 1, "title": 1, "tag_raw": 1, "credit": 1, "status": 1}):
        c, cf = cat_hint(j.get("jewel_title") or j.get("title"), (j.get("category") or "").replace("_", " "))
        tr = j.get("tag_raw") or {}
        add(j["asset_id"], hint("Home Jewels", j["id"], j.get("jewel_title") or j.get("title"), "product", c, cf, tr.get("room") or [], tr.get("style"),
                                (j.get("title") or "").split(", ")[:12], (j.get("credit") or {}).get("name"), tr.get("material") or []))
    cats = {c["id"]: c.get("name") for c in await db.spec_categories.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if "spec_categories" in await db.list_collection_names() else {}
    async for s in db.spec_items.find({"asset_id": {"$nin": [None, ""]}, "archived": {"$ne": True}}, {"_id": 0, "id": 1, "asset_id": 1, "name": 1, "caption": 1, "category_id": 1}):
        c, cf = cat_hint(s.get("caption") or s.get("name"), cats.get(s.get("category_id")) or (s.get("category_id") or "").replace("tg-cat-", ""))
        add(s["asset_id"], hint("PDF products", s["id"], s.get("caption") or s.get("name"), "product", c, cf))
    return H


OWN_SOURCES = {"pat1", "mb23-material", "ceiling", "plans", "mod1", "poster", "vibe1", "mb23-cutout", "editorial", "concept", "gal1", "wholeflat", "fm1", "freepack",
               "pictures/vv", "pictures/vault", "pictures/ai", "pictures/pixabay", "pictures/wikimedia", "pictures/openverse", "hj", "custom_items"}


def asset_hint(a):
    """What the asset itself says (its source and meta) when no owner does. Company sources count as owned; test residue (prod1 / upload
    orphans) is inventoried but kept out of coverage."""
    src, meta = a.get("source") or "", a.get("meta") or {}
    if src in ("pat1", "mb23-material"):
        return hint("Materials", a["id"], meta.get("label") or "Pattern", "swatch", None, 0.8)
    if src == "ceiling":
        return hint("Ceilings", a["id"], "False ceiling", "product", "false_ceiling", 0.8)
    if src in ("plans", "mod1") and (meta.get("plan") or "plan" in (meta.get("label") or "").lower()):
        return hint("Plans", a["id"], meta.get("label") or "Plan", "plan", None, 0.9)
    if src == "poster" or meta.get("poster"):
        return hint("Posters", (meta.get("poster") or {}).get("board"), "Board poster", "board", None, 0.95)
    if src == "vibe1" or meta.get("vibe_board"):
        return hint("Vibe boards", meta.get("vibe_board"), meta.get("label") or "Vibe board", "board", None, 0.95)
    if src == "mb23-cutout":
        c, cf = cat_hint((meta.get("mb23") or {}).get("item", "").split(":")[0])
        return hint("Board cutouts", (meta.get("mb23") or {}).get("item"), "Cut-out", "product", c, cf)
    if src in ("editorial", "concept", "gal1", "wholeflat"):
        return hint({"gal1": "Gallery", "wholeflat": "Flat renders"}.get(src, "Concepts"), a["id"], meta.get("label") or meta.get("caption"), "room_scene" if src != "wholeflat" else None, None, 0.5)
    t = meta.get("title") or meta.get("label") or meta.get("file") or meta.get("filename") or ""
    c, cf = cat_hint(t)
    return hint(src or "Other", a["id"], t, "product" if c else None, c, min(cf, 0.5))


def merge(hs):
    """Best-confidence kind and category win; rooms, tags, materials and sources are unioned."""
    best = max(hs, key=lambda h: (h["kind"] is not None, h["conf"] if h["kind"] != "product" or h["category"] else h["conf"] / 2))
    out = {"kind": best["kind"], "category": best["category"], "conf": best["conf"], "method": "metadata"}
    if out["kind"] == "product" and not out["category"]:
        c = next((h for h in sorted(hs, key=lambda h: -h["conf"]) if h["category"]), None)
        if c:
            out.update(category=c["category"], conf=c["conf"])
    out["rooms"] = sorted({r for h in hs for r in h["rooms"]})[:6] or (tx.rooms(out["category"])[:3] if out["category"] else [])
    out["style"] = next((h["style"] for h in hs if h["style"]), None)
    out["tags"] = sorted({t for h in hs for t in h["tags"]})[:24]
    out["material"] = sorted({m for h in hs for m in h["material"]})[:6]
    out["title"] = next((h["title"] for h in sorted(hs, key=lambda h: -h["conf"]) if h["title"]), "")
    out["credit"] = next((h["credit"] for h in hs if h["credit"]), None)
    return out


def filed(r):
    return bool(r.get("kind")) and (r["kind"] != "product" or bool(r.get("category"))) and (r.get("conf") or 0) >= ACCEPT


async def build():
    """Pass 1 — metadata. Upserts one row per sha256; never touches rows a person set (method staff) or the CLIP/AI fields."""
    H = await owner_hints()
    rows = {}
    async for a in db.assets.find({"sha256": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "sha256": 1, "source": 1, "meta": 1, "width": 1, "height": 1, "variants": 1, "mime": 1}):
        r = rows.setdefault(a["sha256"], {"assets": [], "hints": [], "w": a.get("width"), "h": a.get("height"), "path": None, "owned": False})
        r["assets"].append(a["id"])
        v = a.get("variants") or {}
        r["path"] = r["path"] or (v.get("card") or v.get("large") or v.get("original") or {}).get("path")
        if a["id"] in H:
            r["hints"] += H[a["id"]]
            r["owned"] = True
        else:
            r["hints"].append(asset_hint(a))
            r["owned"] = r["owned"] or (a.get("source") or "") in OWN_SOURCES
    ops, at = [], now_iso()
    for sha, r in rows.items():
        m = merge(r["hints"])
        doc = {"assets": r["assets"][:50], "n_assets": len(r["assets"]), "sources": sorted({h["source"] for h in r["hints"]}),
               "refs": [{"source": h["source"], "ref": h["ref"]} for h in r["hints"] if h["ref"]][:30], "w": r["w"], "h": r["h"], "path": r["path"],
               "owned": r["owned"], "meta": m, "meta_at": at}
        ops.append(UpdateOne({"id": sha}, {"$set": doc, "$setOnInsert": {"id": sha, "created_at": at}}, upsert=True))
        if len(ops) >= 500:
            await db.lib1_inventory.bulk_write(ops, ordered=False)
            ops = []
    if ops:
        await db.lib1_inventory.bulk_write(ops, ordered=False)
    await refresh_tags()
    return len(rows)


async def refresh_tags():
    """The row's current tags = staff > AI > CLIP (when accepted) > metadata. Written as top-level fields for search."""
    ops = []
    async for r in db.lib1_inventory.find({}, {"_id": 0, "id": 1, "meta": 1, "clip": 1, "ai": 1, "staff": 1}):
        cur = current(r)
        ops.append(UpdateOne({"id": r["id"]}, {"$set": {**cur, "filed": filed(cur)}}))
        if len(ops) >= 1000:
            await db.lib1_inventory.bulk_write(ops, ordered=False)
            ops = []
    if ops:
        await db.lib1_inventory.bulk_write(ops, ordered=False)


def current(r):
    m = dict(r.get("meta") or {})
    c = r.get("clip") or {}
    if c:
        agree = c.get("category") and c.get("category") == m.get("category")
        kind_ok = c.get("kind") and (c.get("kind_p") or 0) >= 0.75
        if not filed(m):  # CLIP decides only where the metadata could not: ≥ 0.6 when it agrees, ≥ 0.75 on its own
            if kind_ok and (not m.get("kind") or m["kind"] == c["kind"]):
                m["kind"] = c["kind"]
            if m.get("kind") == "product":
                p = c.get("category_p") or 0
                if (agree and p >= 0.6) or p >= 0.75:
                    m.update(category=c["category"], conf=round(max(p, m.get("conf") or 0), 3), method="clip")
                elif m.get("kind") == c.get("kind") and not m.get("category"):
                    m.update(conf=round(min(p, 0.59), 3), category=c.get("category"), method="clip")
            elif m.get("kind") and kind_ok:
                m.update(conf=round(max(c["kind_p"], m.get("conf") or 0), 3), method="clip")
        if not m.get("rooms") and c.get("rooms"):
            m["rooms"] = c["rooms"]
        if not m.get("style") and c.get("style"):
            m["style"] = c["style"]
        m["material"] = m.get("material") or c.get("material") or []
    for k in ("ai", "staff"):
        if r.get(k):
            m.update({x: v for x, v in r[k].items() if v not in (None, "", [])}, method=k)
    m["palette"] = (r.get("clip") or {}).get("palette") or m.get("palette") or []
    return {"kind": m.get("kind"), "category": m.get("category"), "conf": m.get("conf") or 0, "method": m.get("method"), "rooms": m.get("rooms") or [],
            "style": m.get("style"), "tags": m.get("tags") or [], "material": m.get("material") or [], "palette": m["palette"], "title": m.get("title") or "",
            "credit": m.get("credit")}


@router.get("/coverage", summary="LIB1: 'N images · M filed · K need a look', per source")
async def coverage(user=Depends(front)):
    n = await db.lib1_inventory.count_documents({"owned": True})
    m = await db.lib1_inventory.count_documents({"owned": True, "filed": True})
    per = await db.lib1_inventory.aggregate([{"$match": {"owned": True}}, {"$unwind": "$sources"},
                                             {"$group": {"_id": "$sources", "n": {"$sum": 1}, "filed": {"$sum": {"$cond": ["$filed", 1, 0]}}}}, {"$sort": {"n": -1}}]).to_list(50)
    loose = await db.lib1_inventory.count_documents({"owned": False})
    return {"images": n, "filed": m, "need_a_look": n - m, "pct": round(100 * m / max(n, 1), 1), "line": f"{n:,} images · {m:,} filed · {n - m:,} need a look",
            "sources": [{"source": x["_id"], "images": x["n"], "filed": x["filed"]} for x in per], "unreferenced": loose,
            "kinds": {k: await db.lib1_inventory.count_documents({"owned": True, "kind": k}) for k in KINDS}}


@router.get("/taxonomy", summary="LIB1: the one product taxonomy (groups → categories) and its room-fit table (category → room kinds), for VB1")
async def taxonomy_tree(user=Depends(front)):
    return {"groups": tx.tree(), "room_fit": {k: tx.rooms(k) for k in tx.T}}


@router.get("/boards/{code}/items", summary="LIB1 for VB1 / SEL1: a board's items (furniture, lighting, decor) with taxonomy category, room fit and a thumbnail "
            "(override → precise library match → the board's own product picture → CLIP match → name tile). The board itself is never changed")
async def board_items(code: str, user=Depends(front)):
    import roomplan
    b = await db.boards.find_one({"code": code}, {"_id": 0, "code": 1, "name": 1, "furniture": 1, "lighting": 1, "decor": 1})
    if not b:
        raise AppError(404, "No such board")
    out = []
    for part in ("furniture", "lighting", "decor"):
        names = b.get(part) or []
        got = await roomplan.board_pictures(code, names) if names else {}
        for n in names:
            c, g = tx.of(n), got.get(n) or {}
            out.append({"name": n, "part": part, "category": c, "category_label": tx.label(c) if c else None, "group": tx.group(c) if c else None,
                        "rooms": tx.rooms(c) if c else [], "thumb": {"asset_id": g.get("asset_id"), "how": g.get("how") or "name tile", "title": g.get("title")}})
    return {"board": code, "name": b.get("name"), "items": out}


def _row(r):
    return {"id": r["id"], "asset_id": (r.get("assets") or [None])[0], "kind": r.get("kind"), "category": r.get("category"), "category_label": tx.label(r["category"]) if r.get("category") else None,
            "conf": r.get("conf"), "method": r.get("method"), "rooms": r.get("rooms"), "style": r.get("style"), "material": r.get("material"), "tags": (r.get("tags") or [])[:8],
            "palette": [p.get("hex") for p in r.get("palette") or []][:5], "title": r.get("title"), "sources": r.get("sources"), "credit": r.get("credit"), "w": r.get("w"), "h": r.get("h")}


@router.get("/search", summary="LIB1 library search across all sources: category, room, style, colour (hex family), material, tags / words")
async def search(category: str = "", room: str = "", style: str = "", colour: str = "", material: str = "", q: str = "", kind: str = "",
                 limit: int = Query(60, le=200), user=Depends(front)):
    f = {"owned": True}
    if category:
        f["category"] = tx.of(category) or category
    if kind:
        f["kind"] = kind
    if room:
        f["rooms"] = {"$regex": f"^{room_name(room) or room}", "$options": "i"}
    if style:
        f["style"] = {"$regex": style, "$options": "i"}
    if material:
        f["material"] = {"$regex": material, "$options": "i"}
    if colour:
        f["palette.name"] = {"$regex": colour, "$options": "i"}
    for w in tx.words(q):
        f.setdefault("$and", []).append({"$or": [{"title": {"$regex": w, "$options": "i"}}, {"tags": {"$regex": w, "$options": "i"}}, {"material": {"$regex": w, "$options": "i"}}]})
    rows = await db.lib1_inventory.find(f, {"_id": 0, "meta": 0, "clip": 0}).sort([("filed", -1), ("conf", -1)]).limit(limit).to_list(limit)
    return {"items": [_row(r) for r in rows], "n": len(rows)}


@router.get("/need-a-look", summary="LIB1: owned images still below 0.6 (or a product without a category) — one-tap category chips")
async def need_a_look(kind: str = "", limit: int = Query(48, le=200), user=Depends(front)):
    f = {"owned": True, "filed": False, **({"kind": kind} if kind else {})}
    rows = await db.lib1_inventory.find(f, {"_id": 0, "meta": 0, "clip": 0}).sort("id", 1).limit(limit).to_list(limit)
    return {"items": [_row(r) for r in rows], "total": await db.lib1_inventory.count_documents(f)}


class SetIn(BaseModel):
    ids: list[str] = Field(..., min_length=1, max_length=200)
    kind: str | None = Field(None, description="product · room_scene · board · swatch · plan · other")
    category: str | None = None


@router.post("/set", summary="LIB1: staff file images (one tap or bulk) — method staff, audited, Undo via /undo")
async def set_tags(b: SetIn, user=Depends(filer)):
    if b.kind and b.kind not in KINDS:
        raise AppError(400, "Unknown kind")
    if b.category and b.category not in tx.T:
        raise AppError(400, "Unknown category")
    if not b.kind and not b.category:
        raise AppError(400, "Choose a kind or a category")
    rows = await db.lib1_inventory.find({"id": {"$in": b.ids}}, {"_id": 0, "id": 1, "staff": 1, "meta": 1, "clip": 1, "ai": 1}).to_list(200)
    if len(rows) != len(set(b.ids)):
        raise AppError(404, "Some images aren't in the library")
    batch = now_iso()
    for r in rows:
        st = {**(r.get("staff") or {}), **({"kind": b.kind} if b.kind else {}), **({"category": b.category, "kind": b.kind or "product"} if b.category else {}), "conf": 1.0}
        cur = current({**r, "staff": st})
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"staff": st, **cur, "filed": filed(cur)}})
        await db.lib1_audit.insert_one({"batch": batch, "id": r["id"], "before": r.get("staff"), "after": st, "by": user["name"], "at": batch})
    return {"batch": batch, "n": len(rows)}


class UndoIn(BaseModel):
    batch: str


@router.post("/undo", summary="LIB1: undo one staff filing batch")
async def undo(b: UndoIn, user=Depends(filer)):
    n = 0
    async for a in db.lib1_audit.find({"batch": b.batch, "undone": {"$ne": True}}, {"_id": 0}):
        r = await db.lib1_inventory.find_one({"id": a["id"]}, {"_id": 0, "id": 1, "meta": 1, "clip": 1, "ai": 1})
        cur = current({**r, "staff": a.get("before")})
        await db.lib1_inventory.update_one({"id": a["id"]}, {"$set": {"staff": a.get("before"), **cur, "filed": filed(cur)}})
        n += 1
    await db.lib1_audit.update_many({"batch": b.batch}, {"$set": {"undone": True, "undone_by": user["name"], "undone_at": now_iso()}})
    return {"undone": n}
