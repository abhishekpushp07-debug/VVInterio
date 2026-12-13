import os
import io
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

router = APIRouter(prefix="/api", tags=["Brand kit (cycle 8A)"])
owner = roles_only(["Owner"], "Only the owner can change the brand")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand_assets")
BAD = "Upload an SVG, or a PNG at least 512 px wide"
FIELDS = ("studio_name", "tagline", "address", "phone", "email", "gstin", "website", "signatory_name", "signatory_title")
DEFAULT = {"studio_name": "VV Interio", "tagline": "Interior design studio", "address": "", "phone": "", "email": "", "gstin": "", "website": "",
           "signatory_name": "", "signatory_title": "", "logo_light": None, "logo_dark": None}


async def brand():
    d = await db.brand.find_one({"id": "brand"}, {"_id": 0}) or {}
    return {**DEFAULT, **d}


def public(b):
    return {**{k: b[k] for k in ("studio_name", "tagline", "website")}, "logo": {v: {"url": f"/api/public/brand/logo/{v}", "uploaded": bool(b[f"logo_{v}"]),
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
    email: Optional[str] = Field(default=None, max_length=120)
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
        data, _ = await run_in_threadpool(get_object, lg["path"])
        return data, lg["mime"]
    return open(f"{ASSETS}/logo_{variant}.svg", "rb").read(), "image/svg+xml"


@router.get("/public/brand", summary="Public brand: studio name, tagline, website, logo URLs")
async def public_brand():
    return public(await brand())


@router.get("/public/brand/logo/{variant}", summary="Active logo (uploaded, else the interim vector monogram wordmark)")
async def public_logo(variant: str):
    if variant not in ("light", "dark"):
        raise AppError(404, "Logo variant is light or dark")
    data, mime = await logo_bytes(variant)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "public, max-age=60", "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "script-src 'none'"})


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
