"""PRE1 — Present 2.0 Welcome + Your home (REQ-1800..1809). Present 2.0's own module: resolves the flat's walkthrough for the meeting
(MOD1 pack: flat → model → tower → project; else the VV Experience Centre; else the existing welcome film) and the flat-only home details.
Read-only; no prices, no family contact data. Adapters: GET /api/present2/{sid}/welcome|home, and walk_for() used by the TV state."""
import re
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, Request

import mod1
import vv1
from core import AppError, db
from families import front, session
from public_site import exp_public, exp_scope, settings as settings_doc

router = APIRouter(prefix="/api/present2", tags=["PRE1 Present 2.0"])
EXP = re.compile(r"^/experience/([a-z0-9][a-z0-9-]{0,39})(?:/|$)")


def host_of(req):
    return (req.headers.get("x-forwarded-host") or req.headers.get("host") or "").split(",")[0].strip().lower().split(":")[0]


async def centre(req):
    e = exp_public(await settings_doc(), exp_scope(req))
    if e["mode"] in ("marine", "all"):
        return {"kind": "centre", "source": "centre", "auto": "/experience/marine/walk?auto=1", "gallery": "/experience/marine", "fallback": e.get("tour_url") or None,
                "label": "VV Experience Centre"}
    return None


def classify(url, req, fallback):
    """VV-hosted Experience → in-app viewer auto walk; external link → its auto-walk deep link (MOD1 MODES)."""
    p = urlparse(url)
    m = EXP.match(p.path or "")
    if m and (not p.netloc or p.hostname == host_of(req)):
        col = m.group(1)
        return {"kind": "vv", "auto": f"/experience/{col}/walk?auto=1", "gallery": f"/experience/{col}", "fallback": fallback}
    v = vv1.views(url)
    return {"kind": "external", "auto": v["auto_walk"], "gallery": v["gallery"], "fallback": None}


async def unit_pack(unit_id):
    try:
        return await mod1.pack(unit_id, {"role": "Owner"})
    except AppError:
        return None


async def walk_for(unit_id, req):
    """→ {kind vv|external|centre, source flat|model|tower|project|centre, auto, gallery, fallback} or None (keep the existing welcome film)."""
    e = exp_public(await settings_doc(), exp_scope(req))
    p = unit_id and await unit_pack(unit_id)
    w = p and p.get("walkthrough")
    if w and w.get("url"):
        return {**classify(w["url"], req, e.get("tour_url") or None), "source": w["source"]}
    return await centre(req)


async def names(unit_id):
    u = unit_id and await db.units.find_one({"id": unit_id}, {"_id": 0, "number": 1, "tower_id": 1, "site_id": 1, "floor": 1, "flat_type": 1})
    if not u:
        return {}
    t = await db.towers.find_one({"id": u.get("tower_id")}, {"_id": 0, "name": 1})
    s = await db.sites.find_one({"id": u.get("site_id")}, {"_id": 0, "name": 1})
    return {"code": u.get("number"), "tower": t and t["name"], "project": s and s["name"], "floor": vv1.floor_label(u.get("floor")), "flat_type": u.get("flat_type")}


async def unit_of(sid):
    s = await session(sid)
    f = await db.projects.find_one({"id": s["family_id"]}, {"_id": 0, "flats": 1}) if s.get("family_id") else None
    return s.get("unit_id") or ((f or {}).get("flats") or [{}])[0].get("unit_id")


@router.get("/{sid}/welcome", summary="PRE1: Welcome — project + tower names and the flat's resolved walkthrough (Auto walk); none → VV Experience Centre; else the welcome film")
async def welcome(sid: str, request: Request, user=Depends(front)):
    uid = await unit_of(sid)
    n = await names(uid)
    return {"project": n.get("project"), "tower": n.get("tower"), "walkthrough": await walk_for(uid, request)}


def ftin(m):  # MEAS1: same as the editor (lib/ftin.js) — 15′ 6″, and 14′ when no inches
    i = round(m / 0.0254)
    return f"{i // 12}′" + (f" {i % 12}″" if i % 12 else "")


async def spaces_of(uid):
    """VV model spaces for a flat: name + ft-in + metres (tablet Your home and the TV)."""
    p = uid and await unit_pack(uid)
    sp = []
    for s in ((p or {}).get("spaces") or {}).get("list") or []:
        f = 0.3048 if s.get("unit", "ft") == "ft" else 1
        lm, wm = (s.get("size_l") or 0) * f, (s.get("size_w") or 0) * f
        sp.append({"name": s["name"], "size": f"{ftin(lm)} × {ftin(wm)} · {lm:.2f} × {wm:.2f} m" if lm and wm else None})
    return p, sp


@router.get("/{sid}/home", summary="PRE1: Your home — only this flat: code, tower, floor, flat type, spaces (ft-in + m), plans, and its walkthrough on Gallery")
async def home(sid: str, request: Request, user=Depends(front)):
    uid = await unit_of(sid)
    n = await names(uid)
    p, sp = await spaces_of(uid)
    plans = {k: v and {"name": v.get("name"), "file": v.get("file"), "content_type": v.get("content_type"), "source": v.get("source")} for k, v in ((p or {}).get("plans") or {}).items()}
    return {**n, "spaces": sp, "plans": plans, "model": (p or {}).get("model") and p["model"]["name"], "walkthrough": await walk_for(uid, request)}
