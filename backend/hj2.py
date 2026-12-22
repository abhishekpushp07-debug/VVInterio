"""HJ2 — Home Jewels complete: 7 tags (colour palette from pixels, free; the other six from one cheap vision call with confidence),
a "Check tags" queue, and the Studio curation API (review with Undo, tag editor with audit, facets, coverage, near-dupes, similar, CSV)."""
import asyncio
import csv
import io
import json
import os
import re
import time
import uuid
from typing import Dict, List, Literal, Optional, Union

import numpy as np
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import hj1
import mod1
import paid_ai
from core import AppError, db, now_iso
from pdf1_filters import dist

router = APIRouter(prefix="/api/hj2", tags=["Home Jewels (HJ2)"])
CTO = "CTO (on Owner's behalf)"
BANNER = "Approved by CTO on your behalf — review any time"
CONF_MIN = 0.6
LIVE = ["ready", "approved"]
VOCAB = {
    "category": [k for k, _, _ in hj1.CATS],
    "room": mod1.SUGGEST + ["Puja room"],  # MOD1 space names
    "style": ["Minimal", "Modern", "Royal"],  # the Pattern style families (pictures_taxonomy.STYLES)
    "material": ["Brass", "Copper", "Ceramic", "Terracotta", "Porcelain", "Glass", "Crystal", "Wood", "Rattan & cane", "Jute & fibre", "Cotton & textile", "Wool", "Metal", "Marble & stone", "Paper", "Wax"],
    "placement": ["ceiling", "wall", "table", "floor", "entry"],
    "size": ["small", "medium", "statement"],
}
MULTI = {"room": 3, "material": 3}
AI_TAGS = ["category", "room", "style", "material", "placement", "size"]
COLOURS = [("Ivory", (240, 234, 220)), ("White", (248, 248, 246)), ("Beige", (214, 196, 168)), ("Sand", (194, 170, 130)), ("Taupe", (140, 124, 108)), ("Grey", (150, 150, 150)),
           ("Charcoal", (60, 60, 62)), ("Black", (20, 20, 20)), ("Brown", (110, 74, 48)), ("Walnut", (78, 52, 36)), ("Terracotta", (190, 98, 64)), ("Rust", (160, 72, 40)),
           ("Brass gold", (190, 150, 70)), ("Mustard", (214, 170, 50)), ("Cream yellow", (240, 220, 150)), ("Blush", (230, 186, 180)), ("Rose", (200, 110, 120)), ("Maroon", (110, 30, 40)),
           ("Red", (200, 40, 40)), ("Orange", (230, 130, 40)), ("Sage", (156, 172, 136)), ("Olive", (110, 116, 60)), ("Green", (60, 130, 70)), ("Teal", (40, 120, 120)),
           ("Sky blue", (150, 190, 220)), ("Indigo", (50, 60, 120)), ("Navy", (30, 40, 70)), ("Lavender", (180, 160, 210))]
PRICE = re.compile(r"(₹|\brs\.?\s?\d|\$|\binr\b|\brupees?\b|\bprices?d?\b|\bcosts?\b|\bcheap\b|\bdiscount\b|\d+\s?(k|lakh)\b)", re.I)

TAG_PROMPT = """You label a photo for an Indian apartment decor catalogue. Its catalogue category is "{cat}".
Answer ONLY JSON:
{{"category": one of {cats}, "room": up to 3 of {rooms}, "style": one of {styles}, "material": up to 3 of {materials},
"placement": one of {placements}, "size": one of {sizes},
"conf": {{"category": 0-1, "room": 0-1, "style": 0-1, "material": 0-1, "placement": 0-1, "size": 0-1}},
"title": "at most 6 words naming the item", "description": "one sentence, at most 18 words, for a homeowner"}}
Rules: use the exact words from the lists. placement = where it lives (ceiling, wall, table top, floor, entry). size: small (hand-held), medium, statement (the focal piece of a room).
style: Minimal (calm, plain), Modern (clean lines, bold), Royal (ornate, traditional Indian richness). Title and description: no prices, no brand or shop names, no people."""


# ---------- pure functions (tested with tiny local images) ----------
def palette(img: Image.Image, k: int = 6) -> List[dict]:
    """Free k-means colour palette: 3–5 distinct named swatches with shares (no AI)."""
    px = np.asarray(img.convert("RGB").resize((64, 64)), dtype=float).reshape(-1, 3)
    order = np.argsort(px.sum(1))
    c = px[order[np.linspace(0, len(px) - 1, k).astype(int)]].copy()  # deterministic init across the brightness range
    for _ in range(12):
        lab = np.argmin(((px[:, None, :] - c[None]) ** 2).sum(2), 1)
        c = np.array([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    share = np.bincount(lab, minlength=k) / len(px)
    named = {}
    for j in np.argsort(-share):
        rgb = tuple(int(round(v)) for v in c[j])
        name = min(COLOURS, key=lambda x: sum((a - b) ** 2 for a, b in zip(x[1], rgb)))[0]
        if name in named:
            named[name]["share"] += float(share[j])
        else:
            named[name] = {"hex": "#%02x%02x%02x" % rgb, "name": name, "share": float(share[j])}
    sw = sorted(named.values(), key=lambda x: -x["share"])
    keep = [x for x in sw if x["share"] >= 0.04][:5]
    keep = keep if len(keep) >= 3 else sw[:3]
    return [{**x, "share": round(x["share"], 2)} for x in keep]


def _pick(v, tag):
    words = {x.lower(): x for x in VOCAB[tag]}
    if tag in MULTI:
        vals = [words[str(x).strip().lower()] for x in (v if isinstance(v, list) else [v]) if str(x).strip().lower() in words]
        return list(dict.fromkeys(vals))[:MULTI[tag]] or None
    return words.get(str(v or "").strip().lower())


def words_max(text, n):
    text = PRICE.sub("", re.sub(r"\s+", " ", str(text or "")).strip()).strip(" ,.-")
    w = re.sub(r"\s+", " ", text).split()
    return " ".join(w[:n]).rstrip(",;:-") if w else ""


def clean_tags(raw: dict, category: str) -> dict:
    """AI answer → tags from the controlled vocabularies + confidence; anything invalid gets confidence 0 (→ Check tags)."""
    conf_in = raw.get("conf") or {}
    tags, conf = {}, {}
    for t in AI_TAGS:
        v = _pick(raw.get(t), t)
        try:
            c = max(0.0, min(1.0, float(conf_in.get(t, 0))))
        except (TypeError, ValueError):
            c = 0.0
        tags[t], conf[t] = v, (c if v else 0.0)
    if tags["category"] != category:  # the HJ category is the truth; disagreement means a person should look
        conf["category"] = min(conf["category"], 0.4)
    tags["category"] = category
    desc = words_max(raw.get("description"), 18)
    return {"tags": tags, "tag_conf": conf, "check_tags": any(v < CONF_MIN for v in conf.values()),
            "jewel_title": words_max(raw.get("title"), 6), "description": desc + ("." if desc and not desc.endswith(".") else "")}


def similar_score(a, b):
    ta, tb = a.get("tags") or {}, b.get("tags") or {}
    jac = lambda x, y: len(set(x or []) & set(y or [])) / max(1, len(set(x or []) | set(y or [])))  # noqa: E731
    s = 2 * (ta.get("category") == tb.get("category")) + jac(ta.get("room"), tb.get("room")) + jac(ta.get("material"), tb.get("material"))
    s += 0.5 * (ta.get("style") == tb.get("style")) + 0.5 * (ta.get("placement") == tb.get("placement")) + 0.5 * (ta.get("size") == tb.get("size"))
    return s + jac([p["name"] for p in ta.get("palette") or []], [p["name"] for p in tb.get("palette") or []])


# ---------- tagging run (paid AI, only via scripts/hj2_tag.py) ----------
async def tag_call(data: bytes, cat_name: str) -> dict:
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    import base64
    if not await paid_ai.is_on("hj"):
        raise AppError(423, paid_ai.paused_message("hj"))
    if await hj1.spent() >= hj1.CAP_INR - 1:
        raise AppError(423, "Home Jewels AI cap reached (₹1,000)")
    small, im = io.BytesIO(), Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((512, 512), Image.LANCZOS)
    im.save(small, "JPEG", quality=80)
    t = time.time()
    v = {k: json.dumps(VOCAB[k]) for k in VOCAB}
    prompt = TAG_PROMPT.format(cat=cat_name, cats=json.dumps(VOCAB["category"]), rooms=v["room"], styles=v["style"], materials=v["material"], placements=v["placement"], sizes=v["size"])
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a careful catalogue editor. JSON only.").with_model("gemini", hj1.MODEL).with_params(max_tokens=500)
    out = await chat.send_message(UserMessage(text=prompt, file_contents=[ImageContent(base64.b64encode(small.getvalue()).decode())]))
    inr = (900 * hj1.PRICE_USD[0] + 220 * hj1.PRICE_USD[1]) / 1e6 * hj1.USD_INR
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": "hj2_tag", "model": hj1.MODEL, "ok": bool(out), "cost_inr": round(inr, 4), "ms": int(1000 * (time.time() - t)), "detail": cat_name, "at": now_iso()})
    m = re.search(r"\{.*\}", out or "", re.S)
    return json.loads(m.group(0)) if m else {}


async def add_palettes(force=False):
    import media
    n = 0
    for i in await db.hj_items.find({"status": {"$in": LIVE + ["held"]}, **({} if force else {"tags.palette": {"$exists": False}})}, {"_id": 0, "id": 1, "asset_id": 1}).to_list(5000):
        data, _ = await media._serve(i["asset_id"], "card")
        pal = await run_in_threadpool(lambda: palette(Image.open(io.BytesIO(data))))
        await db.hj_items.update_one({"id": i["id"]}, {"$set": {"tags.palette": pal}})
        n += 1
    return n


async def run_tags(rep):
    import media
    names = {c["key"]: c["name"] for c in await db.hj_categories.find({}, {"_id": 0, "key": 1, "name": 1}).to_list(50)}
    rep["palettes"] = await add_palettes()
    rows = await db.hj_items.find({"status": {"$in": LIVE}, "tag_conf": {"$exists": False}}, {"_id": 0, "id": 1, "asset_id": 1, "category": 1}).to_list(5000)
    rep["to_tag"], rep["tagged"], rep["failed"] = len(rows), 0, 0
    gate = asyncio.Semaphore(6)

    async def one(i):
        async with gate:
            if rep.get("stopped"):
                return
            try:
                raw = await tag_call((await media._serve(i["asset_id"], "large"))[0], names[i["category"]])
            except AppError as e:
                rep["stopped"] = e.message if hasattr(e, "message") else str(e)
                return
            except Exception:  # noqa: BLE001 — one bad answer is retried on the next run
                rep["failed"] += 1
                return
            if not raw:
                rep["failed"] += 1
                return
            t = clean_tags(raw, i["category"])
            await db.hj_items.update_one({"id": i["id"]}, {"$set": {**{f"tags.{k}": v for k, v in t["tags"].items()}, "tag_conf": t["tag_conf"], "check_tags": t["check_tags"],
                                                                    "jewel_title": t["jewel_title"], "description": t["description"], "tagged_at": now_iso(), "tag_raw": raw}})
            rep["tagged"] += 1
    await asyncio.gather(*(one(i) for i in rows))
    rep["check_tags"] = await db.hj_items.count_documents({"status": {"$in": LIVE}, "check_tags": True})


# ---------- Studio API ----------
owner, reviewer = hj1.owner, hj1.reviewer
SNAP = ["category", "status", "approved_by", "approved_at", "reviewed_by", "reviewed_at", "reason_label", "tags", "tag_conf", "check_tags", "jewel_title", "description"]


def out(i):
    return hj1.out(i) | {k: i.get(k) for k in ("tags", "tag_conf", "check_tags", "jewel_title", "description", "approved_by", "approved_at", "phash")}


async def _audit(ids, action, user, changes=None, undo=None):
    await db.hj_audit.insert_one({"id": uuid.uuid4().hex, "item_ids": ids, "action": action, "actor": user.get("actor") or user["name"], "role": user.get("role"), "at": now_iso(), "changes": changes, "undo": undo})


async def _snapshot(ids):
    rows = await db.hj_items.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, **{k: 1 for k in SNAP}}).to_list(len(ids))
    uid = uuid.uuid4().hex
    await db.hj_undo.insert_one({"id": uid, "kind": "hj2", "before": rows, "at": now_iso()})
    return rows, uid


class Review(BaseModel):
    ids: List[str]
    action: Literal["approve", "unapprove", "hold", "reject"]
    reason: Optional[str] = None


async def apply_review(ids, action, user, reason=None):
    rows, uid = await _snapshot(ids)
    ids = [r["id"] for r in rows]
    at, actor = now_iso(), user.get("actor") or user["name"]
    st = {"approve": "approved", "unapprove": "ready", "hold": "held", "reject": "rejected"}[action]
    s = {"status": st, "reviewed_by": actor, "reviewed_at": at, **({"reason_label": reason} if reason else {})}
    s |= {"approved_by": actor, "approved_at": at} if action == "approve" else {"approved_by": None, "approved_at": None}
    await _audit(ids, action, user, {"status": st, **({"reason": reason} if reason else {})}, uid)  # audit + undo row first: a failure can't half-apply unseen
    await db.hj_items.update_many({"id": {"$in": ids}}, {"$set": s})
    n = len(ids)
    return {"updated": n, "undo": uid, "message": f"{n} {'picture' if n == 1 else 'pictures'} {st}"}


@router.post("/review", summary="HJ2: Owner approves / un-approves; Owner or Designer holds / rejects — singly or in bulk, with Undo and audit")
async def review(body: Review, user=Depends(reviewer)):
    if body.action in ("approve", "unapprove") and user["role"] != "Owner":
        raise AppError(403, "Only the Owner can approve Home Jewels")
    return await apply_review(body.ids, body.action, user, body.reason)


class TagEdit(BaseModel):
    ids: List[str]
    set: Dict[str, Union[str, List[str]]]


@router.post("/tags", summary="HJ2: Owner or Designer edits tags (single or bulk) from the vocabularies, with audit and Undo")
async def edit_tags(body: TagEdit, user=Depends(reviewer)):
    upd, conf = {}, {}
    for k, v in body.set.items():
        if k in ("jewel_title", "description"):
            upd[k] = words_max(v, 6 if k == "jewel_title" else 18)
            continue
        if k not in VOCAB or k == "category":
            raise AppError(422, f"'{k}' can't be edited here")
        val = _pick(v, k)
        if not val:
            raise AppError(422, f"'{v}' is not in the {k} list")
        upd[f"tags.{k}"], conf[f"tag_conf.{k}"] = val, 1.0
    rows, uid = await _snapshot(body.ids)
    for r in rows:
        c = {**(r.get("tag_conf") or {}), **{k.split(".")[1]: v for k, v in conf.items()}}
        await db.hj_items.update_one({"id": r["id"]}, {"$set": {**upd, **conf, "check_tags": any(x < CONF_MIN for x in c.values()) if c else False}})
    await _audit([r["id"] for r in rows], "tags", user, {k.replace("tags.", ""): v for k, v in upd.items()}, uid)
    return {"updated": len(rows), "undo": uid, "message": f"Tags saved on {len(rows)} {'picture' if len(rows) == 1 else 'pictures'}"}


@router.post("/undo/{uid}", summary="HJ2: undo one review or tag edit")
async def undo(uid: str, user=Depends(reviewer)):
    u = await db.hj_undo.find_one({"id": uid, "kind": "hj2"})
    if not u:
        raise AppError(404, "Nothing to undo")
    if user["role"] != "Owner" and any(b.get("status") == "approved" for b in u["before"]):
        raise AppError(403, "Only the Owner can undo an approval change")
    await db.hj_undo.delete_one({"id": uid})
    for b in u["before"]:
        await db.hj_items.update_one({"id": b["id"]}, {"$set": {k: b.get(k) for k in SNAP if k in b}, "$unset": {k: "" for k in SNAP if k not in b}})
    await _audit([b["id"] for b in u["before"]], "undo", user, {"undid": uid})
    return {"restored": len(u["before"])}


def _match(i, f):
    t = i.get("tags") or {}
    for k in ("room", "material"):
        if f.get(k) and f[k] not in (t.get(k) or []):
            return False
    for k in ("style", "placement", "size"):
        if f.get(k) and t.get(k) != f[k]:
            return False
    return not (f.get("colour") and f["colour"] not in [p["name"] for p in t.get("palette") or []])


@router.get("/items", summary="HJ2: queue with filters + facets (status, category, room, style, material, placement, size, colour, Check tags, CTO-approved)")
async def items(status: str = "ready", category: Optional[str] = None, room: Optional[str] = None, style: Optional[str] = None, material: Optional[str] = None,
                placement: Optional[str] = None, size: Optional[str] = None, colour: Optional[str] = None, check: bool = False, cto: bool = False, page: int = 1, user=Depends(reviewer)):
    q = {"status": {"$in": LIVE} if status == "live" else status, **({"category": category} if category else {}), **({"check_tags": True} if check else {}), **({"approved_by": CTO} if cto else {})}
    rows = await db.hj_items.find(q, {"_id": 0, "ai": 0, "tag_raw": 0}).sort([("score", -1), ("id", 1)]).to_list(5000)
    f = {"room": room, "style": style, "material": material, "placement": placement, "size": size, "colour": colour}
    rows = [i for i in rows if _match(i, f)]
    facets = {k: {} for k in ("room", "style", "material", "placement", "size", "colour")}
    for i in rows:
        t = i.get("tags") or {}
        for k in facets:
            vals = [p["name"] for p in t.get("palette") or []] if k == "colour" else (t.get(k) or []) if k in MULTI else [t.get(k)] if t.get(k) else []
            for v in vals:
                facets[k][v] = facets[k].get(v, 0) + 1
    return {"total": len(rows), "items": [out(i) for i in rows[(page - 1) * 60: page * 60]], "facets": facets}


@router.get("/items/{iid}", summary="HJ2: one item with its history and up to 8 similar items (tags + colour)")
async def item(iid: str, user=Depends(reviewer)):
    i = await db.hj_items.find_one({"id": iid}, {"_id": 0, "tag_raw": 0})
    if not i:
        raise AppError(404, "Home Jewel not found")
    pool = await db.hj_items.find({"status": {"$in": LIVE}, "id": {"$ne": iid}}, {"_id": 0, "ai": 0, "tag_raw": 0}).to_list(5000)
    pool = [p for p in pool if p.get("sha256") != i.get("sha256") and not (p.get("phash") and i.get("phash") and dist(p["phash"], i["phash"]) <= 6)]
    sim = sorted(pool, key=lambda p: (-similar_score(i, p), p["id"]))[:8]
    hist = await db.hj_audit.find({"item_ids": iid}, {"_id": 0, "item_ids": 0}).sort("at", -1).to_list(50)
    return {"item": out(i), "similar": [out(p) for p in sim], "history": hist}


@router.get("/summary", summary="HJ2: counts, CTO banner, Check tags count, spend and the hj switch")
async def summary(user=Depends(reviewer)):
    by = {r["_id"]: r["n"] for r in await db.hj_items.aggregate([{"$match": {"status": {"$in": ["ready", "approved", "held"]}, "uitest": {"$exists": False}}}, {"$group": {"_id": "$status", "n": {"$sum": 1}}}]).to_list(10)}
    cto = await db.hj_items.count_documents({"status": "approved", "approved_by": CTO})
    per = {r["_id"]: r["n"] for r in await db.hj_items.aggregate([{"$match": {"status": {"$in": LIVE}, "uitest": {"$exists": False}}}, {"$group": {"_id": "$category", "n": {"$sum": 1}}}]).to_list(100)}
    sw = await db.paid_ai_switch.find_one({"id": "owner"}, {"_id": 0, "hj": 1}) or {}
    return {"by_status": by, "cto_approved": cto, "banner": BANNER if cto else None, "check_tags": await db.hj_items.count_documents({"status": {"$in": LIVE}, "check_tags": True}),
            "per_category": per, "min_per_category": min(per.values()) if per else 0, "spent_inr": await hj1.spent(), "cap_inr": hj1.CAP_INR, "hj_on": bool(sw.get("hj")), "vocab": VOCAB}


@router.get("/coverage", summary="HJ2: room × category counts (ready + approved) with a gap report")
async def coverage(user=Depends(reviewer)):
    rows = await db.hj_items.find({"status": {"$in": LIVE}}, {"_id": 0, "category": 1, "tags.room": 1}).to_list(5000)
    cells, per_cat, per_room = {}, {}, {}
    for i in rows:
        per_cat[i["category"]] = per_cat.get(i["category"], 0) + 1
        for r in (i.get("tags") or {}).get("room") or []:
            cells[f"{r}|{i['category']}"] = cells.get(f"{r}|{i['category']}", 0) + 1
            per_room[r] = per_room.get(r, 0) + 1
    gaps = [{"kind": "category", "key": c, "have": per_cat.get(c, 0), "need": hj1.TARGET} for c in VOCAB["category"] if per_cat.get(c, 0) < hj1.TARGET]
    gaps += [{"kind": "room", "key": r, "have": per_room.get(r, 0), "need": 20} for r in VOCAB["room"] if per_room.get(r, 0) < 20]
    gaps += [{"kind": "cell", "key": f"{r} × {c}", "have": 0, "need": 1} for r in VOCAB["room"] for c in VOCAB["category"] if not cells.get(f"{r}|{c}")]
    return {"rooms": VOCAB["room"], "categories": VOCAB["category"], "cells": cells, "per_category": per_cat, "per_room": per_room, "untagged": sum(1 for i in rows if not (i.get("tags") or {}).get("room")), "gaps": gaps}


@router.get("/dupes", summary="HJ2: near-duplicate pairs (pHash ≤ 10) among ready + approved, minus pairs marked Keep")
async def dupes(user=Depends(reviewer)):
    rows = await db.hj_items.find({"status": {"$in": LIVE}, "phash": {"$exists": True}}, {"_id": 0, "ai": 0, "tag_raw": 0}).to_list(5000)
    kept = {tuple(sorted(k["pair"])) for k in await db.hj_dupe_keep.find({}, {"_id": 0, "pair": 1}).to_list(5000)}
    ints = [int(i["phash"], 16) for i in rows]
    pairs = [(bin(ints[a] ^ ints[b]).count("1"), a, b) for a in range(len(rows)) for b in range(a + 1, len(rows)) if bin(ints[a] ^ ints[b]).count("1") <= 10]
    pairs = [p for p in sorted(pairs) if tuple(sorted((rows[p[1]]["id"], rows[p[2]]["id"]))) not in kept]
    return {"pairs": [{"distance": d, "a": out(rows[a]), "b": out(rows[b])} for d, a, b in pairs], "approved_le6": sum(1 for d, a, b in pairs if d <= 6 and rows[a]["status"] == rows[b]["status"] == "approved")}


class Pair(BaseModel):
    a: str
    b: str


@router.post("/dupes/keep", summary="HJ2: keep both pictures of a near-duplicate pair (hides the pair)")
async def keep(body: Pair, user=Depends(reviewer)):
    await db.hj_dupe_keep.update_one({"pair": sorted([body.a, body.b])}, {"$set": {"pair": sorted([body.a, body.b]), "by": user["name"], "at": now_iso()}}, upsert=True)
    await _audit([body.a, body.b], "keep_pair", user)
    return {"ok": True}


@router.get("/export.csv", summary="HJ2 (Owner): every item with tags, title, licence, credit and source URL")
async def export(user=Depends(owner)):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "status", "category", "title", "description", "room", "style", "material", "placement", "size", "palette", "licence", "author", "credit", "source", "source_url", "approved_by"])
    for i in await db.hj_items.find({"status": {"$in": ["ready", "approved", "held"]}}, {"_id": 0, "ai": 0, "tag_raw": 0}).sort([("category", 1), ("id", 1)]).to_list(5000):
        t, cr, lic = i.get("tags") or {}, i.get("credit") or {}, i.get("licence")
        w.writerow([i["id"], i["status"], i["category"], i.get("jewel_title") or "", i.get("description") or "", "; ".join(t.get("room") or []), t.get("style") or "", "; ".join(t.get("material") or []),
                    t.get("placement") or "", t.get("size") or "", "; ".join(p["name"] for p in t.get("palette") or []), (lic or {}).get("label") if isinstance(lic, dict) else lic or "",
                    i.get("author") or "", cr.get("text") or " · ".join(x for x in (cr.get("name"), cr.get("source")) if x), i["source"], i.get("source_url") or "", i.get("approved_by") or ""])
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="home-jewels.csv"'})
