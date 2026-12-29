"""FM5: private family share links (7 days, revocable, WhatsApp tap only — no API) and staff-only meeting notes that go to the Timeline. No prices anywhere here."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

import selection as SEL
from core import AppError, db, now_iso
from families import front, get_family, log

router = APIRouter(prefix="/api", tags=["FM5 share + notes"])
DAYS = 7
GONE = "This link is no longer active. Ask the studio for a new one."


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()  # only the hash is stored


class NewShare(BaseModel):
    unit_id: Optional[str] = None


class Note(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    unit_id: Optional[str] = None


def row(s):
    live = not s.get("revoked_at") and s["expires_at"] > now_iso()
    return {"id": s["id"], "unit_id": s.get("unit_id"), "flat": s.get("flat"), "created_at": s["created_at"], "created_by": s["created_by"],
            "expires_at": s["expires_at"], "revoked_at": s.get("revoked_at"), "status": "Active" if live else ("Revoked" if s.get("revoked_at") else "Expired"), "opens": s.get("opens", 0)}


@router.post("/families/{fid}/shares", summary="Create a private 7-day share link of the family's loved designs and hearted pictures (no prices); the token is shown once")
async def create_share(fid: str, b: NewShare, user=Depends(front)):
    import pre5
    f = await get_family(fid)
    uid = b.unit_id or ((f.get("flats") or [{}])[0]).get("unit_id")
    if uid and await pre5.is_vv(uid):  # PRE5: a VV flat shares its confirmed book (no flat type needed)
        import present2
        nm = await present2.names(uid)
        c = {"u": {"id": uid}, "flat": {"label": " · ".join(x for x in (nm.get("tower"), nm.get("code")) if x)}}
    else:
        c = await SEL.context(fid, b.unit_id)
    token = secrets.token_urlsafe(24)
    exp = (datetime.now(timezone.utc) + timedelta(days=DAYS)).isoformat()
    s = {"id": uuid.uuid4().hex[:12], "token_hash": digest(token), "family_id": fid, "unit_id": c["u"]["id"], "flat": c["flat"]["label"],
         "created_at": now_iso(), "created_by": user["name"], "expires_at": exp, "opens": 0}
    await db.share_links.insert_one(dict(s))
    await log(fid, user["name"], f"Shared a private summary link for {c['flat']['label']} (expires in {DAYS} days)")
    return {**row(s), "token": token, "path": f"/s/{token}"}


@router.get("/families/{fid}/shares", summary="Share links for this family (active, expired, revoked)")
async def list_shares(fid: str, user=Depends(front)):
    await get_family(fid)
    return {"shares": [row(s) async for s in db.share_links.find({"family_id": fid}, {"_id": 0}).sort("created_at", -1)]}


@router.post("/families/{fid}/shares/{sid}/revoke", summary="Revoke a share link at once")
async def revoke_share(fid: str, sid: str, user=Depends(front)):
    s = await db.share_links.find_one({"id": sid, "family_id": fid}, {"_id": 0})
    if not s:
        raise AppError(404, "No such share link")
    if not s.get("revoked_at"):
        s["revoked_at"] = now_iso()
        await db.share_links.update_one({"id": sid}, {"$set": {"revoked_at": s["revoked_at"], "revoked_by": user["name"]}})
        await log(fid, user["name"], f"Revoked the shared summary link for {s.get('flat')}")
    return row(s)


async def live(token):
    s = await db.share_links.find_one({"token_hash": digest(token)}, {"_id": 0})
    if not s or s.get("revoked_at") or s["expires_at"] <= now_iso():
        raise AppError(410, GONE, code="link_inactive")
    return s


async def picture_card(pid):
    p = await db.pictures.find_one({"id": pid}, {"_id": 0, "asset_id": 1, "display": 1, "credit": 1, "source": 1})
    if not p:
        return None
    return {"asset_id": p.get("asset_id"), "url": None if p.get("asset_id") else (p.get("display") or {}).get("card"),
            "credit": (p.get("credit") or {}).get("name"), "source": p.get("source")}


async def payload(s):
    import pre5
    if await pre5.is_vv(s["unit_id"]):  # PRE5: VV flats share their confirmed book; the list view stays empty
        import present2
        f = await db.projects.find_one({"id": s["family_id"]}, {"_id": 0, "name": 1})
        nm = await present2.names(s["unit_id"])
        name = ((f or {}).get("name") or "").replace(" family", "")
        return {"family": f"{name.split(' ')[-1] if name else 'Your'} family", "flat": nm.get("tower") or "", "project": nm.get("project"),
                "flat_type": None, "designs": [], "hearts": [], "homes": await home_hearts(s), "expires_at": s["expires_at"], "vv": True}
    c = await SEL.context(s["family_id"], s["unit_id"])
    sel, f = c["sel"], c["f"]
    loved = [k for k, v in (sel.get("reactions") or {}).items() if v == "love"]
    chosen = (sel.get("chosen") or {}).get("style_id")
    ids = list(dict.fromkeys(([chosen] if chosen else []) + loved + list(sel.get("compare") or [])))
    styles = {d["id"]: d async for d in db.indesign_styles.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1, "theme": 1, "hero": 1, "story": 1, "palette_named": 1})}
    designs = []
    for i in ids:
        d = styles.get(i)
        if d:
            designs.append({"id": i, "name": d["name"], "level": d["theme"].capitalize(), "chosen": i == chosen, "loved": i in loved,
                            "story": (d.get("story") or [""])[0], "palette": [p.get("hex") for p in d.get("palette_named") or [] if p.get("hex")][:6],
                            "image": await picture_card(d.get("hero"))})
    hearts = []
    for h in (sel.get("insp_hearts") or {}).values():
        img = await picture_card(h["picture_id"]) if h.get("picture_id") else ({"asset_id": h["asset_id"], "url": None} if h.get("asset_id") else None)
        hearts.append({"title": h.get("title") or "", "kind": h["kind"], "image": img})
    name = (f.get("name") or "").replace(" family", "")
    return {"family": f"{name.split(' ')[-1] if name else 'Your'} family", "flat": c["flat"]["label"], "project": (c["flat"].get("project") or {}).get("name"),
            "flat_type": (c["flat"].get("flat_type") or {}).get("bhk"), "designs": designs, "hearts": hearts, "expires_at": s["expires_at"]}


async def home_hearts(s):
    """HOME H2 REQ-3080: the family's hearted Home designs — picture, look name, space, colours. No prices, notes or staff fields."""
    import home2
    rows = [r async for r in db.card1_selections.find({"family_id": s["family_id"], "unit_id": s["unit_id"], "kind": "home"}, {"_id": 0, "key": 1, "room": 1, "title": 1, "asset_id": 1}).sort("at", 1)]
    hd = await home2.details([r["key"] for r in rows])
    return [{"title": r.get("title") or "Home design", "room": r.get("room"), "colours": [c["hex"] for c in (hd.get(r["key"]) or {}).get("colours") or []][:8],
             "image": {"asset_id": r["asset_id"], "url": None} if r.get("asset_id") else None} for r in rows]


def assets_of(p):
    return {x["image"]["asset_id"] for x in p["designs"] + p["hearts"] + p.get("homes", []) if x.get("image") and x["image"].get("asset_id")}


@router.get("/public/share/{token}", summary="Public share page data: loved designs and hearted pictures for one flat. No prices, no staff names, no quantities. 410 once expired or revoked")
async def public_share(token: str, response: Response):
    s = await live(token)
    await db.share_links.update_one({"id": s["id"]}, {"$inc": {"opens": 1}, "$set": {"last_open": now_iso()}})
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return await payload(s)


async def share_book(s):
    """BOOK1: the read-only book for this share link (shared short cache)."""
    import book1
    import pre5
    if await pre5.is_vv(s["unit_id"]):  # PRE5: the latest confirmed version's book, else "Your selections will appear here after confirmation"
        b, assets = await pre5.share_book(s["family_id"], s["unit_id"])
        return (None, b, assets)
    return await book1.cached(s["family_id"], s["unit_id"], 120)


@router.get("/public/share/{token}/book", summary="BOOK1: the read-only book 'Your beautiful home as imagined' for this share link. No prices, no staff names. 410 once expired or revoked")
async def public_share_book(token: str, response: Response):
    s = await live(token)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return (await share_book(s))[1]


@router.get("/public/share/{token}/media/{asset_id}", summary="An image on that share page (or its book; variant=large for the book) only, only while the link is live")
async def share_media(token: str, asset_id: str, variant: Literal["card", "large"] = "card"):
    from media import _serve
    s = await live(token)
    if asset_id not in assets_of(await payload(s)) and asset_id not in (await share_book(s))[2]:  # the list page's own pictures never depend on the book
        raise AppError(404, "Image not found")
    data, mime = await _serve(asset_id, variant)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "private, max-age=600", "X-Robots-Tag": "noindex", "X-Content-Type-Options": "nosniff"})


@router.post("/families/{fid}/notes", summary="Staff-only meeting note; saved to the family Timeline (never on the TV, the share page or a PDF)")
async def add_note(fid: str, b: Note, user=Depends(front)):
    await get_family(fid)
    text = b.text.strip()
    if not text:
        raise AppError(400, "Write a note first", fields=["text"])
    await log(fid, user["name"], f"Meeting note: {text}")
    return {"ok": True, "message": "Saved to Timeline"}
