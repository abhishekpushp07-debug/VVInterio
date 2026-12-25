import io
import logging
import os
import re
from typing import Optional

import pymupdf
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel, Field

from core import AppError, db, now_iso
from routes_studio import roles_only
from storage import get_object, put_object

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Brand kit (cycle 8A)"])
owner = roles_only(["Owner"], "Only the owner can change the brand")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand_assets")
BAD = "Upload an SVG, or a PNG at least 512 px wide"
FIELDS = ("studio_name", "tagline", "address", "phone", "whatsapp", "email", "map_url", "hours", "gstin", "website", "signatory_name", "signatory_title")
DEFAULT = {"studio_name": "VV Interio", "tagline": "Interior design studio", "address": "", "phone": "", "whatsapp": "", "email": "", "map_url": "", "hours": "", "gstin": "", "website": "",
           "signatory_name": "", "signatory_title": "", "logo_light": None, "logo_dark": None}


async def brand():
    d = await db.brand.find_one({"id": "brand"}, {"_id": 0}) or {}
    return {**DEFAULT, **d}


def contact(b):
    """WEB2: the website's contact lines, only those the Owner filled in (tel:, wa.me, mailto:, map link)."""
    digits = lambda v: re.sub(r"\D", "", v or "")  # noqa: E731
    ph, wa = digits(b.get("phone")), digits(b.get("whatsapp"))
    wa_n = (wa if len(wa) > 10 else "91" + wa) if len(wa) >= 10 else None
    out = {"phone": b.get("phone") or None, "tel": f"tel:+{ph if len(ph) > 10 else '91' + ph}" if len(ph) >= 10 else None,
           "whatsapp": f"https://wa.me/{wa_n}" if wa_n else None, "whatsapp_label": b.get("whatsapp") or None, "email": b.get("email") or None,
           "address": b.get("address") or None, "map_url": b.get("map_url") if (b.get("map_url") or "").startswith("https://") else None, "hours": b.get("hours") or None}
    return {k: v for k, v in out.items() if v}


def public(b):
    return {**{k: b[k] for k in ("studio_name", "tagline", "website")}, "vv_logo": bool((b.get("logo_dark") or {}).get("vv")),
            "mark": "/api/public/brand/mark", "logo": {v: {"url": f"/api/public/brand/logo/{v}", "uploaded": bool(b[f"logo_{v}"]),
                                                                                    "version": (b[f"logo_{v}"] or {}).get("at", "interim")} for v in ("light", "dark")}}


@router.get("/brand", summary="Brand kit (Owner): studio details, signatory, light + dark logo status")
async def get_brand(user=Depends(owner)):
    b = await brand()
    return {**b, **public(b)}


class BrandIn(BaseModel):
    studio_name: Optional[str] = Field(default=None, max_length=80)
    tagline: Optional[str] = Field(default=None, max_length=120)
    address: Optional[str] = Field(default=None, max_length=300)
    phone: Optional[str] = Field(default=None, max_length=40)
    whatsapp: Optional[str] = Field(default=None, max_length=40)
    email: Optional[str] = Field(default=None, max_length=120)
    map_url: Optional[str] = Field(default=None, max_length=500)
    hours: Optional[str] = Field(default=None, max_length=120)
    gstin: Optional[str] = Field(default=None, max_length=15)
    website: Optional[str] = Field(default=None, max_length=120)
    signatory_name: Optional[str] = Field(default=None, max_length=80)
    signatory_title: Optional[str] = Field(default=None, max_length=80)


@router.patch("/brand", summary="Owner edits studio details and signatory")
async def patch_brand(b: BrandIn, user=Depends(owner)):
    upd = {k: v.strip() for k, v in b.model_dump(exclude_none=True).items()}
    if "gstin" in upd:
        upd["gstin"] = upd["gstin"].upper()
    if upd.get("gstin") and not re.fullmatch(r"[0-9]{2}[A-Z0-9]{13}", upd["gstin"].upper()):
        raise AppError(400, "Enter a valid 15-character GSTIN")
    if upd.get("map_url") and not upd["map_url"].startswith("https://"):
        raise AppError(400, "Paste the map link starting with https://", fields=["map_url"])
    if upd.get("studio_name") == "":
        raise AppError(400, "Studio name is required")
    await db.brand.update_one({"id": "brand"}, {"$set": {**upd, "id": "brand", "updated_at": now_iso(), "updated_by": user["name"]}}, upsert=True)
    return await get_brand(user)


def check_logo(data: bytes, name: str):
    head = data[:2048].lstrip().lower()
    if name.lower().endswith(".svg") or head.startswith(b"<?xml") or head.startswith(b"<svg"):
        text = data.decode("utf-8", "ignore")
        if "<svg" not in text.lower() or re.search(r"<script|javascript:|\son\w+\s*=|<foreignobject", text, re.I):
            raise AppError(400, BAD)
        try:
            pymupdf.open("svg", data)
        except Exception:  # noqa: BLE001
            raise AppError(400, BAD)
        return "image/svg+xml", None, None
    try:
        im = Image.open(io.BytesIO(data))
        if im.format != "PNG":
            raise ValueError
    except Exception:  # noqa: BLE001
        raise AppError(400, BAD)
    if im.width < 512:
        raise AppError(400, BAD)
    return "image/png", im.width, im.height


@router.post("/brand/logo/{variant}", summary="Owner uploads the light or dark logo (SVG, or PNG ≥ 512 px wide) to object storage")
async def upload_logo(variant: str, file: UploadFile = File(...), user=Depends(owner)):
    if variant not in ("light", "dark"):
        raise AppError(404, "Logo variant is light or dark")
    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise AppError(413, "Logo must be 5 MB or smaller")
    if not data:
        raise AppError(400, BAD)
    mime, w, h = check_logo(data, file.filename or "")
    at = now_iso()
    path = f"brand/logo_{variant}_{at.replace(':', '').replace('.', '')}.{'svg' if mime.endswith('xml') else 'png'}"
    await run_in_threadpool(put_object, path, data, mime)
    await db.brand.update_one({"id": "brand"}, {"$set": {"id": "brand", f"logo_{variant}": {"path": path, "mime": mime, "w": w, "h": h, "at": at, "by": user["name"]}}}, upsert=True)
    return await get_brand(user)


@router.delete("/brand/logo/{variant}", summary="Owner removes an uploaded logo → back to the interim VV monogram")
async def remove_logo(variant: str, user=Depends(owner)):
    if variant not in ("light", "dark"):
        raise AppError(404, "Logo variant is light or dark")
    await db.brand.update_one({"id": "brand"}, {"$set": {f"logo_{variant}": None}}, upsert=True)
    return await get_brand(user)


async def logo_bytes(variant="light"):
    b = await brand()
    lg = b.get(f"logo_{variant}")
    if lg:
        try:
            data, _ = await run_in_threadpool(get_object, lg["path"])
            return data, lg["mime"]
        except Exception:  # noqa: BLE001 — REL3: a logo file that is gone falls back to the interim wordmark, never a 500
            log.warning("logo_%s unreadable: %s", variant, lg.get("path"))
    return open(f"{ASSETS}/logo_{variant}.svg", "rb").read(), "image/svg+xml"


@router.get("/public/brand", summary="Public brand: studio name, tagline, website, logo URLs")
async def public_brand():
    b = await brand()
    return {**public(b), "contact": contact(b)}


@router.get("/public/brand/logo/{variant}", summary="Active logo (uploaded, else the interim vector monogram wordmark)")
async def public_logo(variant: str, w: Optional[int] = None):
    if variant not in ("light", "dark"):
        raise AppError(404, "Logo variant is light or dark")
    data, mime = await logo_bytes(variant)
    data, mime = await run_in_threadpool(sized, data, mime, w)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "public, max-age=60", "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "script-src 'none'"})


# ---------- LIVE2: the VV Interio logo (black background) as the default brand ----------
VV_LOGO_URL = "https://customer-assets-lxgj4vgw.emergentagent.net/job_vv-interiors--7a7aqah4/artifacts/4f5b6c7cac27cc82_IMG-20261220-WA0214.jpg"
MARK_BOX = (300, 80, 1380, 720)  # house + "VV", above "INTERIO" and the tagline (on the 1599×1066 original)
FAVICONS = (32, 180, 512)


_SIZED = {}


def sized(data, mime, w):
    """WEB2: ?w=64…1024 → a right-sized WebP of the same logo (the web page stays light); SVG / no w → unchanged."""
    if not w or "svg" in (mime or ""):
        return data, mime
    w = max(64, min(int(w), 1024))
    key = (hash(data), w)
    if key not in _SIZED:
        im = Image.open(io.BytesIO(data))
        im = im.convert("RGBA") if im.mode in ("P", "LA", "RGBA") else im.convert("RGB")
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, "WEBP", quality=86)
        _SIZED[key] = b.getvalue()
    return _SIZED[key], "image/webp"


def _png(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def derive_vv(data):
    """Original → (full PNG, square mark PNG on black, {size: favicon PNG}). Never stretched: the mark is padded, not squeezed."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    sx, sy = im.width / 1599, im.height / 1066
    crop = im.crop(tuple(int(v * (sx if i % 2 == 0 else sy)) for i, v in enumerate(MARK_BOX)))
    side = max(crop.size)
    mark = Image.new("RGB", (side, side), (0, 0, 0))
    mark.paste(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    return _png(im), _png(mark.resize((512, 512), Image.LANCZOS)), {n: _png(mark.resize((n, n), Image.LANCZOS)) for n in FAVICONS}, im.size


def install_vv_sync(by):
    """Blocking: fetch the logo once, store full / mark / favicons (Supabase-first), make it the light + dark brand logo."""
    import hashlib
    import httpx
    import supa1
    b = _sync_db().brand.find_one({"id": "brand"}) or {}
    raw = httpx.get(VV_LOGO_URL, timeout=60, follow_redirects=True).content
    sha = hashlib.sha256(raw).hexdigest()
    if (b.get("vv_logo") or {}).get("sha") == sha and (b.get("logo_dark") or {}).get("vv"):
        return {"already": True, "sha": sha}
    full, mark, fav, (w, h) = derive_vv(raw)
    at = now_iso()
    put = lambda key, data: supa1.put_bytes(f"brand/vv/{sha[:12]}/{key}", data, "image/png", "brand")["path"]  # noqa: E731
    lg = {"path": put("full.png", full), "mime": "image/png", "w": w, "h": h, "at": at, "by": by, "vv": True}
    vv = {"sha": sha, "source": VV_LOGO_URL, "mark": put("mark.png", mark), "favicons": {str(n): put(f"favicon-{n}.png", d) for n, d in fav.items()}, "at": at, "by": by}
    _sync_db().brand.update_one({"id": "brand"}, {"$set": {"id": "brand", "logo_light": lg, "logo_dark": lg, "vv_logo": vv}}, upsert=True)
    return {"already": False, "sha": sha}


async def vv_logo_set():
    b = await brand()
    return bool((b.get("logo_dark") or {}).get("vv")) and bool(b.get("vv_logo"))


@router.post("/brand/logo-vv", summary="LIVE2 (Owner): use the VV Interio logo — fetched once, stored as the full logo, a square mark and favicons; becomes the light + dark brand logo")
async def use_vv_logo(user=Depends(owner)):
    r = await run_in_threadpool(install_vv_sync, user["name"])
    return {**r, "brand": public(await brand())}


async def _vv_file(key):
    b = await brand()
    vv = b.get("vv_logo")
    path = vv and (vv["mark"] if key == "mark" else vv["favicons"].get(key))
    if not path:
        if key == "mark":
            return await logo_bytes("dark")
        raise AppError(404, "No favicon yet")
    data, _ = await run_in_threadpool(get_object, path)
    return data, "image/png"


@router.get("/public/brand/mark", summary="LIVE2: the square brand mark (house + VV on black) for small places")
async def public_mark(w: Optional[int] = None):
    data, mime = await _vv_file("mark")
    data, mime = await run_in_threadpool(sized, data, mime, w)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "public, max-age=300"})


@router.get("/public/brand/favicon/{size}", summary="LIVE2: favicon PNG (32 / 180 / 512) made from the mark")
async def public_favicon(size: str):
    if size not in {str(n) for n in FAVICONS}:
        raise AppError(404, "Favicon sizes are 32, 180 and 512")
    data, mime = await _vv_file(size)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "public, max-age=3600"})


def mark_png_sync():
    """For PDF page headers / footers: the mark when the VV logo is set, else None (callers keep their old look)."""
    vv = (_sync_db().brand.find_one({"id": "brand"}) or {}).get("vv_logo")
    return get_object(vv["mark"])[0] if vv else None


def logo_pdf(data, mime):
    """Logo as a one-page vector PDF (SVG) or image PDF (PNG) for show_pdf_page."""
    if mime == "image/svg+xml":
        return pymupdf.open("pdf", pymupdf.open("svg", data).convert_to_pdf())
    im = pymupdf.open(stream=data, filetype="png")
    return pymupdf.open("pdf", im.convert_to_pdf())


_SYNC = {}


def _sync_db():
    if "db" not in _SYNC:
        import os
        from pymongo import MongoClient
        _SYNC["db"] = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    return _SYNC["db"]


def logo_png_sync(variant="light", width=900):
    """For reportlab PDFs (calculator estimate)."""
    b = _sync_db().brand.find_one({"id": "brand"}) or {}
    lg = b.get(f"logo_{variant}")
    if lg:
        data, mime = get_object(lg["path"])
    else:
        data, mime = open(f"{ASSETS}/logo_{variant}.svg", "rb").read(), "image/svg+xml"
    if mime == "image/png":
        return data
    pg = pymupdf.open("svg", data)[0]
    return pg.get_pixmap(matrix=pymupdf.Matrix(width / pg.rect.width, width / pg.rect.width), alpha=True).tobytes("png")
