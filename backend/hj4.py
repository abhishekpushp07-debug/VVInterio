"""HJ4: Home Jewels upload — the Owner and Designers add their own jewels (pictures, or PDFs through the shared free PDF reader).
Behind the Owner switch settings.hj4.upload (default OFF: no tab, writes refused). Items are normal hj_items (source "upload"); Undo hides a batch, files stay."""
import asyncio
import hashlib
import io
import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Union

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import hj1
import hj2
import taxonomy
from core import AppError, db, now_iso
from pdf1_filters import dist

router = APIRouter(prefix="/api/hj4", tags=["Home Jewels upload (HJ4)"])
MAX_MB, MIN_SHORT, SMALL_SHORT, NEAR = 25, 600, 800, 6
IMG = {"image/jpeg": "image/jpeg", "image/png": "image/png", "image/webp": "image/webp", "image/heic": "heic", "image/heif": "heic"}
CREDIT = {"name": "VV Interio", "text": "VV Interio"}
LICENCE = {"code": "own", "label": "Own"}
TX2HJ = {"chandelier": "jhoomar", "pendant": "pendant", "table_lamp": "lamps", "floor_lamp": "lamps", "wall_art": "wall_art", "mirror": "mirrors", "vases": "vases",
         "baskets": "baskets", "planters": "planters", "clocks": "clocks", "sculptures": "bookends", "candles": "diyas", "frames": "frames", "rugs": "rugs"}
WORDS = [("sconce", "sconces"), ("wall light", "sconces"), ("urli", "brass_urli"), ("diya", "diyas"), ("candle", "diyas"), ("wall plate", "wall_plates"), ("plate", "wall_plates"),
         ("shelf", "wall_shelves"), ("niche", "wall_shelves"), ("macrame", "wall_hangings"), ("wall hanging", "wall_hangings"), ("bookend", "bookends"), ("showpiece", "bookends"),
         ("box", "boxes"), ("tray", "trays"), ("bowl", "trays"), ("dhurrie", "rugs"), ("rug", "rugs"), ("carpet", "rugs"), ("jhoomar", "jhoomar")]


def guess(text):
    """Free category guess from a file name / PDF words → (HJ key or None, confident)."""
    t = " ".join(re.sub(r"[_\-.]+", " ", (text or "").lower()).split())
    for w, key in WORDS:  # HJ's own words first (urli, diya, sconce …), then the shared taxonomy
        if re.search(rf"\b{w}s?\b", t):
            return key, True
    k = TX2HJ.get(taxonomy.of(t) or "")
    if k:
        return k, True
    for key, name, _ in hj1.CATS:
        if any(p and re.search(rf"\b{re.escape(p)}\b", t) for p in name.lower().replace("&", "/").split("/") for p in [p.strip()]):
            return key, True
    return None, False


def title_of(name):
    base = os.path.splitext(os.path.basename(name or ""))[0]
    base = re.sub(r"^(img|dsc|dscn|pxl|photo|image|whatsapp image|screenshot)(?=[_\s\d-]|$)", " ", base, flags=re.I)  # camera names carry no title
    return hj2.words_max(" ".join(re.sub(r"[_\-]+", " ", re.sub(r"\d{3,}", " ", base)).split()).capitalize(), 6)


# ---------- switch + roles ----------
async def is_on():
    return bool((await db.settings.find_one({"id": "hj4"}, {"_id": 0, "upload": 1}) or {}).get("upload"))


async def writer(user=Depends(hj1.reviewer)):
    if not await is_on():
        raise AppError(403, "Home Jewels upload is switched off by the Owner", code="hj4_off")
    return user


class SwitchIn(BaseModel):
    upload: bool


@router.get("/settings", summary="HJ4: is the Owner switch 'Home Jewels upload' on (Owner / Designer)")
async def get_settings(user=Depends(hj1.reviewer)):
    return {"upload": await is_on()}


@router.put("/settings", summary="HJ4 (Owner): turn 'Home Jewels upload' on or off — off hides the Upload tab and refuses its writes; nothing is deleted")
async def put_settings(b: SwitchIn, user=Depends(hj1.owner)):
    await db.settings.update_one({"id": "hj4"}, {"$set": {"upload": b.upload, "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return {"upload": b.upload}


# ---------- pictures ----------
def _read(data, mime):
    """bytes → (jpeg/png/webp bytes, mime, PIL image). ValueError when it isn't a supported picture."""
    if mime not in IMG:
        raise ValueError("type")
    if IMG[mime] == "heic":
        import pillow_heif
        pillow_heif.register_heif_opener()
        im = Image.open(io.BytesIO(data)).convert("RGB")
        b = io.BytesIO()
        im.save(b, "JPEG", quality=90)
        data, mime = b.getvalue(), "image/jpeg"
    im = Image.open(io.BytesIO(data))
    im.load()
    return data, mime, im


async def _file(f: UploadFile):
    data = await f.read()
    if len(data) > MAX_MB * 1024 * 1024:
        raise AppError(413, f"{f.filename} is bigger than {MAX_MB} MB", fields=["file"])
    return data, (f.content_type or "").lower()


async def inspect(data, mime, name):
    """The free checks behind every picture: quality, exact / near duplicate, guessed category, palette."""
    try:
        data, mime, im = await run_in_threadpool(_read, data, mime)
    except Exception:  # noqa: BLE001 — anything Pillow can't open
        return {"ok": False, "refused": f"{name} isn't a picture we can use — JPEG, PNG, WebP or HEIC"}
    w, h = im.size
    if min(w, h) < MIN_SHORT:
        return {"ok": False, "refused": f"Too small ({w}×{h}) — the short side must be at least {MIN_SHORT} px", "width": w, "height": h}
    from pdf1_filters import phash
    sha, ph = hashlib.sha256(data).hexdigest(), await run_in_threadpool(phash, im)
    same = await db.hj_items.find_one({"sha256": sha, "status": {"$in": hj2.LIVE + ["held"]}}, {"_id": 0, "id": 1, "status": 1})
    near = None
    if not same:
        async for r in db.hj_items.find({"status": {"$in": hj2.LIVE}, "phash": {"$ne": None}}, {"_id": 0, "id": 1, "phash": 1}):
            if dist(ph, r["phash"]) <= NEAR:
                near = r["id"]
                break
    cat, sure = guess(name)
    pal = await run_in_threadpool(lambda: hj2.palette(im))
    return {"ok": True, "data": data, "mime": mime, "sha": sha, "phash": ph, "width": w, "height": h, "small": min(w, h) < SMALL_SHORT,
            "duplicate": same and same["id"], "near": near, "category": cat, "confident": sure, "palette": pal, "title": title_of(name)}


def public(r):
    return {k: v for k, v in r.items() if k not in ("data", "mime", "sha", "phash")}


@router.post("/check", summary="HJ4: free pre-check of one picture before saving — quality, exact / near duplicate, guessed category, title and palette (nothing is stored)")
async def check(file: UploadFile = File(...), user=Depends(writer)):
    data, mime = await _file(file)
    r = public(await inspect(data, mime, file.filename))
    if r.get("duplicate"):
        r["duplicate_item"] = mine(await db.hj_items.find_one({"id": r["duplicate"]}, {"_id": 0, "ai": 0}))
    return r


def tags_of(category, raw):
    """Owner-chosen chips → HJ tags from the vocabularies (each chosen value must be in its list)."""
    tags, conf = {"category": category}, {"category": 1.0}
    for k in ("room", "style", "material", "placement", "size"):
        v = raw.get(k)
        if v in (None, "", []):
            tags[k] = [] if k in hj2.MULTI else None
            continue
        if k in hj2.MULTI:
            v = list(dict.fromkeys(str(x).strip().lower() for x in (v if isinstance(v, list) else [v])))
            if len(v) > hj2.MULTI[k]:
                raise AppError(422, f"Choose up to {hj2.MULTI[k]} for {k}", fields=[k])
        val = hj2._pick(v, k)
        if not val or (k in hj2.MULTI and len(val) != len(v)):
            raise AppError(422, f"'{v}' is not in the {k} list", fields=[k])
        tags[k], conf[k] = val, 1.0
    return tags, conf


async def _category(key):
    if not key:
        raise AppError(422, "Choose a category", fields=["category"])
    if not await db.hj_categories.find_one({"key": key, "excluded": None}, {"_id": 1}):
        raise AppError(422, f"'{key}' is not a Home Jewels category", fields=["category"])
    return key


async def save(r, category, tags_raw, title, brand, batch, user, origin):
    """One checked picture → stored (Supabase-first, derived like the other jewels) → an hj_items row. Owner: approved; Designer: ready."""
    import diskguard
    import hj3
    import media
    import supa1
    tags, conf = tags_of(category, tags_raw)
    tags["palette"] = r["palette"]
    await diskguard.wait("HJ4 upload")
    asset = await run_in_threadpool(media.make_asset, "hj", f"hj:upload:{r['sha'][:16]}", r["data"], r["mime"], {"title": title, "credit": CREDIT}, supa1.asset_put("hj"), 1600)
    if not await db.assets.find_one({"id": asset["id"]}, {"_id": 1}):
        await db.assets.insert_one(asset)
    owner = user["role"] == "Owner"
    at = now_iso()
    it = {"id": uuid.uuid4().hex, "category": category, "source": "upload", "source_id": r["sha"][:16], "source_url": None, "title": title, "jewel_title": hj2.words_max(title, 6),
          "description": "", "brand": (brand or "").strip()[:80] or None, "author": CREDIT["name"], "credit": CREDIT, "licence": LICENCE, "created_at": at,
          "status": "approved" if owner else "ready", "sha256": r["sha"], "phash": r["phash"], "asset_id": asset["id"], "width": r["width"], "height": r["height"],
          "tags": tags, "tag_conf": conf, "check_tags": False, "score": 20, "fit_score": 1.0, "small": r["small"], "batch": batch, "origin": origin,
          "uploaded_by": user["name"], "uploaded_role": user["role"], "uploaded_at": at, **({"approved_by": user["name"], "approved_at": at} if owner else {}),
          **({"uitest": True} if supa1.TEST.get() else {})}  # a local test request's jewels never reach a real meeting or bundle
    await db.hj_items.insert_one(dict(it))
    await hj2._audit([it["id"]], "upload", user, {"status": it["status"], "batch": batch, "category": category})
    hj3._CACHE["at"] = 0
    return it


def mine(i):
    return hj1.out(i) | {k: i.get(k) for k in ("tags", "jewel_title", "brand", "batch", "small", "uploaded_by", "uploaded_at", "origin", "undone")}


@router.post("/pictures", summary="HJ4: save one uploaded picture as a Home Jewel (category required; tags from the HJ lists; exact duplicates skipped, near ones need keep_near)")
async def picture(file: UploadFile = File(...), category: str = Form(""), tags: str = Form("{}"), title: str = Form(""), brand: str = Form(""),
                  batch: str = Form(...), keep_near: bool = Form(False), user=Depends(writer)):
    category = await _category(category)
    try:
        raw = json.loads(tags or "{}")
    except ValueError:
        raise AppError(422, "Tags couldn't be read", fields=["tags"])
    data, mime = await _file(file)
    r = await inspect(data, mime, file.filename)
    if not r["ok"]:
        raise AppError(422, r["refused"], fields=["file"])
    if r["duplicate"]:
        return {"skipped": "Already in Home Jewels", "open": r["duplicate"], "item": mine(await db.hj_items.find_one({"id": r["duplicate"]}, {"_id": 0, "ai": 0}))}
    if r["near"] and not keep_near:
        return {"near": r["near"], "message": "Looks like a jewel already in Home Jewels — Keep anyway?"}
    it = await save(r, category, raw, (title.strip() or r["title"] or "Home Jewel")[:80], brand, batch, user, {"file": file.filename})
    return {"added": mine(it), "small": r["small"]}


# ---------- PDFs (the shared free reader; place_kind "hj") ----------
@router.post("/pdfs", summary="HJ4: upload a catalogue PDF — the shared PDF reader (text, OCR for scanned pages, collage split) runs as a background job")
async def pdf_upload(file: UploadFile = File(...), batch: str = Form(...), user=Depends(writer)):
    import pdf1
    import supa1
    from storage import APP_NAME
    data = await file.read()
    if len(data) > 60 * 1024 * 1024:
        raise AppError(413, f"{file.filename} is bigger than 60 MB", fields=["file"])
    reason, pages = await run_in_threadpool(pdf1.inspect, data, file.filename or "catalogue.pdf")
    if reason:
        raise AppError(422, f"Couldn't read this PDF — {reason}", fields=["file"], code="unreadable")
    jid = f"pdf-{uuid.uuid4().hex[:12]}"
    st = await run_in_threadpool(supa1.put_bytes, f"hj4/pdf/{jid}/original.pdf", data, "application/pdf", "hj")
    at = datetime.now(timezone.utc)
    j = {"id": jid, "place_kind": "hj", "place_id": batch, "site_id": None, "tower_id": None, "name": file.filename, "title": os.path.splitext(file.filename or "PDF")[0][:80],
         "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "pages": pages, "page": 0,
         "pdf_path": st["path"] if "path" in st else f"{APP_NAME}/hj4/pdf/{jid}/original.pdf", "status": "queued", "error": None, "counts": None,
         "created_by": user["name"], "created_at": at.isoformat(), "expires_at": (at + timedelta(days=pdf1.KEEP_DAYS)).isoformat(), "archived_at": None,
         "pdf2": {"target": "sort", "hj4": batch}, **({"uitest": True} if supa1.TEST.get() else {})}
    await db.pdf_jobs.insert_one(dict(j))
    await pdf1.ensure()
    return {"job_id": jid, "pages": pages, "status": "reading"}


async def _job(jid):
    j = await db.pdf_jobs.find_one({"id": jid, "place_kind": "hj"}, {"_id": 0})
    if not j:
        raise AppError(404, "PDF not found")
    return j


_SIDE = {}


def side_captions(j, cands):
    """Free: for embedded photos with no caption above / below, the nearest typed text line in any direction (a caption beside the photo).
    Read once per PDF from its own text layer (scanned pages are already named by OCR)."""
    if j["id"] in _SIDE:
        return _SIDE[j["id"]]
    import fitz
    import pdf2_text
    from storage import get_object
    want = [c for c in cands if c["kind"] == "embedded" and not ((c.get("pdf2") or {}).get("name"))]
    out = {}
    if want:
        doc = fitz.open(stream=get_object(j["pdf_path"])[0], filetype="pdf")
        for n in {c["page"] for c in want}:
            page = doc[n - 1]
            boxes = {im["xref"]: im["bbox"] for im in page.get_image_info(xrefs=True) if im.get("xref")}
            lines = [(" ".join(sp["text"] for sp in ln["spans"]).strip(), ln["bbox"]) for bl in page.get_text("dict")["blocks"] if bl.get("type") == 0 for ln in bl["lines"]]
            lines = [(t, b) for t, b in lines if 3 <= len(t) <= 70 and re.search(r"[A-Za-z]{3}", t) and not pdf2_text.size_of(t) and not pdf2_text.SKIP_NAME.search(t)]
            for c in (c for c in want if c["page"] == n):
                box = c.get("bbox") or boxes.get(c.get("xref"))
                if not box:
                    continue
                x0, y0, x1, y1 = box
                gap = lambda b: max(0, b[0] - x1, x0 - b[2]) + max(0, b[1] - y1, y0 - b[3])  # noqa: E731 — 0 inside / touching
                best = min(lines, key=lambda tb: gap(tb[1]), default=None)
                if best and gap(best[1]) < 120 and not (best[1][1] < y0 and best[1][3] < y0 - 40 and best[1][0] < x0):  # not the page title far above
                    out[c["id"]] = best[0]
    _SIDE[j["id"]] = out
    return out


def _cand(c, names, side=None):
    import pdf2
    s, ai, pick = c.get("pdf2") or {}, c.get("pdf2_ai") or {}, c.get("hj4_pick") or {}
    beside = not s.get("name") and (side or {}).get(c["id"])
    s = {**s, "name": s.get("name") or beside}
    words = " ".join(x for x in (ai.get("category"), ai.get("name"), s.get("category"), s.get("name")) if x)
    cat, sure = guess(words)
    conf = pdf2.confidence(c)
    return {"id": c["id"], "page": c["page"], "thumb": f"/api/hj4/candidates/{c['id']}/thumb", "w": c.get("w"), "h": c.get("h"),
            "title": hj2.words_max(ai.get("name") or s.get("name") or "", 6), "category": cat, "category_name": names.get(cat), "confident": sure and (bool(beside) or conf is None or conf >= 0.6),
            "on": sure, "status": c["status"], "small": min(c.get("w") or 0, c.get("h") or 0) < MIN_SHORT, "jewel": c.get("hj4_item")}


@router.get("/pdfs/{jid}", summary="HJ4: a PDF's reader progress, then its review grid — each found picture with a suggested category, title and a tick")
async def pdf_status(jid: str, user=Depends(hj1.reviewer)):
    import pdf1
    j = await _job(jid)
    await pdf1.nudge({"id": jid})
    st = {"done": "review", "failed": "failed"}.get(j["status"], "reading")
    out = {"job_id": jid, "name": j["name"], "status": st, "page": j.get("page"), "pages": j.get("pages"), "ref": (j.get("error") or {}).get("ref") if isinstance(j.get("error"), dict) else jid[-8:].upper()}
    if st == "failed":
        out["message"] = f"Couldn't read this PDF · Ref {out['ref']}"
    if st == "review":
        names = {c["key"]: c["name"] for c in await db.hj_categories.find({"excluded": None}, {"_id": 0, "key": 1, "name": 1}).to_list(50)}
        cs = await db.pdf_candidates.find({"job_id": jid, "kind": "embedded", "status": {"$in": ["candidate", "added"]}}, {"_id": 0}).sort([("page", 1), ("id", 1)]).to_list(400)
        side = await run_in_threadpool(side_captions, j, cs)
        out["items"] = [_cand(c, names, side) for c in cs]
        if not out["items"]:
            out["message"] = "No pictures found in this PDF"
    return out


@router.post("/pdfs/{jid}/retry", summary="HJ4: run a PDF that couldn't be read again")
async def pdf_retry(jid: str, user=Depends(writer)):
    import pdf1
    j = await _job(jid)
    if j["status"] != "failed":
        raise AppError(409, "Only a stopped PDF can be run again")
    _SIDE.pop(jid, None)
    await db.pdf_jobs.update_one({"id": jid}, {"$set": {"status": "queued", "error": None, "page": 0, "counts": None, "finished_at": None}})
    await pdf1.ensure()
    return {"job_id": jid, "status": "reading"}


@router.get("/candidates/{cid}/thumb", summary="HJ4: a found picture of a Home Jewels PDF")
async def cand_thumb(cid: str, user=Depends(hj1.reviewer)):
    import pdf1
    from storage import get_object
    c = await db.pdf_candidates.find_one({"id": cid}, {"_id": 0})
    if not c or not await db.pdf_jobs.find_one({"id": c["job_id"], "place_kind": "hj"}, {"_id": 1}):
        raise AppError(404, "Picture not found")
    data, mime = await run_in_threadpool(get_object, c["paths"]["card"])
    if c.get("crop"):
        data, mime = await run_in_threadpool(pdf1.cropped, data, c["crop"]), "image/jpeg"
    return Response(data, media_type=mime, headers={"Cache-Control": "private, max-age=60"})


class PickIn(BaseModel):
    id: str
    category: str = ""
    tags: Dict[str, Union[str, List[str], None]] = {}
    title: str = Field("", max_length=80)
    keep_near: bool = False


class AddIn(BaseModel):
    items: List[PickIn] = Field(..., max_length=200)


@router.post("/pdfs/{jid}/add", summary="HJ4: 'Add N to Home Jewels' — the ticked pictures with their chosen category and tags (each once; quality + duplicate rules as for pictures)")
async def pdf_add(jid: str, b: AddIn, user=Depends(writer)):
    import pdf2
    j = await _job(jid)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    added, refused = [], []
    for p in b.items:
        c = await db.pdf_candidates.find_one_and_update({"id": p.id, "job_id": jid, "kind": "embedded", "status": {"$nin": ["added", "adding"]}}, {"$set": {"status": "adding"}})
        if not c:
            refused.append({"id": p.id, "reason": "Already added"})
            continue
        try:
            category = await _category(p.category)
            r = await inspect(await pdf2.picture(c), "image/jpeg", p.title or f"{j['name']} p{c['page']}")
            why = None if r["ok"] else r["refused"]
            why = why or (r["duplicate"] and "Already in Home Jewels") or (r["near"] and not p.keep_near and "Looks like a jewel already in Home Jewels")
            if why:
                refused.append({"id": p.id, "reason": why, "open": r.get("duplicate") or r.get("near")})
                await db.pdf_candidates.update_one({"id": p.id}, {"$set": {"status": c["status"]}})
                continue
            it = await save(r, category, p.tags, (p.title or r["title"] or "Home Jewel")[:80], None, j["place_id"], user, {"pdf": j["name"], "job_id": jid, "page": c["page"], "candidate": p.id})
        except AppError as e:
            await db.pdf_candidates.update_one({"id": p.id}, {"$set": {"status": c["status"]}})
            refused.append({"id": p.id, "reason": e.message})
            continue
        await db.pdf_candidates.update_one({"id": p.id}, {"$set": {"status": "added", "hj4_item": it["id"]}})
        added.append(mine(it))
    return {"added": added, "refused": refused, "batch": j["place_id"]}


@router.post("/pdfs/{jid}/ai", summary="HJ4: Read with AI — only on tap, behind the pdf2 switch, stops before $0.50 for this PDF (the existing Flash → Opus pipeline)")
async def pdf_ai(jid: str, user=Depends(writer)):
    import paid_ai
    import pdf2
    import pdf2_ai
    import pdf3_vision
    j = await _job(jid)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    if not await paid_ai.is_on("pdf2"):
        raise AppError(423, "AI is switched off by the Owner", code="paused")
    if not os.environ.get("EMERGENT_LLM_KEY"):
        raise AppError(503, "The AI key is missing — ask support to check the Universal Key", code="no_key")
    if await pdf2_ai.spent_on(jid) >= pdf2_ai.CAP - 0.005:
        raise AppError(409, f"Stopped at ${pdf2_ai.CAP:.2f} for this PDF")
    pdf2._tasks[jid] = asyncio.get_running_loop().create_task(pdf3_vision.run(jid, user))
    return {"state": {"status": "running"}}


# ---------- My uploads: list, edit, Undo / Restore per batch ----------
@router.get("/uploads", summary="HJ4: My uploads — uploaded jewels (search by title, brand or category) and the upload batches with Undo / Restore")
async def uploads(q: str = "", batch: Optional[str] = None, user=Depends(hj1.reviewer)):
    f = {"source": "upload", **({"batch": batch} if batch else {})}
    if q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        keys = [k for k, n, _ in hj1.CATS if re.search(re.escape(q.strip()), n, re.I)]
        f["$or"] = [{"title": rx}, {"jewel_title": rx}, {"brand": rx}, {"category": {"$in": keys}}]
    rows = await db.hj_items.find(f, {"_id": 0, "ai": 0}).sort("uploaded_at", -1).to_list(500)
    batches = {}
    async for i in db.hj_items.find({"source": "upload"}, {"_id": 0, "batch": 1, "status": 1, "undone": 1, "uploaded_at": 1, "uploaded_by": 1}).sort("uploaded_at", 1):
        b = batches.setdefault(i["batch"], {"batch": i["batch"], "n": 0, "undone": 0, "at": i["uploaded_at"], "by": i["uploaded_by"]})
        b["n"] += 1
        b["undone"] += 1 if i.get("undone") else 0
    return {"items": [mine(i) for i in rows], "batches": sorted(batches.values(), key=lambda b: b["at"], reverse=True)[:30]}


class EditIn(BaseModel):
    category: Optional[str] = None
    tags: Dict[str, Union[str, List[str], None]] = {}
    title: Optional[str] = Field(None, max_length=80)


@router.patch("/items/{iid}", summary="HJ4: edit an uploaded jewel's category, tags or title (the meeting chapter follows straight away)")
async def edit(iid: str, b: EditIn, user=Depends(writer)):
    import hj3
    i = await db.hj_items.find_one({"id": iid, "source": "upload"}, {"_id": 0})
    if not i:
        raise AppError(404, "Uploaded jewel not found")
    cat = await _category(b.category) if b.category is not None else i["category"]
    raw = {**{k: v for k, v in (i.get("tags") or {}).items() if k not in ("category", "palette")}, **b.tags}
    tags, conf = tags_of(cat, raw)
    tags["palette"] = (i.get("tags") or {}).get("palette")
    s = {"category": cat, "tags": tags, "tag_conf": conf, "check_tags": False, **({"title": b.title, "jewel_title": hj2.words_max(b.title, 6)} if b.title else {})}
    _, uid = await hj2._snapshot([iid])
    await db.hj_items.update_one({"id": iid}, {"$set": s})
    await hj2._audit([iid], "upload_edit", user, {"category": cat, "tags": {k: v for k, v in tags.items() if k != "palette"}}, uid)
    hj3._CACHE["at"] = 0
    return {"item": mine(await db.hj_items.find_one({"id": iid}, {"_id": 0})), "undo": uid}


async def _batch(bid, user):
    rows = await db.hj_items.find({"source": "upload", "batch": bid}, {"_id": 0, "id": 1, "status": 1, "undone": 1, "uploaded_by": 1}).to_list(1000)
    if not rows:
        raise AppError(404, "Upload not found")
    if user["role"] != "Owner" and any(r["uploaded_by"] != user["name"] for r in rows):
        raise AppError(403, "Only the Owner or the person who uploaded can change this upload")
    return rows


@router.post("/batches/{bid}/undo", summary="HJ4: Undo this upload — the batch's jewels are hidden as rejected (reason 'undone'); files are kept")
async def undo(bid: str, user=Depends(writer)):
    import hj3
    rows = [r for r in await _batch(bid, user) if not r.get("undone")]
    for r in rows:
        await db.hj_items.update_one({"id": r["id"]}, {"$set": {"status": "rejected", "reason_label": "undone", "undone": {"was": r["status"], "by": user["name"], "at": now_iso()}}})
    await hj2._audit([r["id"] for r in rows], "upload_undo", user, {"batch": bid})
    hj3._CACHE["at"] = 0
    return {"hidden": len(rows), "message": f"Upload undone — {len(rows)} {'jewel' if len(rows) == 1 else 'jewels'} hidden"}


@router.post("/batches/{bid}/restore", summary="HJ4: Restore an undone upload — each jewel gets back the status it had")
async def restore(bid: str, user=Depends(writer)):
    import hj3
    rows = [r for r in await _batch(bid, user) if r.get("undone")]
    full = await db.hj_items.find({"id": {"$in": [r["id"] for r in rows]}}, {"_id": 0, "id": 1, "undone": 1}).to_list(1000)
    for r in full:
        was = r["undone"]["was"]
        if was == "approved" and user["role"] != "Owner":
            was = "ready"
        await db.hj_items.update_one({"id": r["id"]}, {"$set": {"status": was}, "$unset": {"undone": "", "reason_label": ""}})
    await hj2._audit([r["id"] for r in full], "upload_restore", user, {"batch": bid})
    hj3._CACHE["at"] = 0
    return {"restored": len(full), "message": f"Restored {len(full)} {'jewel' if len(full) == 1 else 'jewels'}"}


async def _mine(iid, user):
    x = await db.hj_items.find_one({"id": iid, "source": "upload"}, {"_id": 0, "id": 1, "status": 1, "undone": 1, "uploaded_by": 1})
    if not x:
        raise AppError(404, "That upload isn't here any more")
    if user["role"] != "Owner" and x.get("uploaded_by") != user["name"]:
        raise AppError(403, "Only the Owner or the person who uploaded can change this upload")
    return x


@router.post("/items/{iid}/delete", summary="EDIT1: delete one uploaded jewel — the same soft 'undone' as Undo this upload (hidden from Studio lists + meetings; "
             "file kept; Restore any time; hearts and confirmed versions keep their frozen copy)")
async def delete_one(iid: str, user=Depends(writer)):
    import hj3
    x = await _mine(iid, user)
    if x.get("undone"):
        return {"deleted": 0, "message": "Already deleted"}
    await db.hj_items.update_one({"id": iid}, {"$set": {"status": "rejected", "reason_label": "undone", "undone": {"was": x["status"], "by": user["name"], "at": now_iso(), "one": True}}})
    await hj2._audit([iid], "upload_delete", user, {})
    hj3._CACHE["at"] = 0
    return {"deleted": 1, "message": "Jewel deleted"}


@router.post("/items/{iid}/restore", summary="EDIT1: restore one deleted jewel to the status it had")
async def restore_one(iid: str, user=Depends(writer)):
    import hj3
    x = await _mine(iid, user)
    if not x.get("undone"):
        return {"restored": 0, "message": "Nothing to restore"}
    was = x["undone"]["was"]
    if was == "approved" and user["role"] != "Owner":
        was = "ready"
    await db.hj_items.update_one({"id": iid}, {"$set": {"status": was}, "$unset": {"undone": "", "reason_label": ""}})
    await hj2._audit([iid], "upload_restore", user, {})
    hj3._CACHE["at"] = 0
    return {"restored": 1, "message": "Restored"}
