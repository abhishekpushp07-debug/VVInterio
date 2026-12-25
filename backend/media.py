import hashlib
import io
import threading
from collections import OrderedDict
from typing import Optional

from fastapi import APIRouter, Depends, Request, Response
from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from core import AppError, current_user, db, now_iso, stable_id
from storage import APP_NAME, get_object, put_object

VARIANTS = {"thumb": (320, 320, 66), "card": (640, 640, 70), "large": (1600, 1600, 82)}
EXT = {"image/webp": "webp", "image/jpeg": "jpg", "image/png": "png"}


def usable(a: dict) -> bool:
    """SHA dedupe guard: an asset is reused only if none of its files is a test fake:// file (outside a test request) and its original reads back."""
    import supa1
    ps = [v.get("path") or "" for v in (a.get("variants") or {}).values()]
    if not ps or a.get("gone") or (not supa1.TEST.get() and any(p.startswith("fake://") for p in ps)):
        return False
    try:
        get_object((a["variants"].get("original") or {}).get("path") or ps[0])
        return True
    except Exception:  # noqa: BLE001 — unreadable → treated as no match, stored fresh
        return False


async def reusable(q: dict):
    async for a in db.assets.find(q, {"_id": 0}).sort("created_at", -1).limit(5):
        if await run_in_threadpool(usable, a):
            return a
    return None


def make_asset(source: str, source_key: str, data: bytes, mime: str, meta: dict, put=None, derived: int | None = None, only_original: bool = False) -> dict:
    """Blocking: hash, derive, upload. Returns the asset document. STO3: derived files (HJ candidates, LIB1 crops) pass derived=<long side> —
    WebP only (thumb, card, large ≤ that side), no original; real uploads keep their original."""
    sha = hashlib.sha256(data).hexdigest()
    asset_id = stable_id("asset", source_key, sha)
    img = Image.open(io.BytesIO(data))
    img.load()
    img = ImageOps.exif_transpose(img)
    w, h = img.size
    base = f"{APP_NAME}/catalogue/{source}/{asset_id}"
    put = put or put_object  # SUPA1: VV module uploads pass supa1.asset_put → Supabase
    variants = {}
    if not derived:
        orig = put(f"{base}/original.{EXT.get(mime, 'bin')}", data, mime)
        variants["original"] = {"path": orig["path"], "w": w, "h": h, "bytes": len(data), "mime": mime, "store": "supabase" if orig["path"].startswith("sb://") else "emergent"}
    if only_original:  # DRM1: the original first; card / large / thumb follow in the background (readers fall back to the original until then)
        variants.update({k: {**variants["original"], "pending": True} for k in VARIANTS})
        return {"id": asset_id, "source": source, "source_key": source_key, "sha256": sha, "mime": mime, "width": w, "height": h, "variants": variants,
                "audience": "Private", "meta": meta, "status": "stored", "created_at": now_iso()}
    rgb = img.convert("RGB") if img.mode not in ("RGB", "RGBA") else img
    for name, (mw, mh, q) in ({**VARIANTS, "large": (derived, derived, 82)} if derived else VARIANTS).items():
        d = rgb.copy()
        d.thumbnail((mw, mh), Image.LANCZOS)
        buf = io.BytesIO()
        d.save(buf, "WEBP", quality=q, method=4)
        blob = buf.getvalue()
        res = put(f"{base}/{name}.webp", blob, "image/webp")
        variants[name] = {"path": res["path"], "w": d.size[0], "h": d.size[1], "bytes": len(blob), "mime": "image/webp", "store": "supabase" if res["path"].startswith("sb://") else "emergent"}
    if derived:
        variants["original"] = {**variants["large"], "derived": True}  # readers asking for the original get the large WebP
    return {"id": asset_id, "source": source, "source_key": source_key, "sha256": sha, "mime": mime,
            "width": w, "height": h, "variants": variants, "audience": "Private", "meta": meta,
            "status": "stored", "created_at": now_iso()}


class _LRU:
    def __init__(self, cap_bytes):
        self.cap, self.size, self.d, self.lock = cap_bytes, 0, OrderedDict(), threading.Lock()

    def get(self, k):
        with self.lock:
            v = self.d.get(k)
            if v:
                self.d.move_to_end(k)
            return v

    def drop(self, asset_id):  # LIVE1: a re-upload / undo replaced this asset's files
        with self.lock:
            for k in [k for k in self.d if k.startswith(f"{asset_id}/")]:
                self.size -= len(self.d.pop(k)[0])

    def put(self, k, v):
        with self.lock:
            if k in self.d:
                return
            self.d[k] = v
            self.size += len(v[0])
            while self.size > self.cap:
                _, old = self.d.popitem(last=False)
                self.size -= len(old[0])


cache = _LRU(160 * 1024 * 1024)
router = APIRouter(prefix="/api/media", tags=["media"])


public_router = APIRouter(prefix="/api/public/media", tags=["public calculator"])


@public_router.get("/{asset_id}/{variant}", summary="Public-safe image: only audience Public with confirmed rights (Own photo / CC0 / Licensed)")
async def public_media(asset_id: str, variant: str, request: Request):
    import web2
    if variant not in ("thumb", "card", "large"):
        raise AppError(404, "Image size not found")
    if not (await web2.is_site(asset_id) or (await web2.staff(request) and await db.assets.find_one({"id": asset_id, "audience": "Public", "rights": {"$in": ["Own photo", "CC0", "Licensed"]}}, {"_id": 1}))):
        raise AppError(404, "Image not found")  # WEB2: visitors get site imagery only
    data, mime = await _serve(asset_id, variant)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff"})


SIZES = (480, 960)  # INSP5: right-sized card images (?w=), made once from the large copy and stored through the adapter


@router.get("/{asset_id}/{variant}", summary="Private image derivative (session cookie required); ?w=480|960 → a right-sized card image, cached once")
async def media(asset_id: str, variant: str, w: Optional[int] = None, user=Depends(current_user)):
    if variant not in ("thumb", "card", "large", "original", "print"):
        raise AppError(404, "Image size not found")
    data, mime = await (_sized(asset_id, w) if w in SIZES else _serve(asset_id, variant))
    return Response(content=data, media_type=mime,
                    headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})


def _resize(data, w):
    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im).convert("RGB")
    if im.width > w:  # never upscaled
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=78, method=4)
    return buf.getvalue(), im.width, im.height


async def _sized(asset_id, w):
    key = f"{asset_id}/w{w}"
    hit = cache.get(key)
    if hit:
        return hit
    asset = await db.assets.find_one({"id": asset_id}, {"_id": 0, "variants": 1})
    if not asset:
        raise AppError(404, "Image not found")
    v = asset["variants"].get(f"w{w}")
    src = v or next((asset["variants"][k] for k in ("large", "original") if k in asset["variants"]), None)
    if not src:
        raise AppError(404, "Image not found")
    try:
        if v:
            data, _ = await run_in_threadpool(get_object, v["path"])
        else:
            raw, _ = await run_in_threadpool(get_object, src["path"])
            data, ww, hh = await run_in_threadpool(_resize, raw, w)
            import supa1
            path = (await run_in_threadpool(supa1.put_bytes, f"sized/{asset_id}/w{w}.webp", data, "image/webp", "media"))["path"]
            await db.assets.update_one({"id": asset_id}, {"$set": {f"variants.w{w}": {"path": path, "mime": "image/webp", "width": ww, "height": hh}}})
    except AppError:
        raise
    except Exception as e:
        raise _store_error(e)
    hit = (data, "image/webp")
    cache.put(key, hit)
    return hit


async def _serve(asset_id, variant):
    key = f"{asset_id}/{variant}"
    hit = cache.get(key)
    if not hit:
        asset = await db.assets.find_one({"id": asset_id}, {"_id": 0, "variants": 1})
        if not asset or variant not in asset["variants"]:
            raise AppError(404, "Image not found")
        v = asset["variants"][variant]
        try:
            data, _ = await run_in_threadpool(get_object, v["path"])
        except Exception as e:
            raise _store_error(e)
        hit = (data, v["mime"])
        if variant != "original" and not v.get("pending"):  # DRM1: an original standing in for a variant is not cached as that variant
            cache.put(key, hit)
    return hit


def _store_error(e):
    """REL3: a file that is gone is a 404 (the page shows its calm 'Picture missing' tile); only a store that can't answer is a 502."""
    import supa1
    return AppError(404, "Image not found") if isinstance(e, supa1.NotStored) else AppError(502, "The image store is not answering. Try again shortly")
