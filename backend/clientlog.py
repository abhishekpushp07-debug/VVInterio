"""P0 (DRM1): client-side Refs. When a failure reaches the browser without the {error:{reference}} envelope (a proxy 502/504, a dropped
connection), the app makes an 8-character Ref, shows it in the message and logs it here with the URL and status, so staff can quote it."""
import logging
import re
from typing import Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from core import db, now_iso

router = APIRouter(prefix="/api/client-errors", tags=["client errors"])
log = logging.getLogger("vv.client")
REF = re.compile(r"^[0-9A-F]{8}$")


class ClientErrorIn(BaseModel):
    ref: str = Field(..., max_length=8)
    url: str = Field("", max_length=300)
    method: str = Field("", max_length=8)
    status: Optional[int] = None
    page: str = Field("", max_length=300)
    message: str = Field("", max_length=300)


@router.post("", summary="P0: log a client-made Ref for an envelope-less failure (proxy error / no reply) with its URL and status")
async def client_error(b: ClientErrorIn, request: Request):
    if not REF.match(b.ref):
        return {"ok": False}
    doc = {**b.model_dump(), "at": now_iso(), "ua": (request.headers.get("user-agent") or "")[:160]}
    log.warning("client Ref %s · %s %s → %s · page %s · %s", b.ref, b.method, b.url, b.status or "no reply", b.page, b.message)
    await db.client_errors.insert_one(dict(doc))
    return {"ok": True, "ref": b.ref}
