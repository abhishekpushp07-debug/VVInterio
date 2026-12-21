"""VB2: every presentable board from every source on the Vibe Board — a READ rule over the stored records (hidden / status / items are never changed).
Home Vibe composed boards (vibe_boards, every status) and Designs (type design, approved, read regardless of their stored `hidden`) join VB1's
Inspirational vibes and palettes, through one quality gate: a real cover picture that loads (card read), short side ≥ 800 px, not test, not rejected,
not a duplicate by SHA / pHash of a board already shown. Every excluded board keeps its reason (Studio → Vibe Board sources). Colour families
come free from the stored palette hexes. The gate is cached per asset in vb2_gate and refreshed in the background."""
import asyncio
import colorsys
import logging
import re
import time

from fastapi import APIRouter, Depends
from starlette.concurrency import run_in_threadpool

from core import AppError, current_user, db, now_iso

log = logging.getLogger("vv.vb2")
router = APIRouter(prefix="/api/vb2", tags=["VB2"])
MIN_SIDE = 800
TEST = re.compile(r"tscheck|uitest|test_only|^test", re.I)
_lock = asyncio.Lock()

FAMS = [("burgundy", "Burgundy / wine"), ("red", "Red"), ("terracotta", "Terracotta"), ("rust", "Rust / orange"), ("mustard", "Mustard / yellow"),
        ("beige", "Beige / sand"), ("cream", "Cream / ivory"), ("white", "White"), ("grey", "Grey"), ("charcoal", "Charcoal / black"), ("sage", "Sage / olive"),
        ("green", "Green"), ("teal", "Teal"), ("blue", "Blue"), ("navy", "Navy"), ("pink", "Pink / blush"), ("purple", "Purple"), ("brown", "Brown / wood")]
FAM_LABEL = dict(FAMS)


def colour_family(hx):
    """A stored palette hex → one colour family (free, deterministic)."""
    try:
        h = hx.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except (ValueError, AttributeError):
        return None
    hu, l, s = colorsys.rgb_to_hls(r, g, b)
    hu, l, s = hu * 360, l * 100, s * 100
    if l < 18 or (l < 28 and s < 25):
        return "charcoal"
    if s < 10:
        return "white" if l >= 92 else "grey" if l >= 22 else "charcoal"
    if l >= 90:
        return "white" if s < 25 else "cream"
    red = hu >= 340 or hu < 12
    if red and l < 36 and s >= 20:
        return "burgundy"
    if (hu >= 330 or hu < 12) and l >= 68:
        return "pink"
    if red:
        return "red" if s >= 45 else "terracotta" if l < 60 else "pink"
    if 12 <= hu < 28:
        if l < 42:
            return "brown"
        return "terracotta" if s < 60 or l < 52 else "rust"
    if 28 <= hu < 45:
        if l < 45:
            return "brown"
        if l >= 78:
            return "cream"
        return "beige" if s < 45 else "rust" if hu < 36 else "mustard"
    if 45 <= hu < 68:
        if l >= 80:
            return "cream"
        return "mustard" if s >= 40 and l >= 35 else "sage" if l >= 35 else "brown"
    if 68 <= hu < 105:
        return "sage" if s < 45 else "green"
    if 105 <= hu < 165:
        return "sage" if s < 22 else "green"
    if 165 <= hu < 195:
        return "teal"
    if 195 <= hu < 250:
        return "navy" if l < 32 else "blue"
    if 250 <= hu < 330:
        return "purple" if l < 72 else "pink"
    return None


def families_of(palette):
    out = []
    for p in palette or []:
        f = colour_family((p or {}).get("hex"))
        if f and f not in out:
            out.append(f)
    return out


def ham(a, b):
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except (TypeError, ValueError):
        return 99


# ---------- the gate (cached per cover asset) ----------
def _check(a):
    v = a.get("variants") or {}
    card = (v.get("card") or v.get("large") or v.get("original") or {}).get("path")
    w, h = a.get("width") or (v.get("original") or {}).get("w") or 0, a.get("height") or (v.get("original") or {}).get("h") or 0
    if a.get("gone") or not card:
        return False, "no_picture", w, h
    if card.startswith("fake://"):
        return False, "test", w, h
    try:
        from storage import get_object
        get_object(card)
    except Exception:  # noqa: BLE001
        return False, "not_loading", w, h
    if min(int(w or 0), int(h or 0)) < MIN_SIDE:
        return False, "too_small", w, h
    return True, None, w, h


async def gate_refresh(ids=None, max_age_h=24):
    """Check covers that were never checked / whose file path changed / older than a day. 8 reads at a time."""
    async with _lock:
        ids = ids if ids is not None else [x["asset_id"] for x in await candidates()]
        ids = sorted({i for i in ids if i})
        have = {g["asset_id"]: g async for g in db.vb2_gate.find({"asset_id": {"$in": ids}}, {"_id": 0})}
        assets = {a["id"]: a async for a in db.assets.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "variants": 1, "width": 1, "height": 1, "gone": 1, "sha256": 1})}
        old = time.time() - max_age_h * 3600
        todo = [i for i in ids if i not in have or have[i].get("path") != _card(assets.get(i)) or have[i].get("t", 0) < old]
        sem = asyncio.Semaphore(8)
        phash = await phash_of([(assets.get(i) or {}).get("sha256") for i in todo])

        async def one(i):
            a = assets.get(i)
            async with sem:
                ok, why, w, h = (False, "no_picture", 0, 0) if not a else await run_in_threadpool(_check, a)
            await db.vb2_gate.update_one({"asset_id": i}, {"$set": {"asset_id": i, "ok": ok, "reason": why, "w": w, "h": h, "path": _card(a), "sha": (a or {}).get("sha256"),
                                                                     "phash": phash.get((a or {}).get("sha256")), "t": time.time(), "at": now_iso()}}, upsert=True)
        await asyncio.gather(*(one(i) for i in todo))
        if todo:
            await db.settings.update_one({"id": "vb2_gate_stamp"}, {"$inc": {"n": 1}}, upsert=True)
        return {"checked": len(todo), "cached": len(ids) - len(todo)}


async def phash_of(shas):
    """sha → pHash from the library index; VBL1: on live, the pHash carried by the Vibe boards bundle (vb2_phash) fills what the index lacks."""
    shas = [x for x in shas if x]
    ph = {r["id"]: (r.get("clip") or {}).get("phash") async for r in db.lib1_inventory.find({"id": {"$in": shas}}, {"_id": 0, "id": 1, "clip.phash": 1})}
    miss = [x for x in shas if not ph.get(x)]
    if miss:
        ph.update({r["sha"]: r["phash"] async for r in db.vb2_phash.find({"sha": {"$in": miss}}, {"_id": 0})})
    return ph


def _card(a):
    v = (a or {}).get("variants") or {}
    return (v.get("card") or v.get("large") or v.get("original") or {}).get("path")


# ---------- sources ----------
def _pic_ok(p):
    return isinstance(p, dict) and p.get("asset_id") and min(int(p.get("w") or 0), int(p.get("h") or 0)) >= MIN_SIDE


async def candidates():
    """Every Home Vibe and Design board as a candidate: {code, source, cover asset_id, … , pre (a reason found before the picture check)}."""
    out = []
    async for v in db.vibe_boards.find({}, {"_id": 0}):
        rooms = [r for r in v.get("rows") or [] if isinstance(r, dict)]
        pics = [p for r in rooms for p in r.get("pictures") or [] if isinstance(p, dict) and p.get("asset_id")]
        render = (v.get("render") or {}).get("asset_id")
        cover = render or next((p["asset_id"] for p in pics if _pic_ok(p)), None) or (pics[0]["asset_id"] if pics else None)
        pre = ("test" if TEST.search(f"{v.get('id')} {v.get('title')}") else "rejected" if (v.get("review") or {}).get("decision") == "rejected" or v.get("mb23_status") == "rejected"
               else "no_picture" if not cover else None)
        out.append({"code": v["id"], "source": "homevibe", "status": v.get("status"), "title": v.get("title") or v.get("style"), "style": v.get("style"), "level": v.get("level"),
                    "palette": [{"hex": p.get("hex"), "name": p.get("name")} for p in v.get("palette") or [] if isinstance(p, dict) and p.get("hex")],
                    "story": v.get("story") or v.get("subtitle"), "mood_words": v.get("mood_words") or [], "asset_id": cover, "render": render,
                    "rooms": [{"room": r.get("room"), "asset_id": next((p["asset_id"] for p in r.get("pictures") or [] if isinstance(p, dict) and p.get("asset_id")), None)} for r in rooms],
                    "source_code": v.get("source_code"), "at": v.get("composed_at") or v.get("created_at"), "pre": pre})
    designs = [b async for b in db.boards.find({"type": "design"}, {"_id": 0, "id": 1, "code": 1, "name": 1, "status": 1, "level": 1, "approved_levels": 1, "roles": 1,
                                                                    "hero_room": 1, "story": 1, "subtitle": 1, "mood_words": 1, "test_only": 1, "created_at": 1, "mb23_status": 1, "materials": 1})]
    renders = {}
    async for r in db.poster_renders.find({"board_id": {"$in": [b["id"] for b in designs]}, "outdated": {"$ne": True}}, {"_id": 0, "board_id": 1, "asset_id": 1, "rendered_at": 1}).sort("rendered_at", 1):
        renders[r["board_id"]] = r["asset_id"]
    for b in designs:
        st = str(b.get("status") or "").lower()
        cover = renders.get(b["id"])
        pre = ("test" if b.get("test_only") or TEST.search(f"{b.get('code')} {b.get('name')}") else "rejected" if b.get("mb23_status") == "rejected"
               else "not_approved" if st != "approved" else "no_picture" if not cover else None)
        lvl = str(b.get("level") or (b.get("approved_levels") or ["modern"])[0]).lower()
        out.append({"code": b["code"], "source": "design", "status": b.get("status"), "title": b.get("name"), "style": b.get("subtitle") or b.get("name"),
                    "level": "royal" if lvl in ("luxe", "royal") else lvl, "palette": [{"hex": r["hex"], "name": r.get("name") or r.get("role")} for r in b.get("roles") or [] if isinstance(r, dict) and r.get("hex")],
                    "story": b.get("story") or b.get("subtitle"), "mood_words": b.get("mood_words") or [], "asset_id": cover, "hero_room": b.get("hero_room"),
                    "materials": b.get("materials") or [], "at": b.get("created_at"), "pre": pre})
    return out


async def audit(inspirational_covers=None):
    """Candidates with included / excluded + reason, applying the cached gate and SHA / pHash de-duplication (Inspirational covers first, then
    Designs, then Home Vibe; within a source, oldest first)."""
    cands = await candidates()
    gate = {g["asset_id"]: g async for g in db.vb2_gate.find({"asset_id": {"$in": [c["asset_id"] for c in cands if c["asset_id"]]}}, {"_id": 0})}
    seen_sha, seen_ph = {}, []
    for sha, ph, code in inspirational_covers or []:
        if sha:
            seen_sha[sha] = code
        if ph:
            seen_ph.append((ph, code))
    order = {"design": 0, "homevibe": 1}
    for c in sorted(cands, key=lambda c: (order[c["source"]], str(c.get("at") or ""), c["code"])):
        g = gate.get(c["asset_id"]) or {}
        why = c["pre"] or (None if g.get("ok") else (g.get("reason") or "checking"))
        if not why:
            dup = seen_sha.get(g.get("sha")) or next((code for ph, code in seen_ph if g.get("phash") and ham(ph, g["phash"]) <= 6), None)
            if dup:
                why = f"duplicate of {dup}"
            else:
                if g.get("sha"):
                    seen_sha[g["sha"]] = c["code"]
                if g.get("phash"):
                    seen_ph.append((g["phash"], c["code"]))
        c["included"], c["reason"] = not why, why
        c["w"], c["h"] = g.get("w"), g.get("h")
    return cands


async def inspirational_covers(rows):
    ids = [r["asset_id"] for r in rows if r.get("asset_id")]
    shas = {a["id"]: a.get("sha256") async for a in db.assets.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "sha256": 1})}
    ph = await phash_of(list(shas.values()))
    return [(shas.get(r["asset_id"]), ph.get(shas.get(r["asset_id"])), r["code"]) for r in rows if r.get("asset_id")]


# ---------- Studio ----------
async def staff(user=Depends(current_user)):
    if user["role"] not in ("Owner", "Designer"):
        raise AppError(403, "Only the owner or a designer can see the Vibe Board sources")
    return user


@router.get("/sources", summary="VB2 Studio → Vibe Board sources: included / excluded per source with the reason, per board (read only)")
async def sources(user=Depends(staff)):
    import vb1
    rows = await vb1.merged()
    cands = await audit(await inspirational_covers([r for r in rows if r["source"] == "inspirational"]))
    per = {}
    for c in cands:
        p = per.setdefault(c["source"], {"total": 0, "included": 0, "excluded": {}})
        p["total"] += 1
        if c["included"]:
            p["included"] += 1
        else:
            k = "duplicate" if c["reason"].startswith("duplicate") else c["reason"]
            p["excluded"][k] = p["excluded"].get(k, 0) + 1
    by = {s: sum(r["source"] == s for r in rows) for s in ("inspirational", "palette", "meeting", "curated")}
    per["inspirational"] = {"total": by["inspirational"], "included": by["inspirational"], "excluded": {}, "note": "the Inspirational vibe cards (unchanged)"}
    per["palette"] = {"total": by["palette"], "included": by["palette"], "excluded": {}}
    gs = await db.vb2_gate.find_one({}, {"_id": 0, "at": 1}, sort=[("at", -1)])
    return {"per_source": per, "shown": len(rows), "gate_checked_at": (gs or {}).get("at"), "min_side": MIN_SIDE,
            "boards": [{k: c.get(k) for k in ("code", "source", "title", "status", "included", "reason", "w", "h", "asset_id")} for c in cands]}


@router.post("/sources/recheck", summary="VB2 (Owner, Designer): re-check every cover picture now (free)")
async def recheck(user=Depends(staff)):
    r = await gate_refresh(max_age_h=0)
    import vb1
    await vb1.merged(force=True)
    return r


async def warm():
    """Startup: check the covers in the background (the Vibe Board shows checked boards; the rest join when checked)."""
    try:
        await asyncio.sleep(5)
        if await db.settings.find_one({"id": "jobs_pause", "vb2": True}, {"_id": 1}):  # deploy pause
            log.info("vb2 gate warm paused (jobs_pause)")
            return
        r = await gate_refresh()
        log.info("vb2 gate %s", r)
    except Exception:  # noqa: BLE001
        log.exception("vb2 gate warm failed")
