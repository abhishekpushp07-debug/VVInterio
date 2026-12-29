"""HOME H1: the Owner switch "InDesign in meeting" (default OFF), the per-model Home link (the Owner's own design site, shown as published in a
frame), its Connected-check result + site-space → model-space matches, and the meeting resolver (mod1 pack hook + /home1/meetings/{sid}).
Also a TEST-ONLY VV Connect v1 sample site (synthetic canvas pictures) for checks — never linked from customer screens."""
import asyncio
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import List, Literal, Optional

import mod1
import vv1
from core import AppError, current_user, db, now_iso, owner_only
from routes_studio import roles_only
from sites import uid

router = APIRouter(prefix="/api", tags=["HOME1 Home chapter"])
owner = owner_only("Only the owner can change this switch")
viewer = roles_only(["Owner", "Designer", "Consultant", "Front desk"], "Only studio staff can see this")
editor = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can change the Home link")
BAD_LINK = "Paste the full https:// link of the Home site"
MAX_LEN = 2000


async def indesign_in_meeting() -> bool:
    return bool((await db.settings.find_one({"id": "home1"}, {"_id": 0, "indesign_in_meeting": 1}) or {}).get("indesign_in_meeting"))


@router.get("/home1/settings", summary="HOME1: is 'InDesign in meeting' on (default OFF)")
async def get_settings(user=Depends(current_user)):
    return {"indesign_in_meeting": await indesign_in_meeting()}


class SetIn(BaseModel):
    indesign_in_meeting: bool


@router.patch("/home1/settings", summary="HOME1 (Owner): show / hide the InDesign chapter in meetings — nothing in it is changed")
async def set_settings(b: SetIn, user=Depends(owner)):
    await db.settings.update_one({"id": "home1"}, {"$set": {"indesign_in_meeting": b.indesign_in_meeting, "by": user["name"], "at": now_iso()}}, upsert=True)
    return {"indesign_in_meeting": b.indesign_in_meeting}


def clean_link(raw):
    u = (raw or "").strip()
    if not u or len(u) > MAX_LEN or any(c.isspace() for c in u):
        raise AppError(400, BAD_LINK, fields=["url"])
    p = urlsplit(u)
    if p.scheme.lower() != "https" or not p.hostname or "." not in p.hostname or p.username or p.password:
        raise AppError(400, BAD_LINK, fields=["url"])
    origin = f"https://{p.hostname.lower()}" + (f":{p.port}" if p.port and p.port != 443 else "")
    return origin + (p.path or "/") + (f"?{p.query}" if p.query else "") + (f"#{p.fragment}" if p.fragment else ""), origin


WORDS_OFF = {"room", "and", "the", "area", "space", "rm"}


def words(name):
    return {w for w in re.findall(r"[a-z0-9]+", (name or "").lower().replace("&", " and ")) if w not in WORDS_OFF}


def auto_match(site_spaces, model_spaces):
    """Site space → model space by name: the same words first, then any shared word (e.g. "Living & Dining" → "Living room")."""
    out, used = {}, set()
    for exact in (True, False):
        for s in site_spaces:
            if s["id"] in out:
                continue
            sw = words(s["name"])
            for m in model_spaces:
                mw = words(m["name"])
                if m["id"] not in used and sw and (sw == mw if exact else sw & mw):
                    out[s["id"]] = m["id"]
                    used.add(m["id"])
                    break
    return out


async def _model(mid):
    m = await db.models.find_one({"id": mid, "deleted_at": None}, {"_id": 0})
    if not m:
        raise AppError(404, "That model isn't here any more")
    return m


async def _tower(tid):
    t = await db.towers.find_one({"id": tid}, {"_id": 0})
    if not t:
        raise AppError(404, "That tower isn't here any more")
    return t


async def _get(kind, oid):
    return await (_model(oid) if kind == "models" else _tower(oid))


async def tower_of(m):
    return await db.towers.find_one({"id": m.get("tower_id")}, {"_id": 0, "id": 1, "name": 1, "home_link": 1}) if m and m.get("tower_id") else None


def effective(m, t):
    """REQ-3082: the model's own Home link, else its tower's. Checks + space matches stay per model, against the link it uses."""
    own = (m or {}).get("home_link")
    if own:
        return {**own, "inherited": False}
    th = (t or {}).get("home_link")
    if not th:
        return None
    ht = m.get("home_tower") if (m.get("home_tower") or {}).get("url") == th["url"] else None
    chk = (ht or {}).get("check") or th.get("check")
    auto = auto_match((chk or {}).get("spaces") or [], m.get("spaces") or [])
    matches = {**auto, **((ht or {}).get("matches") or {})}
    return {**th, "check": chk, "matches": matches, "inherited": True, "tower_id": t["id"], "tower_name": t.get("name")}


def link_out(m, t=None, tower=False):
    if tower:
        h = (t or {}).get("home_link")
        if not h:
            return {"link": None}
        chk = h.get("check") or {}
        return {"link": {"url": h["url"], "origin": h["origin"], "by": h.get("by"), "at": h.get("at"), "inherited": False,
                         "check": {"connected": bool(chk.get("connected")), "checked_at": chk.get("checked_at"), "framable": chk.get("framable"), "features": chk.get("features") or [], "spaces": [{"id": s["id"], "name": s["name"], "match": None} for s in chk.get("spaces") or []]} if chk else None},
                "model_spaces": []}
    h = effective(m, t)
    spaces = sorted(m.get("spaces") or [], key=lambda s: s.get("order", 0))
    ms = [{"id": s["id"], "name": s["name"]} for s in spaces]
    tw = {"tower": {"id": t["id"], "name": t.get("name"), "has_link": bool(t.get("home_link"))}} if t else {}
    if not h:
        return {"link": None, "model_spaces": ms, **tw}
    chk = h.get("check") or {}
    matches = h.get("matches") or {}
    site = [{"id": s["id"], "name": s["name"], "match": matches.get(s["id"])} for s in chk.get("spaces") or []]
    return {"link": {"url": h["url"], "origin": h["origin"], "by": h.get("by"), "at": h.get("at"), "inherited": h["inherited"], "tower_name": h.get("tower_name"),
                     "check": {"connected": bool(chk.get("connected")), "checked_at": chk.get("checked_at"), "framable": chk.get("framable"), "features": chk.get("features") or [], "spaces": site} if chk else None},
            "model_spaces": ms, **tw}


async def out_for(kind, oid):
    if kind == "towers":
        return link_out(None, await _tower(oid), tower=True)
    m = await _model(oid)
    return link_out(m, await tower_of(m))


Kind = Literal["models", "towers"]


@router.get("/vv/{kind}/{oid}/home-link", summary="HOME1: a model's (own or its tower's) / a tower's Home link, Connected check and space matches")
async def get_link(kind: Kind, oid: str, user=Depends(viewer)):
    return await out_for(kind, oid)


class LinkIn(BaseModel):
    url: str = Field(max_length=4000)


def until():
    return (datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat()


async def _log(kind, x, what, user, prev, code):
    site = x.get("site_id")
    cid = uid()
    await vv1.log(site, code, f"{x['name']}: {what}", user, x.get("tower_id") if kind == "models" else x["id"], id=cid, coll=kind, oid=x["id"],
                  model_id=x["id"] if kind == "models" else None, prev=prev, undo_until=until())
    return cid


@router.put("/vv/{kind}/{oid}/home-link", summary="HOME1 (Owner / Designer): save or edit a model's or a tower's Home link (https only); Undo from History")
async def save_link(kind: Kind, oid: str, b: LinkIn, request: Request, user=Depends(editor)):
    url, origin = clean_link(b.url)
    import home6
    await home6.guard_link(url, request)  # H6 REQ-3148
    x = await _get(kind, oid)
    prev = x.get("home_link")
    keep = prev and prev.get("origin") == origin
    h = {"url": url, "origin": origin, "by": user["name"], "at": now_iso(), "check": (prev or {}).get("check") if keep else None, "matches": (prev or {}).get("matches") if keep else {}}
    await db[kind].update_one({"id": oid}, {"$set": {"home_link": h, "updated_at": now_iso(), "updated_by": user["name"]}})
    cid = await _log(kind, x, f"Home link {'changed' if prev else 'added'}", user, prev, "home_set")
    return {**await out_for(kind, oid), "undo_id": cid}


@router.delete("/vv/{kind}/{oid}/home-link", summary="HOME1 (Owner / Designer): delete a model's or tower's own Home link (Undo 10 s; History restore for 30 days)")
async def delete_link(kind: Kind, oid: str, user=Depends(editor)):
    x = await _get(kind, oid)
    if not x.get("home_link"):
        raise AppError(404, "There is no Home link to delete")
    await db[kind].update_one({"id": oid}, {"$set": {"home_link": None, "updated_at": now_iso(), "updated_by": user["name"]}})
    cid = await _log(kind, x, "Home link deleted", user, x["home_link"], "home_remove")
    return {"removed": True, "undo_id": cid}


async def _undo_link(x, user):
    await db[x.get("coll") or "models"].update_one({"id": x.get("oid") or x["model_id"]}, {"$set": {"home_link": x.get("prev")}})
    return {"message": "Home link restored" if x.get("prev") else "Home link removed"}


vv1.UNDO_HOOKS["home_set"] = _undo_link
vv1.UNDO_HOOKS["home_remove"] = _undo_link


class SpaceIn(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)


class CheckIn(BaseModel):
    url: str = Field(max_length=4000)
    connected: bool
    spaces: List[SpaceIn] = Field(default_factory=list, max_length=60)
    features: List[str] = Field(default_factory=list, max_length=10, description="Owner feedback #3: what the site's `ready` reported (open-space, theme, no-chrome)")


@router.put("/vv/{kind}/{oid}/home-link/check", summary="HOME1: save the Connected check result (from the page's hidden frame); models auto-match spaces by name")
async def save_check(kind: Kind, oid: str, b: CheckIn, user=Depends(editor)):
    x = await _get(kind, oid)
    t = await tower_of(x) if kind == "models" else x
    h = x.get("home_link") if kind == "towers" else effective(x, t)
    if not h or clean_link(b.url)[0] != h["url"]:
        raise AppError(409, "The Home link changed — check again")
    spaces = [s.model_dump() for s in b.spaces] if b.connected else []
    import home4
    feats = sorted({f for f in b.features if f in ("open-space", "theme", "no-chrome")}) if b.connected else []
    chk = {"connected": b.connected, "spaces": spaces, "checked_at": now_iso(), "framable": await home4.framable(h["url"]), "features": feats}  # H4 REQ-3102 / REQ-3127
    if kind == "towers":
        await db.towers.update_one({"id": oid}, {"$set": {"home_link.check": chk}})
        return await out_for(kind, oid)
    old = h.get("matches") or {}
    auto = auto_match(spaces, x.get("spaces") or [])
    matches = {s["id"]: old.get(s["id"], auto.get(s["id"])) for s in spaces} if spaces else old
    if h["inherited"]:
        await db.models.update_one({"id": oid}, {"$set": {"home_tower": {"url": h["url"], "check": chk, "matches": matches}}})
    else:
        await db.models.update_one({"id": oid}, {"$set": {"home_link.check": chk, "home_link.matches": matches}})
    return await out_for(kind, oid)


class MatchIn(BaseModel):
    site_space: str = Field(min_length=1, max_length=80)
    model_space: Optional[str] = None


async def remember_match(m, site_space, model_space):
    """Per model, against the link that model uses (its own, else its tower's)."""
    h = effective(m, await tower_of(m))
    if not h:
        return
    if h["inherited"]:
        ht = m.get("home_tower") if (m.get("home_tower") or {}).get("url") == h["url"] else {"url": h["url"], "check": h.get("check"), "matches": h.get("matches") or {}}
        await db.models.update_one({"id": m["id"]}, {"$set": {"home_tower": {**ht, "matches": {**(ht.get("matches") or {}), site_space: model_space}}}})
    else:
        await db.models.update_one({"id": m["id"], "home_link.url": h["url"]}, {"$set": {f"home_link.matches.{site_space}": model_space}})


@router.put("/vv/models/{mid}/home-link/match", summary="HOME1: change which model space a site space files under (saved per model)")
async def save_match(mid: str, b: MatchIn, user=Depends(editor)):
    m = await _model(mid)
    h = effective(m, await tower_of(m))
    if not h or not any(s["id"] == b.site_space for s in (h.get("check") or {}).get("spaces") or []):
        raise AppError(404, "That site space isn't in the last check")
    if b.model_space and not any(s["id"] == b.model_space for s in m.get("spaces") or []):
        raise AppError(400, "Pick one of this model's spaces")
    await remember_match(m, b.site_space, b.model_space)
    return await out_for("models", mid)


async def resolve(m):
    h = effective(m, await tower_of(m)) if m else None
    if not h:
        return None
    chk = h.get("check") or {}
    return {"url": h["url"], "origin": h["origin"], "model_id": m["id"], "connected": bool(chk.get("connected")), "inherited": h["inherited"], "blocked": chk.get("framable") is False,
            "spaces": chk.get("spaces") or [], "matches": h.get("matches") or {}}


async def pack_rows(u, m, out):
    out["home"] = await resolve(m)


mod1.PACK_HOOKS.append(pack_rows)


@router.get("/home1/meetings/{sid}", summary="HOME1: the meeting's Home site (the flat's model Home link) + whether InDesign shows")
async def meeting_home(sid: str, user=Depends(viewer)):
    return {"home": await resolve(await session_model(sid)), "indesign": await indesign_in_meeting()}


async def session_model(sid):
    s = await db.present_sessions.find_one({"id": sid}, {"_id": 0, "unit_id": 1})
    if not s:
        raise AppError(404, "Meeting not found")
    u = await db.units.find_one({"id": s.get("unit_id"), "vv1": True}, {"_id": 0, "model_id": 1}) if s.get("unit_id") else None
    return await db.models.find_one({"id": u["model_id"], "deleted_at": None, "archived": {"$ne": True}}, {"_id": 0}) if u and u.get("model_id") else None


TSITE = open(__file__.replace("home1.py", "home1_tsite.html")).read()


@router.get("/home1/tsite", response_class=HTMLResponse, include_in_schema=False)
async def tsite(request: Request):
    import home6
    home6.test_pages_on(request)  # H6 REQ-3149: preview only
    return HTMLResponse(TSITE, headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})


@router.get("/home1/tsite/hang", response_class=HTMLResponse, include_in_schema=False)
async def tsite_hang(request: Request):
    import home6
    home6.test_pages_on(request)
    await asyncio.sleep(40)  # TEST-ONLY: a Home link that never opens in time (15 s timeout check)
    return HTMLResponse("<!doctype html><title>late</title>")


@router.get("/home1/tsite/deny", response_class=HTMLResponse, include_in_schema=False)
async def tsite_deny(request: Request):
    import home6
    home6.test_pages_on(request)  # TEST-ONLY (HOME H4 REQ-3102): a Home link that refuses to be framed
    return HTMLResponse("<!doctype html><title>no frames</title><p>TEST-ONLY: this page refuses frames.</p>", headers={"X-Frame-Options": "DENY", "Cache-Control": "no-store"})
