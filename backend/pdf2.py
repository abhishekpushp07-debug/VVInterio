"""PDF2 — catalogue PDFs into VV products / patterns (REQ-1750..1759). Reuses PDF1's job queue, niced worker, filters, crop and candidate pictures
(`pdf_jobs` with place_kind "vv_model" + a `pdf2` block; `pdf_candidates`); pdf2_text adds free suggestions in the worker, pdf2_ai the optional AI pass.
Adds go through prod1.add_pictures / pat1.add_items (their limits + duplicate rules), each item keeping "PDF name · p.N". Prices are never stored."""
import asyncio
import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import mod1
import pat1
import pdf1
import pdf2_ai
import pdf3_free
import pdf3_vision
import prod1
import vv1
from core import AppError, db, now_iso
from pat1 import key, space_of
from pdf2_text import singular
from storage import APP_NAME, get_object, put_object

router = APIRouter(prefix="/api/vv", tags=["PDF2 catalogue PDFs"])
TARGETS = {"patterns": "patterns", "products": "products", "sort": "Sort into categories", "boards": "boards"}  # IND4: custom InDesign boards
_tasks = {}


def label_of(j):
    return f"{j['name']} · p."


def job_out(j, model=None):
    t = j["pdf2"]
    sp = next((s for s in (model or {}).get("spaces") or [] if s["id"] == t.get("space_id")), None)
    return {**pdf1.job_out(j), "target": t["target"], "space_id": t.get("space_id"), "cat_id": t.get("cat_id"), "model_id": t["model_id"],
            "into": " · ".join(x for x in (sp and sp["name"], t.get("cat_name"), "Sort into categories" if t["target"] == "sort" else "patterns" if t["target"] == "patterns" else "boards" if t["target"] == "boards" else None) if x),
            "ai": t.get("ai")}


@router.post("/models/{mid}/pdfs", summary="PDF2: drop a catalogue PDF on a model space (patterns), a product category (products) or a space with 'Sort into categories' — queued for the PDF1 worker")
async def upload(mid: str, target: str = Form(...), space_id: str = Form(...), cat_id: str = Form(""), file: UploadFile = File(...), user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    s = space_of(m, space_id)
    if target not in TARGETS:
        raise AppError(400, "Choose patterns, products, boards or Sort into categories")
    cat = None
    if target == "products":
        cat = await db.vv_categories.find_one({"id": cat_id, "owner_kind": "model", "owner_id": mid, "space_id": space_id, "deleted_at": None, "archived_at": None}, {"_id": 0})
        if not cat:
            raise AppError(400, "Choose a product category of this space")
    name = file.filename or "catalogue.pdf"
    data = bytearray()
    while chunk := await file.read(1024 * 1024):
        data += chunk
        if len(data) > pdf1.MAX_MB * 1024 * 1024:
            raise AppError(400, f"{name} is larger than {pdf1.MAX_MB} MB — split it and upload the parts")
    reason, pages = await run_in_threadpool(pdf1.inspect, data, name)
    if reason:
        raise AppError(400, reason)
    jid = f"pdf-{uuid.uuid4().hex[:12]}"
    path = f"{APP_NAME}/vv/pdf/{jid}/original.pdf"
    try:
        await run_in_threadpool(put_object, path, bytes(data), "application/pdf")
    except Exception:  # noqa: BLE001
        raise AppError(502, "The file store is not answering — try the upload again shortly")
    at = datetime.now(timezone.utc)
    j = {"id": jid, "place_kind": "vv_model", "place_id": mid, "site_id": m["site_id"], "tower_id": m["tower_id"], "name": name, "title": os.path.splitext(name)[0][:80] or "PDF",
         "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "pages": pages, "page": 0, "pdf_path": path, "status": "queued", "error": None, "counts": None,
         "created_by": user.get("email"), "created_at": at.isoformat(), "expires_at": (at + timedelta(days=pdf1.KEEP_DAYS)).isoformat(), "archived_at": None,
         "pdf2": {"model_id": mid, "target": target, "space_id": space_id, "space_name": s["name"], "cat_id": cat and cat["id"], "cat_name": cat and cat["name"]}}
    await db.pdf_jobs.insert_one(dict(j))
    await pdf1.ensure()
    await vv1.log(m["site_id"], "pdf", f"{m['name']} · {s['name']}: PDF {name} queued ({pages} pages)", user, m["tower_id"], model_id=mid)
    return job_out(j, m)


@router.get("/models/{mid}/pdfs", summary="PDF2: this model's catalogue PDFs with page progress / review state")
async def model_pdfs(mid: str, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    await pdf1.nudge({"place_kind": "vv_model", "place_id": mid})
    return {"pdfs": [job_out(j, m) async for j in db.pdf_jobs.find({"place_kind": "vv_model", "place_id": mid, "archived_at": None}, {"_id": 0}).sort("created_at", -1)],
            "ocr": pdf3_free.ENGINE_LABEL[pdf3_free.engine()]}


async def job(jid):
    j = await db.pdf_jobs.find_one({"id": jid, "place_kind": "vv_model", "archived_at": None}, {"_id": 0})
    if not j:
        raise AppError(404, "PDF not found")
    return j


async def model_cats(m):
    by = {}
    async for c in db.vv_categories.find({"owner_kind": "model", "owner_id": m["id"], "deleted_at": None, "archived_at": None}, {"_id": 0}).sort("order", 1):
        by.setdefault(c["space_id"], []).append(c)
    return by


def canon(name, cats):
    """A suggested name → the space's existing category when it matches (Sofas → Sofa), else the singular form."""
    if not name:
        return None
    k = key(singular(name))
    return next((c["name"] for c in cats if key(singular(c["name"])) == k or c["cat_key"] == key(name)), singular(name).strip()[:60])


def effective(c, j, cats_by_space):
    t, s, pick = j["pdf2"], c.get("pdf2") or {}, c.get("pdf2_pick") or {}
    sid = pick.get("space_id") or t["space_id"]
    cats = cats_by_space.get(sid, [])
    if "category" in pick:
        cat = pick["category"]
    elif t["target"] == "products" and sid == t["space_id"]:
        cat = t.get("cat_name")
    else:
        cat = canon(s.get("category"), cats)
    size = pick["size"] if "size" in pick else s.get("size")
    return {"space_id": sid, "category": cat, "name": pick["name"] if "name" in pick else s.get("name"), "size": size,
            "size_ft": " × ".join(prod1.ftin(size.get(k)) or "–" for k in ("w", "d", "h")) if size else ""}


def confidence(c):
    """PDF power-up: the AI's confidence when it read the picture, else the free one; < 0.6 shows as Needs review."""
    ai, free = c.get("pdf2_ai") or {}, c.get("pdf2") or {}
    v = ai.get("confidence") if ai.get("confidence") is not None else free.get("confidence")
    return round(v, 2) if v is not None else None


def cand_out(c, j, cats):
    ai = c.get("pdf2_ai")
    conf = confidence(c)
    return {**pdf1.cand_out(c), "suggested": {**(c.get("pdf2") or {}), "category": canon((c.get("pdf2") or {}).get("category"), cats.get(j["pdf2"]["space_id"], []))},
            "ai": ai and {**ai, "category": canon(ai.get("category"), cats.get(j["pdf2"]["space_id"], []))}, "pick": effective(c, j, cats),
            "pbox": c.get("pbox"), "source": c.get("source") or ("scan" if c.get("split") else "pdf"), "confidence": conf,
            "review": conf is not None and conf < pdf3_vision.LOW, "undo": bool(c.get("box_history"))}


@router.get("/pdfs/{jid}", summary="PDF2: review set — pages with image-only cards, suggestions (free + AI chips), the chosen space / category / name / size")
async def review(jid: str, user=Depends(vv1.editor)):
    j = await job(jid)
    m = await mod1.model(j["pdf2"]["model_id"])
    await pdf1.nudge({"id": jid})
    cats = await model_cats(m)
    out = {"job": job_out(j, m), "pages": [], "spaces": [{"id": s["id"], "name": s["name"], "categories": [{"id": c["id"], "name": c["name"]} for c in cats.get(s["id"], [])],
                                                          "suggestions": prod1.suggestions(s["name"])} for s in sorted(m.get("spaces") or [], key=lambda s: s["order"])],
           "model": {"id": m["id"], "name": m["name"]}, "ocr": pdf3_free.ENGINE_LABEL[pdf3_free.engine()],
           "ocr_used": await db.pdf2_pages.count_documents({"job_id": jid, "ocr": {"$exists": True}})}
    if j["status"] != "done" or pdf1.job_out(j)["expired"]:
        return out
    pages = {p["page"]: p async for p in db.pdf2_pages.find({"job_id": jid}, {"_id": 0, "page": 1, "heading": 1, "index": 1, "category": 1, "has_text": 1})}
    by = {}
    async for c in db.pdf_candidates.find({"job_id": jid}, {"_id": 0}).sort([("page", 1), ("kind", 1), ("order", 1)]):
        p = pages.get(c["page"], {})
        g = by.setdefault(c["page"], {"page": c["page"], "heading": p.get("heading"), "index": p.get("index"), "has_text": p.get("has_text"), "candidates": [], "filtered": []})
        g["filtered" if c["status"] == "filtered" else "candidates"].append(cand_out(c, j, cats))
    for n in range(1, (j.get("pages") or 0) + 1):  # FIX1: every page gets a status — text-only pages too
        p = pages.get(n, {})
        by.setdefault(n, {"page": n, "heading": p.get("heading"), "index": p.get("index"), "has_text": p.get("has_text"), "candidates": [], "filtered": []})
    for g in by.values():
        photos = [c for c in g["candidates"] if c["kind"] == "embedded"]
        unsure = photos and all(c["review"] for c in photos if c["status"] != "added")
        g["status"] = "needs review" if unsure or not (photos or g.get("has_text") or g.get("index")) else "read"
        g["photos"] = len(photos)
    out["pages"] = sorted(by.values(), key=lambda g: g["page"])
    tally = {}
    for g in out["pages"]:
        for c in g["candidates"]:
            if c["kind"] == "embedded" and c["status"] != "added" and c["pick"]["category"]:
                tally[c["pick"]["category"]] = tally.get(c["pick"]["category"], 0) + 1
    out["by_category"] = [{"category": k, "n": v} for k, v in sorted(tally.items(), key=lambda x: -x[1])]
    return out


class SizeIn(BaseModel):
    w: Optional[float] = Field(None, ge=0, le=2000)
    d: Optional[float] = Field(None, ge=0, le=2000)
    h: Optional[float] = Field(None, ge=0, le=2000)


class PickIn(BaseModel):
    name: Optional[str] = Field(None, max_length=120)
    size: Optional[SizeIn] = None
    space_id: Optional[str] = None
    category: Optional[str] = Field(None, max_length=60)


async def check_space(j, sid):
    m = await mod1.model(j["pdf2"]["model_id"])
    space_of(m, sid)


@router.patch("/pdfs/candidates/{cid}", summary="PDF2: edit a picture's name / size or choose its space / category before Add")
async def pick(cid: str, b: PickIn, user=Depends(vv1.editor)):
    c = await pdf1.cand(cid)
    j = await job(c["job_id"])
    upd = {}
    for k, v in b.model_dump(exclude_unset=True).items():
        if k == "space_id" and v:
            await check_space(j, v)
        upd[f"pdf2_pick.{k}"] = (" ".join(v.split()) if isinstance(v, str) else v) if k != "size" else ({x: y for x, y in v.items() if y} if v else None)
    if upd:
        await db.pdf_candidates.update_one({"id": cid}, {"$set": upd})
    m = await mod1.model(j["pdf2"]["model_id"])
    return cand_out(await pdf1.cand(cid), j, await model_cats(m))


class AssignIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=1000)
    space_id: Optional[str] = None
    category: Optional[str] = Field(None, max_length=60)
    use_ai: bool = False


@router.post("/pdfs/{jid}/assign", summary="PDF2: bulk set space + category for chosen pictures (or accept their AI suggestions)")
async def assign(jid: str, b: AssignIn, user=Depends(vv1.editor)):
    j = await job(jid)
    if b.space_id:
        await check_space(j, b.space_id)
    n = 0
    if b.use_ai:
        async for c in db.pdf_candidates.find({"id": {"$in": b.ids}, "job_id": jid, "pdf2_ai": {"$ne": None}}, {"_id": 0, "id": 1, "pdf2_ai": 1}):
            ai, upd = c["pdf2_ai"], {}
            for k in ("category", "name", "size"):
                if ai.get(k):
                    upd[f"pdf2_pick.{k}"] = ai[k]
            if upd:
                n += (await db.pdf_candidates.update_one({"id": c["id"]}, {"$set": upd})).modified_count
        return {"updated": n}
    upd = {**({"pdf2_pick.space_id": b.space_id} if b.space_id else {}), **({"pdf2_pick.category": " ".join(b.category.split())} if b.category else {})}
    if not upd:
        raise AppError(400, "Choose a space or a category")
    r = await db.pdf_candidates.update_many({"id": {"$in": b.ids}, "job_id": jid}, {"$set": upd})
    return {"updated": r.modified_count}


class AddIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=1000)


async def picture(c):
    data, _ = await run_in_threadpool(get_object, c["paths"]["original"])
    if c.get("crop"):
        data = await run_in_threadpool(pdf1.cropped, data, c["crop"])
    return data


@router.post("/pdfs/{jid}/add", summary="PDF2: 'Add N as products / patterns' — once, into the chosen space / category, each labelled 'PDF name · p.N'; duplicates and limits refused")
async def add(jid: str, b: AddIn, user=Depends(vv1.editor)):
    j = await job(jid)
    if j["status"] != "done" or pdf1.job_out(j)["expired"]:
        raise AppError(409, "This PDF's review set is not open")
    m = await mod1.model(j["pdf2"]["model_id"])
    cats = await model_cats(m)
    ids = list(dict.fromkeys(b.ids))
    cs = {c["id"]: c async for c in db.pdf_candidates.find({"id": {"$in": ids}, "job_id": jid}, {"_id": 0})}
    if len(cs) != len(ids):
        raise AppError(404, "Some of the chosen pictures are not in this PDF — nothing was added")
    mine = [cid for cid in ids if (await db.pdf_candidates.update_one({"id": cid, "status": {"$nin": ["added", "adding"]}}, {"$set": {"status": "adding", "was": cs[cid]["status"]}})).modified_count]
    refused = [{"id": cid, "page": cs[cid]["page"], "reason": "Already added"} for cid in ids if cid not in mine]
    groups = {}
    for cid in mine:
        e = effective(cs[cid], j, cats)
        if j["pdf2"]["target"] not in ("patterns", "boards") and not e["category"]:
            refused.append({"id": cid, "page": cs[cid]["page"], "reason": "Choose a category"})
            continue
        groups.setdefault((e["space_id"], e["category"] if j["pdf2"]["target"] not in ("patterns", "boards") else None), []).append((cid, e))
    added, done, limit_msg = 0, set(), None
    try:
        for (sid, cat_name), rows in groups.items():
            s = space_of(m, sid)
            pics = []
            for cid, e in rows:
                c = cs[cid]
                origin = {"from_pdf": f"{label_of(j)}{c['page']}", "pdf_job": jid, "pdf_page": c["page"], "pdf_candidate": cid}
                pics.append((f"{j['title']} p{c['page']}", await picture(c), {**origin, **({"name": e["name"] or ""} if cat_name else {"title": e["name"] or ""}),
                                                                             **({k: (e["size"] or {}).get(k) for k in ("w", "d", "h")} if cat_name else {})}))
            if j["pdf2"]["target"] == "boards":  # IND4: ticked pictures / whole pages → boards of the space, in page order (20 per space)
                import ind4
                rows = sorted(rows, key=lambda r: (cs[r[0]]["page"], cs[r[0]].get("order", 0)))
                pics = [(f"{j['title']} p{cs[cid]['page']}", await picture(cs[cid]), {"from_pdf": f"{label_of(j)}{cs[cid]['page']}", "pdf_job": jid, "pdf_page": cs[cid]["page"],
                                                                                      "pdf_candidate": cid, "title": e["name"] or ""}) for cid, e in rows]
                out = await ind4.add_items(pics, m, s, user, f" from {j['name']}")
                order = [cid for cid, _ in rows]
                limit_msg = out.get("limit_message") or limit_msg
            elif cat_name is None:
                have = (await pat1.space_sets(m)).get(sid, [])
                shas = {x.get("sha") async for x in db.vv_items.find({"id": {"$in": [p["id"] for p in have]}}, {"_id": 0, "sha": 1})}
                fresh = []
                for (cid, _), p in zip(rows, pics):
                    h = hashlib.sha256(p[1]).hexdigest()
                    if h in shas:
                        refused.append({"id": cid, "page": cs[cid]["page"], "reason": f"Already in {s['name']}"})
                    else:
                        shas.add(h)
                        fresh.append((cid, p))
                out = await pat1.add_items([p for _, p in fresh], {"owner_kind": "model", "owner_id": m["id"], "space_id": sid, "space_key": key(s["name"])}, pat1.MAX - len(have),
                                           user, m["site_id"], m["tower_id"], s["name"])
                order = [cid for cid, _ in fresh]
            else:
                c = next((x for x in cats.get(sid, []) if x["cat_key"] == key(cat_name)), None)
                if not c:
                    await prod1.add_cats({"owner_kind": "model", "owner_id": m["id"], "space_id": sid, "space_key": key(s["name"])}, [cat_name], user, m["site_id"], m["tower_id"],
                                         f"{m['name']} · {s['name']}")
                    cats = await model_cats(m)
                    c = next(x for x in cats.get(sid, []) if x["cat_key"] == key(cat_name))
                out = await prod1.add_pictures(c, pics, user, label=f" from {j['name']}")
                order = [cid for cid, _ in rows]
            for cid, iid in zip(order, out["slots"]):
                if iid:
                    await db.pdf_candidates.update_one({"id": cid}, {"$set": {"status": "added", "item_id": iid, "added_at": now_iso()}})
                    done.add(cid)
            refused += [{"id": order[r["slot"]], "page": cs[order[r["slot"]]]["page"], "reason": r["reason"]} for r in out["refused"]]
            added += out["added"]
    finally:
        for cid in mine:
            if cid not in done:
                await db.pdf_candidates.update_one({"id": cid, "status": "adding"}, {"$set": {"status": cs[cid]["status"]}})
    what = j["pdf2"]["target"] if j["pdf2"]["target"] in ("patterns", "boards") else "products"
    return {"added": added, "as": what, "refused": refused, **({"limit_message": limit_msg} if limit_msg else {})}


@router.post("/pdfs/{jid}/pages/{n}/reread", summary="FIX1: Re-read page — rebuild only this page's pictures (ones already added stay)")
async def reread_page(jid: str, n: int, user=Depends(vv1.editor)):
    j = await job(jid)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    if not 1 <= n <= (j.get("pages") or 0):
        raise AppError(404, "No such page")
    p = await asyncio.create_subprocess_exec("nice", "-n", "10", sys.executable, os.path.join(pdf1.HERE, "pdf1_worker.py"), "--reread", jid, str(n), cwd=pdf1.HERE,
                                             stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)  # REL2: its own process, so OCR memory never sits in the API
    out, _ = await p.communicate()
    if p.returncode != 0:
        raise AppError(503, "Re-reading this page stopped — the server ran short of memory. Try again in a minute.", code="reread_failed")
    found = json.loads(out.decode().strip().splitlines()[-1])["photos"]
    await vv1.log(j["site_id"], "pdf", f"Re-read page {n} of {j['name']}", user, j["tower_id"], model_id=j["pdf2"]["model_id"])
    return {"page": n, "photos": found}


class BoxIn(BaseModel):
    box: List[float] = Field(min_length=4, max_length=4)


@router.post("/pdfs/candidates/{cid}/box", summary="PDF power-up: drag to fix a picture's box on its page (fractions of the page as shown) — the picture is cut again from the page image; Undo keeps the old one")
async def set_box(cid: str, b: BoxIn, user=Depends(vv1.editor)):
    c = await pdf1.cand(cid)
    j = await job(c["job_id"])
    if j["status"] != "done" or pdf1.job_out(j)["expired"]:
        raise AppError(409, "This PDF's review set is not open")
    if c["status"] == "added" or c["kind"] != "embedded":
        raise AppError(409, "This picture is already added")
    x0, y0, x1, y1 = b.box
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1) or x1 - x0 < 0.02 or y1 - y0 < 0.02:
        raise AppError(400, "The box must sit inside the page")
    render = await db.pdf_candidates.find_one({"job_id": j["id"], "page": c["page"], "kind": "page"}, {"_id": 0, "paths": 1, "w": 1, "h": 1})
    if not render:
        raise AppError(409, "This page has no page image to cut from — use Crop instead")
    was = {k: c.get(k) for k in ("paths", "crop", "pbox", "w", "h")}
    box = [round(v, 4) for v in b.box]
    await db.pdf_candidates.update_one({"id": cid}, {"$set": {"paths": render["paths"], "crop": {"x": box[0], "y": box[1], "w": box[2] - box[0], "h": box[3] - box[1]}, "pbox": box,
                                                              "w": int((box[2] - box[0]) * (render.get("w") or 1240)), "h": int((box[3] - box[1]) * (render.get("h") or 1754))},
                                                     "$push": {"box_history": {"$each": [was], "$slice": -10}}})
    m = await mod1.model(j["pdf2"]["model_id"])
    return cand_out(await pdf1.cand(cid), j, await model_cats(m))


@router.post("/pdfs/candidates/{cid}/box/undo", summary="PDF power-up: Undo the last box change of a picture")
async def undo_box(cid: str, user=Depends(vv1.editor)):
    c = await pdf1.cand(cid)
    j = await job(c["job_id"])
    hist = c.get("box_history") or []
    if not hist:
        raise AppError(409, "Nothing to undo")
    await db.pdf_candidates.update_one({"id": cid}, {"$set": hist[-1], "$pop": {"box_history": 1}})
    m = await mod1.model(j["pdf2"]["model_id"])
    return cand_out(await pdf1.cand(cid), j, await model_cats(m))


# ---------- Improve with AI ----------
@router.get("/pdfs/{jid}/ai", summary="PDF2: Improve with AI — estimate (calls, dollars, cap $0.50) and the last run's state; nothing runs from here")
async def ai_estimate(jid: str, user=Depends(vv1.editor)):
    j = await job(jid)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    return {"estimate": await pdf3_vision.estimate(j), "state": j["pdf2"].get("ai")}


@router.post("/pdfs/{jid}/ai/run", summary="PDF2 + power-up: run Improve with AI (Gemini 3 Flash vision per page; pages below 60 % confidence → Claude Opus 5.5) — only on tap; stops before passing $0.50 for this PDF and keeps partial results")
async def ai_run(jid: str, user=Depends(vv1.editor)):
    j = await job(jid)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    import paid_ai
    if not await paid_ai.is_on("pdf2"):  # FIX1: Owner switch; no call is made
        raise AppError(423, "AI is switched off by the Owner", code="paused")
    if not os.environ.get("EMERGENT_LLM_KEY"):
        raise AppError(503, "The AI key is missing — ask support to check the Universal Key", code="no_key")
    if (j["pdf2"].get("ai") or {}).get("status") == "running" and jid in _tasks and not _tasks[jid].done():
        raise AppError(409, "Improve with AI is already running for this PDF")
    if await pdf2_ai.spent_on(jid) >= pdf2_ai.CAP - 0.005:
        raise AppError(409, f"Stopped at ${pdf2_ai.CAP:.2f} for this PDF")
    _tasks[jid] = asyncio.get_running_loop().create_task(pdf3_vision.run(jid, user))
    await vv1.log(j["site_id"], "pdf", f"Improve with AI started on {j['name']}", user, j["tower_id"], model_id=j["pdf2"]["model_id"])
    return {"state": {"status": "running"}}
