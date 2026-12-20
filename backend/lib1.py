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
KINDS = ["product", "room_scene", "board", "swatch", "plan", "technical", "off_topic", "other"]
HIDDEN = {"technical", "off_topic"}  # kept and filed, never on a customer surface or in a WoA aisle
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
    if explicit in ("Balcony Furniture", "Studio designs"):  # families that are not one category (see taxonomy.of_family)
        c = tx.of_family(explicit, text)
        return (c, 0.85) if c else (None, 0.0)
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


async def build(only=None):
    """Pass 1 — metadata. Upserts one row per sha256; never touches rows a person set (method staff) or the CLIP/AI fields.
    only: a set of sha256 (LIB1-LIVE: just the new pictures)."""
    H = await owner_hints()
    rows = {}
    crop_sha = set()
    async for a in db.assets.find({"sha256": {"$in": list(only)}} if only else {"sha256": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "sha256": 1, "source": 1, "meta": 1, "width": 1, "height": 1, "variants": 1, "mime": 1}):
        if str((a.get("meta") or {}).get("kind") or "").startswith("lib1_board_crop"):
            crop_sha.add(a["sha256"])  # board-crop rows are kept by the crop store (their title / category / provenance), never re-derived here
            continue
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
        if sha in crop_sha:
            continue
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
    return {"rows": len(rows), "diff": await refresh_tags("pass1-live" if only else "pass1")}  # meta changes only show after refresh; the diff covers the whole pass


async def refresh_tags(tag="refresh"):
    """The row's current tags = staff > AI > rule > CLIP (when accepted) > metadata. Written as top-level fields for search.
    Every run saves a before/after diff report in lib1/diffs/."""
    import lib1_snap
    before = await lib1_snap.atake(db.lib1_inventory)
    await _refresh()
    after = await lib1_snap.atake(db.lib1_inventory)
    ch = [i for i in before if after.get(i) != before[i]]
    return lib1_snap.report(tag, before, after, await lib1_snap.alayers_of(db.lib1_inventory, ch))


async def _refresh():
    ops = []
    async for r in db.lib1_inventory.find({}, {"_id": 0, "id": 1, "meta": 1, "clip": 1, "ai": 1, "staff": 1, "rule": 1, "palette": 1}):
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
    k2, p2 = c.get("kind2"), c.get("kind2_p") or 0
    if k2 in HIDDEN and p2 >= 0.6:  # technical drawings / spec sheets and off-topic pictures (not a home)
        m.update(kind=k2, conf=round(p2, 3), method="clip", category=None)
    elif m.get("method") == "metadata" and m.get("kind") == "product" and m.get("category") and c.get("cat_p"):
        top, pt = c.get("category"), c.get("category_p") or 0
        if top != m["category"] and pt - (c["cat_p"].get(m["category"]) or 0) >= 0.5:  # CLIP strongly disagrees with the old placement → Need a look
            m.update(conf=min(m.get("conf") or 0, 0.59), disagree={"clip": top, "p": pt})
    if "palette" in r and not r["palette"] and not c.get("emb") and not c.get("kind"):  # unreadable / blank picture → Need a look
        m.update(conf=min(m.get("conf") or 0, 0.59))
    if m.get("method") in ("metadata", "clip") and c.get("kind") and c["kind"] != m.get("kind") and (c.get("kind_p") or 0) >= 0.95 and p2 >= 0.95 and k2 == c["kind"]:
        m.update(conf=min(m.get("conf") or 0, 0.59), disagree={"clip_kind": c["kind"], "p": c["kind_p"]})  # e.g. a product shot placed as a room scene
    ceil_ok = c.get("category") in ("false_ceiling", "ceiling_light", "tiles", "panelling") or (c.get("category_p") or 0) < 0.6
    if k2 == "ceiling" and p2 >= 0.95 and ceil_ok and m.get("kind") in ("room_scene", "swatch", "other", None):  # ceiling pictures are False ceiling inspiration
        m.update(kind="room_scene", category="false_ceiling", conf=max(m.get("conf") or 0, round(p2, 3)))
    elif m.get("kind") == "room_scene" and c.get("category") == "false_ceiling" and (c.get("category_p") or 0) >= 0.6:
        m["category"] = "false_ceiling"
    for k in ("rule", "ai", "staff"):  # rule = an automatic free curation decision (near-duplicate of a hidden picture, CLIP re-file); staff > AI > rule
        if r.get(k):
            a, mc = r[k], (r.get("meta") or {}).get("category")
            if k == "ai" and mc and a.get("category") and a["category"] != mc and (a.get("conf") or 0) < 0.8:  # unsure AI vs the old aisle → Need a look, not a move
                m.update(conf=min(m.get("conf") or 0, 0.59), disagree={"ai": a["category"], "p": a.get("conf")})
                continue
            m.update({x: v for x, v in r[k].items() if v not in (None, "", []) and x not in ("why", "by")}, method=k)
            if k != "ai" and "category" in r[k] and r[k]["category"] is None:  # a hidden kind clears the aisle
                m["category"] = None
    m["palette"] = (r.get("clip") or {}).get("palette") or m.get("palette") or []
    return {"kind": m.get("kind"), "category": m.get("category"), "conf": m.get("conf") or 0, "method": m.get("method"), "rooms": m.get("rooms") or [],
            "style": m.get("style"), "tags": m.get("tags") or [], "material": m.get("material") or [], "palette": m["palette"], "title": m.get("title") or "",
            "credit": m.get("credit"), "disagree": m.get("disagree")}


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
    ress = [r async for r in db.lib1_board_results.find({"board": code}, {"_id": 0})]  # a board can have a poster and a vibe-board picture
    crops = {k: v for r in ress for k, v in (await _v2_crops(r)).items()}
    mine = {}
    for r in ress:
        for x in r.get("items") or []:
            if (k := f"{r['asset_id']}:{x['box']}") in crops and x.get("item"):
                mine.setdefault(x["item"], crops[k])
    out = []
    for part in ("furniture", "lighting", "decor"):
        names = b.get(part) or []
        got = await roomplan.board_pictures(code, names) if names else {}
        for n in names:
            c, g = tx.of(n), got.get(n) or {}
            if n in mine and g.get("how") != "picked by staff":  # the board's own reviewed crop (LIB1 v3) after a staff pick
                g = {"asset_id": mine[n]["asset_id"], "how": "board crop", "title": n, "crop": mine[n]}
            out.append({"name": n, "part": part, "category": c, "category_label": tx.label(c) if c else None, "group": tx.group(c) if c else None,
                        "rooms": tx.rooms(c) if c else [], "thumb": {"asset_id": g.get("asset_id"), "how": g.get("how") or "name tile", "title": g.get("title"),
                                                                     **({"key": g["crop"]["key"], "low_res": g["crop"]["low_res"]} if g.get("crop") else {})}})
    seen = []
    for res, x in [(r, x) for r in ress for x in r.get("seen_products") or []]:
        cr = crops.get(f"{res['asset_id']}:{x['box']}")
        if cr:
            seen.append({"key": cr["key"], "title": seen_name(cr, x["category"]), "category": x["category"], "category_label": tx.label(x["category"]),
                         "rooms": x.get("rooms") or tx.rooms(x["category"])[:2], "thumb": {"asset_id": cr["asset_id"], "how": "board crop", "low_res": cr["low_res"]},
                         "confidence": x.get("conf")})
    return {"board": code, "name": b.get("name"), "flag": ress[0]["flag"] if ress and all(r.get("flag") for r in ress) else None,  # flagged only when every picture of the board is
            "pictures": [{"asset_id": r["asset_id"], "source": r.get("source"), "flag": r.get("flag"), "items": len(r.get("items") or []), "seen_products": len(r.get("seen_products") or [])} for r in ress],
            "items": out, "seen_products": seen}


MAT_WORDS = ["boucle", "bouclé", "velvet", "linen", "leather", "rattan", "cane", "wicker", "jute", "wool", "cotton", "silk", "oak", "walnut", "teak", "mango",
             "sheesham", "wood", "marble", "travertine", "terrazzo", "stone", "brass", "copper", "bronze", "gold", "iron", "metal", "glass", "ceramic",
             "terracotta", "concrete", "lacquer"]


def seen_name(cr, category):
    """VB1: a seen product's free descriptive name from its own tags — main colour + material + category ('Taupe linen sofa'); the category alone
    when it has no tags. A material phrase that names another category ('jute rug' on a bed, 'stone tiles' on a table) is ignored."""
    lab = tx.label(category) if category else "Piece"
    t = (cr.get("title") or "").strip()
    if t and t.lower() not in (lab.lower(), "board detail", "board crop"):
        return t
    colour = next((p.get("name") for p in sorted(cr.get("palette") or [], key=lambda p: -(p.get("share") or 0)) if p.get("name")), None)
    mat = None
    for m in cr.get("material") or []:
        if tx.of(m) not in (None, category):
            continue
        mat = next((w for w in MAT_WORDS if w in m.lower()), None)
        if mat:
            break
    words = [w for w in (colour, mat) if w]
    if not words:
        return lab
    tail = lab if lab[:2].isupper() else lab[0].lower() + lab[1:]  # 'TV unit' keeps its capitals
    return " ".join([words[0].capitalize()] + [w.lower() for w in words[1:]] + [tail])


async def _v2_crops(res):
    """{'<board asset>:<box>': stored crop} for a board's current (gate-passing) LIB1 v3 crops — low_res allowed (thumbnails)."""
    if not res:
        return {}
    ks = [f"{res['asset_id']}:{x['box']}" for x in (res.get("items") or []) + (res.get("seen_products") or [])]
    c2 = [c async for c in db.lib1_crops2.find({"keys": {"$in": ks}}, {"_id": 0, "asset_id": 1, "keys": 1})]
    rows = {r["assets"][0]: r async for r in db.lib1_inventory.find({"assets": {"$in": [c["asset_id"] for c in c2]}, "gate_rejected": {"$ne": True}},
                                                                   {"_id": 0, "id": 1, "assets": 1, "title": 1, "low_res": 1, "palette": 1, "material": 1})}
    out = {}
    for c in c2:
        r = rows.get(c["asset_id"])
        for k in c["keys"]:
            if r and k in ks:
                out[k] = {"key": f"crop:{r['id']}", "asset_id": c["asset_id"], "title": r.get("title"), "low_res": bool(r.get("low_res")),
                          "palette": r.get("palette") or [], "material": r.get("material") or []}
    return out


def _row(r):
    return {"id": r["id"], "asset_id": (r.get("assets") or [None])[0], "kind": r.get("kind"), "category": r.get("category"), "category_label": tx.label(r["category"]) if r.get("category") else None,
            "conf": r.get("conf"), "method": r.get("method"), "rooms": r.get("rooms"), "style": r.get("style"), "material": r.get("material"), "tags": (r.get("tags") or [])[:8],
            "palette": [p.get("hex") for p in r.get("palette") or []][:5], "title": r.get("title"), "sources": r.get("sources"), "credit": r.get("credit"), "w": r.get("w"), "h": r.get("h")}


@router.get("/search", summary="LIB1 library search across all sources: category, room, style, colour (hex family), material, tags / words")
async def search(category: str = "", room: str = "", style: str = "", colour: str = "", material: str = "", q: str = "", kind: str = "",
                 limit: int = Query(60, le=200), user=Depends(front)):
    f = {"owned": True, "dup_of": {"$exists": False}, "gate_rejected": {"$ne": True}}  # collapsed / gate-rejected crops stay out of search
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
    rows = await db.lib1_inventory.find({"id": {"$in": b.ids}}, {"_id": 0, "id": 1, "staff": 1, "rule": 1, "meta": 1, "clip": 1, "ai": 1}).to_list(200)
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
        r = await db.lib1_inventory.find_one({"id": a["id"]}, {"_id": 0, "id": 1, "meta": 1, "clip": 1, "ai": 1, "rule": 1})
        cur = current({**r, "staff": a.get("before")})
        await db.lib1_inventory.update_one({"id": a["id"]}, {"$set": {"staff": a.get("before"), **cur, "filed": filed(cur)}})
        n += 1
    await db.lib1_audit.update_many({"batch": b.batch}, {"$set": {"undone": True, "undone_by": user["name"], "undone_at": now_iso()}})
    return {"undone": n}


# ---------- pass 4: paid vision for the leftovers (Owner switch lib1, LIB1 total hard cap ₹1,000, warning ₹800; never in tests) ----------
CAP_INR, WARN_INR, EST_INR = 1000.0, 800.0, 0.08  # estimate per call: ~1,100 tokens in + ~120 out on gemini-2.5-flash
AI_PROMPT = """Classify this interior-design library image. Answer JSON only:
{{"kind": one of {kinds}, "category": one of {cats} or null (products only), "rooms": up to 2 of {rooms}, "style": short style or null,
"material": up to 2 materials, "confidence": 0..1}}"""


async def ai_spent():
    r = await db.ai_calls.aggregate([{"$match": {"kind": "lib1_tag"}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}, "n": {"$sum": 1}}}]).to_list(1)
    return (round(r[0]["inr"], 2), r[0]["n"]) if r else (0.0, 0)


async def ai_call(data, title):
    """One vision call. Cost is measured from the real prompt / answer size (image ≈ 258 tokens on Gemini)."""
    import base64
    import io
    import json
    import os
    import re
    import time
    import uuid
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    from PIL import Image
    import paid_ai
    import hj1
    if not await paid_ai.is_on("lib1"):
        raise AppError(423, paid_ai.paused_message("lib1"))
    if (await ai_spent())[0] >= CAP_INR - 1:
        raise AppError(423, "LIB1 AI cap reached (₹300)")
    small, im = io.BytesIO(), Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((512, 512))
    im.save(small, "JPEG", quality=80)
    prompt = AI_PROMPT.format(kinds=json.dumps(KINDS), cats=json.dumps([k for k in tx.T if k != "other"]), rooms=json.dumps(sorted({r for v in tx.T.values() for r in v[3]})))
    prompt += f"\nIts current title (may be empty or wrong): {title[:80]!r}"
    t = time.time()
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a careful catalogue editor. JSON only.").with_model("gemini", hj1.MODEL).with_params(max_tokens=300)
    out = await chat.send_message(UserMessage(text=prompt, file_contents=[ImageContent(base64.b64encode(small.getvalue()).decode())]))
    inr = ((len(prompt) / 4 + 258 + 40) * hj1.PRICE_USD[0] + (len(out or "") / 3.5) * hj1.PRICE_USD[1]) / 1e6 * hj1.USD_INR
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": "lib1_tag", "model": hj1.MODEL, "ok": bool(out), "cost_inr": round(inr, 5), "ms": int(1000 * (time.time() - t)), "at": now_iso()})
    m = re.search(r"\{.*\}", out or "", re.S)
    return (json.loads(m.group(0)) if m else {}), inr


async def run_ai(limit=400):
    """Leftovers ≥ 160 px only. Stops at the cap, or if a call costs more than 1.5 × the estimate. Turns the switch off at the end."""
    from storage import get_object
    import paid_ai
    rows = await db.lib1_inventory.find({"owned": True, "filed": False, "ai": {"$exists": False}, "path": {"$nin": [None, ""]},
                                         "w": {"$gte": 160}, "h": {"$gte": 160}}, {"_id": 0, "id": 1, "path": 1, "title": 1, "meta": 1, "clip": 1}).to_list(limit)
    done, stop = 0, None
    try:
        for r in rows:
            data, _ = get_object(r["path"])
            got, inr = await ai_call(data, r.get("title") or "")
            if inr > EST_INR * 1.5:
                stop = f"a call cost ₹{inr:.3f} > 1.5 × estimate"
                break
            k = got.get("kind") if got.get("kind") in KINDS else None
            c = got.get("category") if got.get("category") in tx.T else None
            ai = {"kind": k, "category": c if k == "product" else None, "rooms": [x for x in got.get("rooms") or [] if isinstance(x, str)][:2], "style": got.get("style"),
                  "material": [x for x in got.get("material") or [] if isinstance(x, str)][:2], "conf": float(got.get("confidence") or 0)}
            cur = current({**r, "ai": ai})
            await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"ai": ai, **cur, "filed": filed(cur)}})
            done += 1
    except AppError as e:
        stop = e.message
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": False}}, upsert=True)
    return {"done": done, "of": len(rows), "stopped": stop, "spent_inr": (await ai_spent())[0]}


# ---------- WoA aisles from the taxonomy (dedupe by sha256 + pHash ≤ 6, quality-ranked; < 160 px or blurry stay filed but hidden) ----------
def _ph(x):
    try:
        return int(x, 16) if isinstance(x, str) else int(x)
    except (TypeError, ValueError):
        return None


def quality(r):
    c = r.get("clip") or {}
    return min(min(r.get("w") or 0, r.get("h") or 0), 1200) * min(c.get("blur") or 0, 400) / 400 + 200 * (r.get("conf") or 0)


async def build_aisles(min_n=6):
    rows = await db.lib1_inventory.find({"owned": True, "filed": True, "kind": "product", "category": {"$ne": None}, "sources": {"$ne": "Board crop"}, "low_res": {"$ne": True}, "dup_of": {"$exists": False}, "gate_rejected": {"$ne": True}},  # unreviewed v1 crops and low_res crops never make aisle cards  # crops wait for root's sheet review
                                        {"_id": 0, "id": 1, "category": 1, "w": 1, "h": 1, "conf": 1, "clip.blur": 1, "clip.phash": 1}).to_list(None)
    by = {}
    for r in rows:
        by.setdefault(r["category"], []).append(r)
    at, made = now_iso(), []
    for k, rs in by.items():
        ok = [r for r in rs if min(r.get("w") or 0, r.get("h") or 0) >= 160 and ((r.get("clip") or {}).get("blur") or 0) >= 40]
        keep, seen = [], []
        for r in sorted(ok, key=quality, reverse=True):
            h = _ph((r.get("clip") or {}).get("phash"))
            if h is not None and any(bin(h ^ x).count("1") <= 6 for x in seen):
                continue
            keep.append(r["id"])
            if h is not None:
                seen.append(h)
        if len(keep) >= min_n:
            await db.lib1_aisles.update_one({"key": k}, {"$set": {"key": k, "label": tx.label(k), "group": tx.group(k), "members": keep, "n": len(keep),
                                                                 "hidden": len(rs) - len(ok), "dupes": len(ok) - len(keep), "at": at}}, upsert=True)
            made.append(k)
    await db.lib1_aisles.delete_many({"key": {"$nin": made}})
    return made


@router.get("/aisles", summary="LIB1 WoA aisles: one per taxonomy category with ≥ 6 product images (deduped, quality-ranked)")
async def aisles(user=Depends(front)):
    out = []
    async for a in db.lib1_aisles.find({}, {"_id": 0}).sort([("group", 1), ("label", 1)]):
        top = await db.lib1_inventory.find({"id": {"$in": a["members"][:4]}}, {"_id": 0, "id": 1, "assets": 1}).to_list(4)
        out.append({"key": a["key"], "label": a["label"], "group": a["group"], "n": a["n"], "hidden": a["hidden"], "dupes": a["dupes"], "thumbs": [t["assets"][0] for t in top]})
    return {"aisles": out}


@router.get("/aisles/{key}", summary="LIB1 one WoA aisle, best first")
async def aisle(key: str, offset: int = 0, limit: int = Query(48, le=200), user=Depends(front)):
    a = await db.lib1_aisles.find_one({"key": key}, {"_id": 0})
    if not a:
        raise AppError(404, "No such aisle")
    ids = a["members"][offset:offset + limit]
    rows = {r["id"]: r for r in await db.lib1_inventory.find({"id": {"$in": ids}}, {"_id": 0, "meta": 0, "clip": 0}).to_list(limit)}
    return {"key": key, "label": a["label"], "group": a["group"], "n": a["n"], "items": [{**_row(rows[i]), "vibe": rows[i].get("board_vibe")} for i in ids if i in rows]}


@router.get("/woa-tags", summary="LIB1 read layer: taxonomy category, rooms, style, palette, material and tags for WoA products (by item key) — nothing renamed")
async def woa_tags(keys: str = Query(..., max_length=4000), user=Depends(front)):
    ks = [k for k in keys.split(",") if k][:200]
    out = {}
    async for r in db.lib1_inventory.find({"refs": {"$elemMatch": {"source": "Interior Library", "ref": {"$in": ks}}}}, {"_id": 0, "meta": 0, "clip": 0}):
        for x in r["refs"]:
            if x["source"] == "Interior Library" and x["ref"] in ks and x["ref"] not in out:
                out[x["ref"]] = {k: _row(r)[k] for k in ("category", "category_label", "rooms", "style", "palette", "material", "tags", "conf", "method")}
    return {"items": out}
