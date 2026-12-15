"""PRES1 — Start meeting (known flat or guest), film links ×3 levels, Your flat (films, live edits, 2D / 3D plans). Free: no AI anywhere."""
import re
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import families as FAM
from core import AppError, db, now_iso
from sites import uid

router = APIRouter(prefix="/api", tags=["PRES1 meetings"])
front, film_admin = FAM.front, FAM.film_admin
LEVELS = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe", "general": "General"}
KINDS = {"flat": 0, "flat_type": 1, "tower": 2, "project": 3}  # most specific first (REQ-750)
PLAN_MSG = "Upload a JPG, PNG, WebP or PDF up to 25 MB"
PLAN_MAX = 25 * 1024 * 1024
IMG = {"image/jpeg", "image/png", "image/webp"}
GUEST = "Guest meeting"


# ---------- start meeting (REQ-738..743) ----------
@router.get("/meetings/find", summary="Start meeting: find a family (name / phone / ref) or a flat (label) from our records")
async def find(q: str = "", user=Depends(front)):
    q = q.strip()
    if len(q) < 2:
        return {"families": [], "flats": []}
    rx = {"$regex": re.escape(q), "$options": "i"}
    digits = re.sub(r"\D", "", q)
    ors = [{"name": rx}, {"ref": rx}, {"flats.label": rx}] + ([{"family.mobile": {"$regex": re.escape(digits)}}] if len(digits) >= 4 else [])
    fams = [{"id": f["id"], "name": f["name"], "ref": f["ref"], "phone": FAM.mask(f["family"].get("mobile") or ""), "flats": [x["label"] for x in f.get("flats", [])]}
            async for f in db.projects.find({"kind": "family", "archived": {"$ne": True}, "$or": ors}, {"_id": 0, "id": 1, "name": 1, "ref": 1, "family.mobile": 1, "flats.label": 1}).limit(8)]
    flats = await flat_rows({"$or": [{"label": rx}, {"number": rx}]}, 8)
    return {"families": fams, "flats": flats}


async def flat_rows(q, limit=400):
    us = [u async for u in db.units.find({**q, "test_only": {"$ne": True}}, {"_id": 0, "id": 1, "label": 1, "site_id": 1, "tower_id": 1, "layout_id": 1, "floor": 1}).sort("label", 1).limit(limit)]
    sites = {s["id"]: s["name"] async for s in db.sites.find({"id": {"$in": list({u["site_id"] for u in us})}}, {"_id": 0, "id": 1, "name": 1})}
    towers = {t["id"]: t["name"] async for t in db.towers.find({"id": {"$in": list({u.get("tower_id") for u in us})}}, {"_id": 0, "id": 1, "name": 1})}
    fam, names = {}, {}
    async for f in db.projects.find({"kind": "family", "archived": {"$ne": True}, "flats.unit_id": {"$in": [u["id"] for u in us]}}, {"_id": 0, "id": 1, "name": 1, "flats.unit_id": 1}).sort("updated_at", -1):
        for x in f["flats"]:
            fam.setdefault(x["unit_id"], {"id": f["id"], "name": f["name"]})
            names.setdefault(x["unit_id"], []).append(f["name"])
    return [{"unit_id": u["id"], "label": u["label"], "project": sites.get(u["site_id"]), "tower": towers.get(u.get("tower_id")), "family": fam.get(u["id"]), "families": names.get(u["id"], []), "has_flat_type": bool(u.get("layout_id"))} for u in us]


@router.get("/meetings/projects", summary="Start meeting: projects → towers → flats")
async def projects(user=Depends(front)):
    return {"projects": [s async for s in db.sites.find({"archived": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1}).sort("name", 1)]}


@router.get("/meetings/projects/{sid}/towers", summary="Start meeting: towers of a project")
async def towers(sid: str, user=Depends(front)):
    return {"towers": [t async for t in db.towers.find({"site_id": sid}, {"_id": 0, "id": 1, "name": 1}).sort("name", 1)]}


@router.get("/meetings/projects/{sid}/flat-types", summary="Flat types of a project (film links)")
async def project_types(sid: str, user=Depends(front)):
    from mas1 import used_type_ids
    return {"flat_types": [{"id": x["id"], "name": f"{x.get('code') or x.get('key')} · {x['name']}"} async for x in db.layouts.find({"id": {"$in": list(await used_type_ids(sid))}}, {"_id": 0, "id": 1, "name": 1, "code": 1, "key": 1}).sort("key", 1)]}


@router.get("/meetings/towers/{tid}/flats", summary="Start meeting: flats of a tower")
async def tower_flats(tid: str, user=Depends(front)):
    return {"flats": await flat_rows({"tower_id": tid})}


class StartIn(BaseModel):
    family_id: Optional[str] = None
    unit_id: Optional[str] = None
    place: str = "Home"
    new_family: bool = False  # SIM2 "Present" → New family (name optional)
    name: Optional[str] = Field(None, max_length=80)


async def guest_family(user, place, unit_id=None):
    at = now_iso()
    flats = [await FAM.flat_brief(unit_id)] if unit_id else []
    doc = {"id": uid(), "kind": "family", "ref": await FAM.next_ref(), "name": GUEST, "guest": True, "status": "New", "archived": False,
           "family": {"name": "", "mobile": "", "city": "", "members": [], "language": "EN", "source": "Meeting", "budget_band": "", "move_in": "", "brief": "", "place": place, "consent_at": None},
           "flats": flats, "rooms": {}, "timeline": [], "created_by": user["name"], "created_at": at, "updated_at": at}
    await db.projects.insert_one(dict(doc))
    await FAM.log(doc["id"], user["name"], f"Guest meeting started ({place})" + (f" for {flats[0]['label']}" if flats else ""))
    return doc["id"]


@router.post("/meetings/start", summary="Start a meeting: a family / flat from our records, or a guest meeting with nothing required (Home / Office)")
async def start(b: StartIn, user=Depends(front)):
    if b.place not in ("Home", "Office"):
        raise AppError(400, "Choose Home or Office", fields=["place"])
    fid = b.family_id
    if b.new_family:
        fid = await guest_family(user, b.place, b.unit_id)
        if (b.name or "").strip():
            await db.projects.update_one({"id": fid}, {"$set": {"name": b.name.strip(), "guest": False, "family.name": b.name.strip()}})
    elif fid and b.unit_id:  # SIM2 "Present" → Choose family: the flat joins that family (its other flats and choices stay)
        fam = await db.projects.find_one({"id": fid, "kind": "family", "archived": {"$ne": True}}, {"_id": 0, "flats": 1})
        if not fam:
            raise AppError(404, "Family not found")
        if not any(x.get("unit_id") == b.unit_id for x in fam.get("flats") or []):
            await db.projects.update_one({"id": fid}, {"$push": {"flats": await FAM.flat_brief(b.unit_id)}, "$set": {"updated_at": now_iso()}})
    if not fid and b.unit_id:
        f = await db.projects.find_one({"kind": "family", "archived": {"$ne": True}, "flats.unit_id": b.unit_id}, {"_id": 0, "id": 1}, sort=[("updated_at", -1)])
        fid = f["id"] if f else await guest_family(user, b.place, b.unit_id)
    if not fid:
        fid = await guest_family(user, b.place)
    s = await FAM.start_present(fid, user)
    if s.get("chapter") != "welcome":  # Start meeting always opens on Welcome (a resumed meeting keeps everything else)
        await db.present_sessions.update_one({"id": s["id"]}, {"$set": {"chapter": "welcome"}, "$inc": {"seq": 1}})
        s = await FAM.session(s["id"])
    if b.unit_id and s.get("unit_id") != b.unit_id and any(x["unit_id"] == b.unit_id for x in (await FAM.get_family(fid)).get("flats", [])):
        await db.present_sessions.update_one({"id": s["id"]}, {"$set": {"unit_id": b.unit_id}})
        s["unit_id"] = b.unit_id
    import pres4
    await db.present_sessions.update_one({"id": s["id"]}, {"$set": {"show_prices": False}})  # PRES4 REQ-849: Show prices is OFF at the start of every meeting
    return await pres4.session_out({**s, "show_prices": False}, user)


class LinkIn(BaseModel):
    unit_id: str


@router.post("/present/{sid}/link-flat", summary="Inside a running meeting: bring the flat from our records — linked to this family, every choice kept (REQ-743)")
async def link_flat(sid: str, b: LinkIn, user=Depends(front)):
    s = await FAM.session(sid)
    if s.get("ended_at"):
        raise AppError(409, "This meeting has ended")
    f = await FAM.get_family(s["family_id"])
    if not any(x["unit_id"] == b.unit_id for x in f.get("flats", [])):
        fl = await FAM.flat_brief(b.unit_id)
        await db.projects.update_one({"id": f["id"]}, {"$push": {"flats": fl}, "$set": {"updated_at": now_iso()}})
        await FAM.ready_unit(b.unit_id)
        await FAM.log(f["id"], user["name"], f"Flat {fl['label']} linked during the meeting")
    await db.present_sessions.update_one({"id": sid}, {"$set": {"unit_id": b.unit_id}, "$inc": {"seq": 1}})
    import pres4
    return await pres4.session_out(await FAM.session(sid), user)


# ---------- film links (REQ-746..750) ----------
class FilmLinkIn(BaseModel):
    kind: str
    target_id: str
    level: str


def unit_query(links):
    by = {}
    for x in links:
        by.setdefault(x["kind"], []).append(x["target_id"])
    ors = [{"site_id": {"$in": by["project"]}}] if "project" in by else []
    ors += [{"tower_id": {"$in": by["tower"]}}] if "tower" in by else []
    ors += [{"layout_id": {"$in": by["flat_type"]}}] if "flat_type" in by else []
    ors += [{"id": {"$in": by["flat"]}}] if "flat" in by else []
    return {"$or": ors} if ors else None


async def target_label(kind, tid):
    if kind == "project":
        s = await db.sites.find_one({"id": tid}, {"_id": 0, "name": 1})
        return s and s["name"]
    if kind == "tower":
        t = await db.towers.find_one({"id": tid}, {"_id": 0, "name": 1, "site_id": 1})
        s = t and await db.sites.find_one({"id": t["site_id"]}, {"_id": 0, "name": 1})
        return t and f"{(s or {}).get('name', '')} · {t['name']}"
    if kind == "flat_type":
        lay = await db.layouts.find_one({"id": tid}, {"_id": 0, "name": 1, "code": 1, "key": 1, "site_id": 1})
        s = lay and await db.sites.find_one({"id": lay.get("site_id")}, {"_id": 0, "name": 1})
        return lay and f"{(s or {}).get('name', '')} · {lay.get('code') or lay.get('key')} {lay['name']}"
    u = await db.units.find_one({"id": tid}, {"_id": 0, "label": 1, "site_id": 1})
    s = u and await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "name": 1})
    return u and f"{(s or {}).get('name', '')} · Flat {u['label']}"


async def plays_for(film_id):
    links = [x async for x in db.film_links.find({"film_id": film_id}, {"_id": 0, "kind": 1, "target_id": 1})]
    q = unit_query(links)
    return await db.units.count_documents({**q, "test_only": {"$ne": True}}) if q else 0  # real flats only (test fixtures left out, like the Start meeting finder)


async def links_out(film_id):
    out = []
    async for x in db.film_links.find({"film_id": film_id}, {"_id": 0}).sort("created_at", 1):
        out.append({**x, "label": await target_label(x["kind"], x["target_id"]) or "(removed)", "level_label": LEVELS[x["level"]]})
    return {"links": out, "plays_for": await plays_for(film_id)}


@router.get("/films/{fid}/links", summary="Owner / Designer: where a film plays (projects, towers, flat types, single flats) with its level, and 'Plays for N flats'")
async def get_links(fid: str, user=Depends(film_admin)):
    return await links_out(fid)


@router.post("/films/{fid}/links", summary="Owner / Designer: link a film to a project / tower / flat type / single flat at one level (Minimal, Modern, Luxe or General)")
async def add_link(fid: str, b: FilmLinkIn, user=Depends(film_admin)):
    if not await db.films.find_one({"id": fid, "archived": False}, {"_id": 1}):
        raise AppError(404, "Film not found")
    if b.kind not in KINDS:
        raise AppError(400, "Link to a project, tower, flat type or flat", fields=["kind"])
    if b.level not in LEVELS:
        raise AppError(400, "Choose Minimal, Modern, Luxe or General", fields=["level"])
    if not await target_label(b.kind, b.target_id):
        raise AppError(404, "That project / tower / flat type / flat was not found", fields=["target_id"])
    if await db.film_links.find_one({"film_id": fid, "kind": b.kind, "target_id": b.target_id, "level": b.level}, {"_id": 1}):
        raise AppError(409, "This film is already linked there at that level")
    await db.film_links.insert_one({"id": uid(), "film_id": fid, "kind": b.kind, "target_id": b.target_id, "level": b.level, "by": user["name"], "created_at": now_iso()})
    return await links_out(fid)


class LevelIn(BaseModel):
    level: str


@router.patch("/films/links/{lid}", summary="Owner / Designer: change a link's level")
async def patch_link(lid: str, b: LevelIn, user=Depends(film_admin)):
    if b.level not in LEVELS:
        raise AppError(400, "Choose Minimal, Modern, Luxe or General", fields=["level"])
    x = await db.film_links.find_one_and_update({"id": lid}, {"$set": {"level": b.level}})
    if not x:
        raise AppError(404, "Link not found")
    return await links_out(x["film_id"])


@router.delete("/films/links/{lid}", summary="Owner / Designer: remove a link (flats stop getting the film at once)")
async def del_link(lid: str, user=Depends(film_admin)):
    x = await db.film_links.find_one_and_delete({"id": lid})
    if not x:
        raise AppError(404, "Link not found")
    return await links_out(x["film_id"])


async def films_for_unit(unit_id):
    """Per level the most specific link wins: single flat → flat type → tower → project (REQ-750); newest link breaks a tie."""
    u = unit_id and await db.units.find_one({"id": unit_id}, {"_id": 0, "id": 1, "layout_id": 1, "tower_id": 1, "site_id": 1, "sim_hidden": 1, "sim": 1})
    if not u:
        return []
    ors = [{"kind": "flat", "target_id": u["id"]}, {"kind": "project", "target_id": u["site_id"]}]
    ors += [{"kind": "flat_type", "target_id": u["layout_id"]}] if u.get("layout_id") else []
    ors += [{"kind": "tower", "target_id": u["tower_id"]}] if u.get("tower_id") else []
    hide = set(u.get("sim_hidden") or [])  # SIM1: a flat can hide an upload it inherits from its tower / society
    links = [x async for x in db.film_links.find({"$or": ors}, {"_id": 0}) if f"film:{x['id']}" not in hide]
    films = {f["id"]: f async for f in db.films.find({"id": {"$in": [x["film_id"] for x in links]}, "archived": False}, {"_id": 0, "id": 1, "video_id": 1, "title": 1, "thumbnail": 1})}
    best = {}
    newest = sorted((x for x in links if x["film_id"] in films), key=lambda x: x["created_at"], reverse=True)
    if u.get("sim"):  # SIM1: the flat's own first, then its tower's, then its society's — inheritance adds, nothing replaces
        return await stacked(u, sorted(newest, key=lambda x: KINDS[x["kind"]]), lambda x: {"film": films[x["film_id"]]})
    for x in sorted(newest, key=lambda x: KINDS[x["kind"]]):
        best.setdefault(x["level"], {"level": x["level"], "label": LEVELS[x["level"]], "via": x["kind"].replace("_", " "), "film": films[x["film_id"]]})
    return [best[k] for k in LEVELS if k in best]


async def via_names(u):
    t = u.get("tower_id") and await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "code": 1})
    s = await db.sites.find_one({"id": u.get("site_id")}, {"_id": 0, "name": 1})
    return {"flat": "this flat", "flat_type": "this flat", "tower": f"Tower {(t or {}).get('code', '')}".strip(), "project": (s or {}).get("name") or "the society"}


async def stacked(u, ordered, body):
    """SIM1 inheritance: every item, flat → tower → society; the first of each level keeps the plain level key, the rest get their own key and say where they come from."""
    names, seen, out, once = await via_names(u), {}, [], set()
    for x in ordered:
        asset = (x.get("film_id") or x.get("tour_id"), x["level"])  # DEDUP1: one entry per asset and level; `ordered` is most specific first
        if asset in once:
            continue
        once.add(asset)
        n = seen.get(x["level"], 0)
        seen[x["level"]] = n + 1
        out.append({"level": x["level"] if not n else f"{x['level']}-{n + 1}", "label": LEVELS[x["level"]] if not n else f"{LEVELS[x['level']]} · {names[x['kind']]}",
                    "via": x["kind"].replace("_", " "), "from": names[x["kind"]], **body(x)})
    if len(out) > 1:
        for o in out:
            o["label"] = f"{LEVELS[o['level'].split('-')[0]]} · {o['from']}"
    return out


# ---------- 2D / 3D plans (REQ-757..763) ----------
async def store_plan(data, name, mime):
    from media import make_asset
    from storage import APP_NAME, put_object
    pdf_path = None
    if mime == "application/pdf":
        import fitz
        try:
            doc = fitz.open(stream=data, filetype="pdf")
            png = doc[0].get_pixmap(dpi=110).tobytes("png")
        except Exception:
            raise AppError(400, PLAN_MSG, fields=["file"])
        pdf_path = (await run_in_threadpool(put_object, f"{APP_NAME}/plans/{uid()}.pdf", data, mime))["path"]
        data, mime = png, "image/png"
    try:
        import hashlib  # source_key is unique per content: the same filename with new bytes is a new asset, not a clash
        a = await run_in_threadpool(make_asset, "plans", f"plan-{hashlib.sha256(data).hexdigest()[:16]}-{name}", data, mime, {"plan": True})
    except Exception:
        raise AppError(400, PLAN_MSG, fields=["file"])
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    return a["id"], pdf_path


def sniff(data, name):
    if data[:4] == b"%PDF":
        return "application/pdf"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@router.post("/plans", summary="Upload a 2D plan (JPG / PNG / WebP / PDF) or a 3D view (JPG / PNG / WebP) on a flat type, a single flat or a family's flat — private files")
async def upload_plan(kind: str = Form(...), layout_id: Optional[str] = Form(None), unit_id: Optional[str] = Form(None), family_id: Optional[str] = Form(None),
                      tower_id: Optional[str] = Form(None), site_id: Optional[str] = Form(None), file: UploadFile = File(...), user=Depends(front)):
    if kind not in ("2d", "3d"):
        raise AppError(400, "Choose 2D plan or 3D view", fields=["kind"])
    data = await file.read(PLAN_MAX + 1)
    mime = sniff(data, file.filename or "")
    ok = mime in IMG or (mime == "application/pdf" and kind == "2d")
    if len(data) > PLAN_MAX or not ok or not (file.filename or "").lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".pdf")):
        raise AppError(400, PLAN_MSG, fields=["file"])
    if family_id:
        fam = await FAM.get_family(family_id)
        if not unit_id:
            raise AppError(400, "Pick the family's flat for this plan", fields=["unit_id"])
        if not any(x["unit_id"] == unit_id for x in fam.get("flats", [])):
            raise AppError(404, "This flat is not on the family", fields=["unit_id"])
        scope = {"scope": "family", "family_id": family_id, "unit_id": unit_id}
    elif unit_id:
        if not await db.units.find_one({"id": unit_id}, {"_id": 1}):
            raise AppError(404, "Flat not found", fields=["unit_id"])
        scope = {"scope": "unit", "unit_id": unit_id}
    elif tower_id or site_id:  # SIM1: "applies to all flats in this tower / society"
        if not await (db.towers if tower_id else db.sites).find_one({"id": tower_id or site_id}, {"_id": 1}):
            raise AppError(404, "Tower or society not found")
        scope = {"scope": "tower", "tower_id": tower_id} if tower_id else {"scope": "project", "site_id": site_id}
    elif layout_id:
        if user.get("role") not in ("Owner", "Designer"):
            raise AppError(403, "Only the owner or a designer can change a flat type's plans")
        if not await db.layouts.find_one({"id": layout_id}, {"_id": 1}):
            raise AppError(404, "Flat type not found", fields=["layout_id"])
        scope = {"scope": "layout", "layout_id": layout_id}
    else:
        raise AppError(400, "Choose the flat type, flat or family for this plan")
    return await save_plan(scope, kind, data, file.filename, mime, user)


async def save_plan(scope, kind, data, name, mime, user, source=None):
    asset_id, pdf_path = await store_plan(data, name, mime)
    doc = {"id": uid(), **scope, "kind": kind, "asset_id": asset_id, "pdf_path": pdf_path, "name": name, "bytes": len(data), "by": user["name"], "created_at": now_iso(),
           **({"source": source} if source else {})}
    if kind == "2d":  # one 2D plan per scope: the new one replaces the old, which stays in the history (FM1b REQ-910)
        await db.plan_files.update_many({**scope, "kind": "2d", "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "replaced_by": user["name"]}})
    await db.plan_files.insert_one({**doc, "deleted_at": None})
    return {k: v for k, v in doc.items() if k != "pdf_path"} | {"pdf": bool(pdf_path)}


def plan_scope_q(layout_id, unit_id):
    return {"unit_id": unit_id, "scope": "unit"} if unit_id else {"layout_id": layout_id, "scope": "layout"}


@router.get("/plans/history", summary="Plan history of a flat type or single flat: every 2D plan and 3D view with date + who added / replaced / removed it")
async def plan_history(layout_id: Optional[str] = None, unit_id: Optional[str] = None, user=Depends(front)):
    if not (layout_id or unit_id):
        raise AppError(400, "Choose the flat type or flat")
    rows = [p async for p in db.plan_files.find(plan_scope_q(layout_id, unit_id), {"_id": 0}).sort("created_at", -1)]
    return {"history": [{**{k: p.get(k) for k in ("id", "kind", "name", "asset_id", "by", "created_at", "deleted_at", "deleted_by", "replaced_by", "restored_by", "restored_at", "source")},
                         "pdf": bool(p.get("pdf_path")), "current": p.get("deleted_at") is None} for p in rows]}


@router.post("/plans/{pid}/restore", summary="Restore a replaced or removed plan (a 2D plan replaces today's one, which moves into the history)")
async def restore_plan(pid: str, user=Depends(front)):
    p = await db.plan_files.find_one({"id": pid, "scope": {"$in": ["layout", "unit"]}}, {"_id": 0})
    if not p:
        raise AppError(404, "Plan not found")
    if p["scope"] == "layout" and user.get("role") not in ("Owner", "Designer"):
        raise AppError(403, "Only the owner or a designer can change a flat type's plans")
    if p.get("deleted_at") is None:
        return {"ok": True}
    scope = plan_scope_q(p.get("layout_id"), p.get("unit_id") if p["scope"] == "unit" else None)
    if p["kind"] == "2d":
        await db.plan_files.update_many({**scope, "kind": "2d", "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "replaced_by": user["name"]}})
    await db.plan_files.update_one({"id": pid}, {"$set": {"deleted_at": None, "restored_by": user["name"], "restored_at": now_iso()}})
    return {"ok": True}


@router.get("/plans", summary="Plans uploaded on a flat type, flat or family")
async def list_plans(layout_id: Optional[str] = None, unit_id: Optional[str] = None, family_id: Optional[str] = None, user=Depends(front)):
    q = {"family_id": family_id} if family_id else {"unit_id": unit_id, "scope": "unit"} if unit_id else {"layout_id": layout_id, "scope": "layout"}
    return {"plans": [{**p, "pdf": bool(p.pop("pdf_path", None))} async for p in db.plan_files.find({**q, "deleted_at": None}, {"_id": 0}).sort("created_at", 1)]}


@router.delete("/plans/{pid}", summary="Remove a plan file")
async def del_plan(pid: str, user=Depends(front)):
    p = await db.plan_files.find_one({"id": pid, "deleted_at": None}, {"_id": 0, "scope": 1})
    if p and p["scope"] == "layout" and user.get("role") not in ("Owner", "Designer"):
        raise AppError(403, "Only the owner or a designer can change a flat type's plans")
    r = await db.plan_files.update_one({"id": pid, "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"]}})
    if not r.modified_count:
        raise AppError(404, "Plan not found")
    return {"ok": True}


@router.get("/plans/{pid}/pdf", summary="The original PDF of a 2D plan (signed-in staff only)")
async def plan_pdf(pid: str, user=Depends(front)):
    from storage import get_object
    p = await db.plan_files.find_one({"id": pid, "deleted_at": None, "pdf_path": {"$ne": None}}, {"_id": 0, "pdf_path": 1, "name": 1})
    if not p:
        raise AppError(404, "Plan not found")
    data, _ = await run_in_threadpool(get_object, p["pdf_path"])
    return Response(data, media_type="application/pdf", headers={"Cache-Control": "private, max-age=3600", "Content-Disposition": f'inline; filename="{p["name"]}"'})


async def plans_for(fid, unit_id):
    """Family's flat > single flat > flat type; a mirrored flat shows the flat type's plan mirrored (REQ-758 / 761)."""
    u = unit_id and await db.units.find_one({"id": unit_id}, {"_id": 0, "id": 1, "layout_id": 1, "mirrored": 1, "tower_id": 1, "site_id": 1, "sim_hidden": 1, "sim": 1})
    if not u:
        return None
    hide = set(u.get("sim_hidden") or [])
    lay = u.get("layout_id") and await db.layouts.find_one({"id": u["layout_id"]}, {"_id": 0, "name": 1, "code": 1, "key": 1})
    scopes = [("family", {"scope": "family", "family_id": fid, "unit_id": u["id"]}), ("flat", {"scope": "unit", "unit_id": u["id"]})]
    scopes += [("flat type", {"scope": "layout", "layout_id": u["layout_id"]})] if u.get("layout_id") else []
    scopes += [("tower", {"scope": "tower", "tower_id": u.get("tower_id")}), ("society", {"scope": "project", "site_id": u.get("site_id")})]  # SIM1: flat → tower → society
    out = {}
    for name, q in scopes:
        ps = [p async for p in db.plan_files.find({**q, "deleted_at": None}, {"_id": 0, "id": 1, "kind": 1, "asset_id": 1, "pdf_path": 1, "name": 1}).sort("created_at", 1)
              if f"plan:{p['id']}" not in hide]
        p2 = [p for p in ps if p["kind"] == "2d"]
        if p2 and "plan2d" not in out:
            m = name == "flat type" and bool(u.get("mirrored"))
            out["plan2d"] = {"id": p2[-1]["id"], "asset_id": p2[-1]["asset_id"], "pdf": bool(p2[-1].get("pdf_path")), "from": name, "mirrored": m,
                             "label": f"Mirror of {(lay or {}).get('name') or 'the flat type'}" if m else None}
        v3 = [{"id": p["id"], "asset_id": p["asset_id"]} for p in ps if p["kind"] == "3d"]
        if u.get("sim"):  # SIM1: plans add up flat → tower → society; extra 2D plans show next to the 3D views with where they come from
            names = {"flat": "this flat", "tower": "the tower", "society": "the society"}
            if p2 and out.get("plan2d") and out["plan2d"]["id"] != p2[-1]["id"]:
                out["views3d"] = out.get("views3d", []) + [{"id": p2[-1]["id"], "asset_id": p2[-1]["asset_id"], "caption": f"2D plan · {names.get(name, name)}"}]
            out.setdefault("views3d", []).extend({**v, "caption": f"3D view · {names.get(name, name)}"} for v in v3)
            continue
        if v3 and "views3d" not in out:
            out["views3d"] = v3
    return out or None


# ---------- Your flat (REQ-751..756) ----------
@router.get("/families/{fid}/your-flat", summary="Your flat: home films per level (only levels that exist) and plans (only when uploaded)")
async def your_flat(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    f = await FAM.get_family(fid)
    mine = [x.get("unit_id") for x in f.get("flats") or [] if x.get("unit_id")]
    if unit_id and unit_id not in mine and not await db.present_sessions.find_one({"family_id": fid, "unit_id": unit_id}, {"_id": 1}):
        raise AppError(404, "That flat is not one of this family's flats")  # FM1b: no peeking at another flat's plans through a family
    unit_id = unit_id or (mine or [None])[0]
    import fm1
    return {"films": await films_for_unit(unit_id), "plans": await plans_for(fid, unit_id), "unit_id": unit_id, "tours": await fm1.tours_for_unit(unit_id)}


class FlatEdit(BaseModel):
    bhk: Optional[str] = None
    carpet_sqft: Optional[float] = None


@router.patch("/families/{fid}/flats/{unit_id}", summary="Meeting edit: BHK / carpet area for THIS family's flat only (Master flat and flat type untouched)")
async def edit_flat(fid: str, unit_id: str, b: FlatEdit, user=Depends(front)):
    f = await FAM.get_family(fid)
    if not any(x["unit_id"] == unit_id for x in f.get("flats", [])):
        raise AppError(404, "This flat is not on the family")
    upd = {}
    if b.bhk is not None:
        if not re.fullmatch(r"\s*\d(\.5)?\s*BHK\s*|\s*Studio\s*", b.bhk, re.I):
            raise AppError(400, "BHK looks like 2 BHK, 3 BHK or 2.5 BHK", fields=["bhk"])
        upd["flats.$.overrides.bhk"] = " ".join(b.bhk.upper().split()).replace("STUDIO", "Studio")
    if b.carpet_sqft is not None:
        if not 100 <= b.carpet_sqft <= 20000:
            raise AppError(400, "Carpet area is between 100 and 20,000 sq ft", fields=["carpet_sqft"])
        upd["flats.$.overrides.carpet_sqft"] = round(b.carpet_sqft)
    if upd:
        await db.projects.update_one({"id": fid, "flats.unit_id": unit_id}, {"$set": {**upd, "updated_at": now_iso()}})
        await FAM.log(fid, user["name"], "Meeting edit: " + ", ".join(f"{k.split('.')[-1].replace('_sqft', '')} {v}" for k, v in upd.items()))
    return await FAM.family(fid, user)


async def tv_your_flat(f, s):
    """TV: films + plans for the session's flat (no phone, notes, prices or budget)."""
    unit_id = s.get("unit_id") or (f.get("flats") or [{}])[0].get("unit_id")
    p = await plans_for(f["id"], unit_id)
    if p and p.get("plan2d"):
        p["plan2d"] = {k: v for k, v in p["plan2d"].items() if k in ("asset_id", "mirrored", "label")}
    return {"films": await films_for_unit(unit_id), "plans": p}

