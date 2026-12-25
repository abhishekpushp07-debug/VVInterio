"""WEB2 — public website lock-down + site imagery.
Closed for visitors (404, no data): societies, flat lookup / pages, look films / galleries, public inspiration, public designs (page + view).
Public images only for site imagery (db.assets.site_image); signed-in staff (and the paired TV for design pictures) keep their images."""
import re
import time

from fastapi import Request
from fastapi.responses import JSONResponse

from core import AppError, current_user, db

CLOSED = re.compile(r"^/api/public/(societies(/|$)|flat-lookup|flats/|looks/|inspiration(/|$)|designs/(?!picture/))")
OPEN_PAGES = ["/", "/process", "/why-vv", "/visit", "/book-visit", "/price-calculator", "/privacy", "/terms"]
CLOSED_PAGES = ["/homes", "/portfolio", "/inspiration", "/designs", "/films", "/f/", "/experience"]
_C = {"at": 0.0, "imgs": {}}


async def lockdown(request: Request, call_next):
    if CLOSED.match(request.url.path):
        return JSONResponse({"error": {"status": 404, "code": "not_found", "message": "Not found"}}, status_code=404)
    return await call_next(request)


async def site_images():
    """{tag: image} for the website (cached 60 s)."""
    if time.time() - _C["at"] > 60:
        out = {}
        async for a in db.assets.find({"site_image": True}, {"_id": 0, "id": 1, "site_tag": 1, "alt": 1, "width": 1, "height": 1}):
            i = a["id"]
            out[a["site_tag"]] = {"id": i, "src": f"/api/public/img/{i}/card", "large": f"/api/public/img/{i}/large", "thumb": f"/api/public/img/{i}/thumb",
                                  "alt": a.get("alt") or "", "w": a.get("width"), "h": a.get("height")}
        _C.update(at=time.time(), imgs=out)
    return _C["imgs"]


async def is_site(asset_id):
    return any(v["id"] == asset_id for v in (await site_images()).values())


async def staff(request: Request):
    try:
        await current_user(request)
        return True
    except AppError:
        return False


async def staff_or_tv(request: Request, token=None):
    if await staff(request):
        return True
    return bool(token and await db.tv_links.find_one({"token": token, "revoked": False}, {"_id": 1}))
