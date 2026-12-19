"""VV1 — Veena Vatika foundation (REQ-1600..1617): the red Studio module over the existing sites → towers → floors → units hierarchy.
Flats are typed in by hand (one code or a pasted list); floor read from the code; walkthrough links live in tours / tour_links (kind tower / project)."""
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import tour1
from core import AppError, current_user, db, now_iso
from routes_studio import roles_only
from sim1 import LIVE, floor_doc
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["VV1 Veena Vatika"])
viewer = roles_only(["Owner", "Designer", "Consultant", "Front desk"], "Veena Vatika is for the owner, designers, consultants and the front desk")
editor = roles_only(["Owner", "Designer"], "Only the owner or a designer can change Veena Vatika")
owner = roles_only(["Owner"], "Only the owner can do this")
NAME = "Veena Vatika"
TOWERS = (("Aqua", 48), ("Marine", 144), ("Olive", 144), ("Pearl", 72), ("Aries", 72), ("Orion", 48))
USES = (("projects", "family"), ("present_sessions", "meeting"), ("quotations", "quotation"), ("deals", "deal"), ("sel_shares", "selection"),
        ("fav_shares", "selection"), ("share_links", "shared link"), ("measurements", "measurement"), ("plan_files", "plan"))
BAD_LINK = "Couldn't open this link — check it"
UNDO_DAYS = 30


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def norm(code):
    return re.sub(r"\s+", "", code or "").upper()


def floor_from(code):
    """Digits before the last two (1203 → 12); G01 / 001 → Ground (0); anything else → None ('Floor not set')."""
    c = norm(code)
    if re.fullmatch(r"(UG|LG|G)-?\d{0,3}", c):
        return 0
    m = re.fullmatch(r"(?:[A-Z]{1,3}-?)?(\d{3,5})", c)
    return int(m.group(1)[:-2]) if m else None


def floor_label(f):
    return "Floor not set" if f is None else "Ground" if f == 0 else f"Floor {f}"


async def project(sid):
    s = await db.sites.find_one({"id": sid, "vv1": True, **LIVE}, {"_id": 0})
    if not s:
        raise AppError(404, "Project not found")
    return s


async def tower(tid):
    t = await db.towers.find_one({"id": tid, "vv1": True, **LIVE}, {"_id": 0})
    if not t:
        raise AppError(404, "Tower not found")
    return t


async def main_project():
    return await db.sites.find_one({"vv1": True, "test_only": {"$ne": True}, **LIVE}, {"_id": 0})


async def focus_on():
    s = await db.vv1_settings.find_one({"id": "focus"}, {"_id": 0})
    return True if s is None else bool(s.get("on"))


async def log(site_id, kind, text, user, tower_id=None, **extra):
    await db.vv1_log.insert_one({"id": uid(), "site_id": site_id, "tower_id": tower_id, "kind": kind, "text": text, "by": user["name"], "at": now_iso(), **extra})


async def count(tid):
    return await db.units.count_documents({"tower_id": tid, **LIVE})


async def used(ids):
    """unit id → what uses it ('Used by Sharma family')."""
    out = {}
    for coll, what in USES:
        async for x in db[coll].find({"unit_id": {"$in": list(ids)}}, {"_id": 0, "unit_id": 1, "name": 1, "family_name": 1}):
            out.setdefault(x["unit_id"], f"Used by {x.get('name') or x.get('family_name') or 'a ' + what}" if what == "family" else f"Used by a {what}")
    async for x in db.projects.find({"kind": "family", "flats.unit_id": {"$in": list(ids)}}, {"_id": 0, "name": 1, "flats.unit_id": 1}):  # VVC1: a connected customer
        for fl in x.get("flats") or []:
            if fl["unit_id"] in ids:
                out.setdefault(fl["unit_id"], f"Used by {x['name']}")
    names = {}  # MOD1: a model's reference flat and flats on a model are in use too (never removed by Remove or Undo)
    async for m in db.models.find({"deleted_at": None, "$or": [{"ref_unit_id": {"$in": list(ids)}}, {"id": {"$in": [u["model_id"] async for u in db.units.find(
            {"id": {"$in": list(ids)}, "model_id": {"$nin": [None, ""]}}, {"_id": 0, "model_id": 1})]}}]}, {"_id": 0, "id": 1, "name": 1, "ref_unit_id": 1}):
        names[m["id"]] = m["name"]
        if m["ref_unit_id"] in ids:
            out.setdefault(m["ref_unit_id"], f"Used by {m['name']}")
    async for u in db.units.find({"id": {"$in": list(ids)}, "model_id": {"$in": list(names)}}, {"_id": 0, "id": 1, "model_id": 1}):
        out.setdefault(u["id"], f"Used by {names[u['model_id']]}")
    return out


def views(url):
    root = (url or "").split("#")[0].split("?")[0]
    return {"auto_walk": f"{root}?view=walk&auto=1", "gallery": f"{root}?view=gallery"}


async def probe(url):
    if not url.startswith("https://") or not urlsplit(url).netloc:
        return False, None
    try:
        async with httpx.AsyncClient(timeout=6, follow_redirects=True) as c:
            r = await c.get(url)
        return r.status_code < 400, r.status_code
    except Exception:  # noqa: BLE001
        return False, None


async def walk(kind, target_id):
    ln = await db.tour_links.find_one({"kind": kind, "target_id": target_id, "vv1": True}, {"_id": 0})
    t = await db.tours.find_one({"id": ln["tour_id"]}, {"_id": 0}) if ln else None
    if not t:
        return None
    ok = (t.get("health") or {}).get("ok", False)
    return {"url": t["url"], "ok": ok, "message": "" if ok else BAD_LINK, **views(t["url"]), "tour_id": t["id"], "saved_by": ln.get("by"), "saved_at": ln.get("created_at")}


async def tower_card(t):
    return {"id": t["id"], "name": t["name"], "code": t["code"], "target": t.get("target") or 0, "count": await count(t["id"]), "walkthrough": await walk("tower", t["id"])}


async def project_out(s, user):
    towers = [t async for t in db.towers.find({"site_id": s["id"], "vv1": True, **LIVE}, {"_id": 0}).sort("seq", 1)]
    cards = [await tower_card(t) for t in towers]
    return {"project": {"id": s["id"], "name": s["name"], "test_only": bool(s.get("test_only"))}, "towers": cards,
            "total": sum(c["count"] for c in cards), "target": sum(c["target"] for c in cards), "walkthrough": await walk("project", s["id"]),
            "can_edit": user["role"] in ("Owner", "Designer"), "is_owner": user["role"] == "Owner"}


# ---------- module home / project ----------
@router.get("", summary="VV1: the Veena Vatika module — the project with its tower cards ('37 of 48'), or null when not created yet")
async def home(user=Depends(viewer)):
    s = await main_project()
    return {"exists": bool(s), "focus": await focus_on(), **(await project_out(s, user) if s else {"can_edit": user["role"] in ("Owner", "Designer"), "is_owner": user["role"] == "Owner"})}


class ProjectIn(BaseModel):
    name: str = Field(NAME, min_length=1, max_length=80)


@router.post("/projects", summary="VV1: Create Veena Vatika — the project (site kind development) with towers Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48; no flats")
async def create(b: ProjectIn, user=Depends(owner)):
    test = b.name.strip().lower().startswith(("tscheck", "uitest"))  # "uitest …" = a UI tester project that archive_residue never sweeps mid-test
    if not test and await main_project():
        raise AppError(409, "Veena Vatika already exists")
    s = {"id": uid(), "kind": "development", "name": b.name.strip(), "aliases": ["VV"] if not test else [], "city": "", "status": "Active", "vv1": True, "focus": not test,
         "test_only": test, "created_by": user["name"], "created_at": now_iso()}
    await db.sites.insert_one(dict(s))
    for i, (n, target) in enumerate(TOWERS):
        await db.towers.insert_one({"id": uid(), "site_id": s["id"], "code": n.upper(), "name": n, "target": target, "seq": i, "vv1": True, "test_only": test,
                                    "created_by": user["name"], "created_at": now_iso()})
    await log(s["id"], "create", f"Created {s['name']} with 6 towers", user)
    return await project_out(s, user)


@router.get("/projects/{sid}", summary="VV1: a Veena Vatika project (also a tscheck test project) with tower cards")
async def get_project(sid: str, user=Depends(viewer)):
    return await project_out(await project(sid), user)


class RenameIn(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=80)
    target: Optional[int] = Field(None, ge=0, le=2000)


@router.patch("/projects/{sid}", summary="VV1: rename the project (shown everywhere: cards, pickers, Present)")
async def rename_project(sid: str, b: RenameIn, user=Depends(editor)):
    s = await project(sid)
    if b.name and b.name.strip() != s["name"]:
        await db.sites.update_one({"id": sid}, {"$set": {"name": b.name.strip()}})
        await log(sid, "rename", f"Renamed project {s['name']} → {b.name.strip()}", user)
    return await project_out(await project(sid), user)


@router.patch("/towers/{tid}", summary="VV1: rename a tower or change its target")
async def edit_tower(tid: str, b: RenameIn, user=Depends(editor)):
    t = await tower(tid)
    upd, said = {}, []
    if b.name and b.name.strip() != t["name"]:
        name = b.name.strip()
        if await db.towers.find_one({"site_id": t["site_id"], "id": {"$ne": tid}, "name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}, **LIVE}, {"_id": 1}):
            raise AppError(409, f"{name} is already a tower here", fields=["name"])
        upd["name"] = name
        said.append(f"Renamed tower {t['name']} → {name}")
    if b.target is not None and b.target != t.get("target"):
        upd["target"] = b.target
        said.append(f"{upd.get('name', t['name'])} target {t.get('target')} → {b.target}")
    if upd:
        await db.towers.update_one({"id": tid}, {"$set": upd})
        await log(t["site_id"], "rename", "; ".join(said), user, tid)
    return await tower_card(await tower(tid))


# ---------- tower page ----------
@router.get("/towers/{tid}", summary="VV1: a tower — its flats grouped by floor (search by code), counter, walkthrough and recent changes")
async def tower_page(tid: str, q: str = "", user=Depends(viewer)):
    t = await tower(tid)
    s = await project(t["site_id"])
    flats = [u async for u in db.units.find({"tower_id": tid, **LIVE}, {"_id": 0, "id": 1, "number": 1, "floor": 1, "flat_type": 1, "created_at": 1, "model_id": 1})]
    n = len(flats)
    if q.strip():
        flats = [u for u in flats if norm(q) in norm(u["number"])]
    use = await used([u["id"] for u in flats])
    groups = {}
    for u in flats:
        groups.setdefault(u.get("floor"), []).append({"id": u["id"], "code": u["number"], "floor": u.get("floor"), "flat_type": u.get("flat_type"), "used": use.get(u["id"]),
                                                      "model_id": u.get("model_id")})
    key = lambda f: (f is None, f if f is not None else 0)  # noqa: E731
    floors = [{"floor": f, "label": floor_label(f), "flats": sorted(v, key=lambda x: (len(x["code"]), x["code"]))} for f, v in sorted(groups.items(), key=lambda kv: key(kv[0]))]
    import mod1
    types = sorted({u.get("flat_type") async for u in db.units.find({"site_id": t["site_id"], "flat_type": {"$nin": [None, ""]}, **LIVE}, {"flat_type": 1})})
    return {"project": {"id": s["id"], "name": s["name"], "test": bool(s.get("test_only"))}, "tower": {**await tower_card(t), "count": n}, "floors": floors, "shown": len(flats), "flat_types": types,
            "changes": await changes(t["site_id"], tid), "can_edit": user["role"] in ("Owner", "Designer"),
            "models": [{"id": m["id"], "name": m["name"], "status": m["status"], "archived": bool(m.get("archived")), "used_by": await db.units.count_documents({"model_id": m["id"], **LIVE}),
                        "status_label": mod1.STATUS_LABEL.get(m["status"]), "gaps": len(mod1.gaps(await mod1.checklist(m)))}  # FIX1: "N to add" on the tower page
                       async for m in db.models.find({"tower_id": tid, "deleted_at": None}, {"_id": 0}).sort("created_at", 1)]}


def over_msg(t, n, k):
    target = t.get("target") or 0
    return f"{t['name']} already has {n} of {target} — add anyway?" if n >= target else f"{t['name']} would have {n + k} of {target} — add anyway?"


class FlatIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    floor: Optional[int] = Field(None, ge=0, le=200)
    confirm_over: bool = False


async def taken(t, keys):
    return {u["vv_key"] async for u in db.units.find({"tower_id": t["id"], "vv_key": {"$in": list(keys)}, **LIVE}, {"_id": 0, "vv_key": 1})}


async def unit_doc(t, code, floor, user, batch=None):
    return {"id": uid(), "site_id": t["site_id"], "tower_id": t["id"], "floor_id": await floor_doc(t, floor, user["name"]) if floor is not None else None, "floor": floor,
            "number": code, "label": f"{t['code']}-{code}", "stack": code[-2:], "layout_id": None, "layout_rev": None, "flat_type": None, "status": "Available",
            "mirrored": False, "altered": False, "verified": True, "test_only": bool(t.get("test_only")), "vv1": True, "vv_key": code, "batch": batch,
            "created_by": user["name"], "created_at": now_iso()}


@router.post("/towers/{tid}/flats", summary="VV1: Add flat — one code, floor read from the code; 'Already added' for a duplicate; asks before passing the target")
async def add_flat(tid: str, b: FlatIn, user=Depends(editor)):
    t = await tower(tid)
    code = norm(b.code)
    if await taken(t, [code]):
        raise AppError(409, "Already added", code="duplicate", fields=["code"])
    n = await count(tid)
    if n + 1 > (t.get("target") or 0) and not b.confirm_over:
        raise AppError(409, over_msg(t, n, 1), code="over_target")
    floor = b.floor if b.floor is not None else floor_from(code)
    u = await unit_doc(t, code, floor, user)
    await db.units.insert_one(dict(u))
    await log(t["site_id"], "add", f"Added {code} to {t['name']}", user, tid, unit_ids=[u["id"]])
    return {"id": u["id"], "code": code, "floor": floor, "floor_label": floor_label(floor), "count": n + 1, "target": t.get("target")}


class PasteIn(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    include_unreadable: bool = False
    confirm_over: bool = False


async def read_paste(t, text):
    seen, rows = set(), []
    for raw in re.split(r"[\n,;\t]+", text):
        code = norm(raw)
        if not code:
            continue
        if len(code) > 20:
            rows.append({"code": code[:20] + "…", "status": "unreadable", "floor": None, "floor_label": "Code too long", "note": "Code too long"})
            continue
        if code in seen:
            rows.append({"code": code, "status": "duplicate", "note": "Twice in this list"})
            continue
        seen.add(code)
        f = floor_from(code)
        rows.append({"code": code, "floor": f, "floor_label": floor_label(f), "status": "new" if f is not None else "unreadable"})
    have = await taken(t, [r["code"] for r in rows if r["status"] != "duplicate"])
    for r in rows:
        if r["code"] in have and r["status"] != "duplicate":
            r.update(status="duplicate", note="Already added")
    return rows


def paste_summary(t, n, rows, include_unreadable):
    new = [r for r in rows if r["status"] == "new" or (include_unreadable and r["status"] == "unreadable" and r.get("note") != "Code too long")]
    target = t.get("target") or 0
    return {"rows": rows, "new": sum(r["status"] == "new" for r in rows), "duplicate": sum(r["status"] == "duplicate" for r in rows),
            "unreadable": sum(r["status"] == "unreadable" for r in rows), "will_add": len(new), "count": n, "target": target,
            "over": max(0, n + len(new) - target), "over_message": over_msg(t, n, len(new)) if n + len(new) > target else ""}, new


@router.post("/towers/{tid}/paste/preview", summary="VV1: Paste codes — preview: new (with floor), duplicate ('Already added'), unreadable ('Floor not set' option)")
async def paste_preview(tid: str, b: PasteIn, user=Depends(editor)):
    t = await tower(tid)
    out, _ = paste_summary(t, await count(tid), await read_paste(t, b.text), b.include_unreadable)
    return out


@router.post("/towers/{tid}/paste", summary="VV1: Paste codes — add only the new ones (and unreadable under 'Floor not set' when chosen); Undo from Recent changes for 30 days")
async def paste(tid: str, b: PasteIn, user=Depends(editor)):
    t = await tower(tid)
    n = await count(tid)
    out, new = paste_summary(t, n, await read_paste(t, b.text), b.include_unreadable)
    if not new:
        raise AppError(400, "Nothing new to add")
    if out["over"] and not b.confirm_over:
        raise AppError(409, out["over_message"], code="over_target")
    batch = uid()
    docs = [await unit_doc(t, r["code"], r["floor"], user, batch) for r in new]
    await db.units.insert_many([dict(d) for d in docs])
    await log(t["site_id"], "paste", f"Pasted {len(docs)} flat{'s' if len(docs) != 1 else ''} into {t['name']}", user, tid, unit_ids=[d["id"] for d in docs],
              batch=batch, undo_until=(datetime.now(timezone.utc) + timedelta(days=UNDO_DAYS)).isoformat())
    return {"added": len(docs), "count": n + len(docs), "target": out["target"], "batch": batch}


class FlatEdit(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=20)
    floor: Optional[int] = Field(None, ge=0, le=200)
    floor_not_set: bool = False


async def flat(fid):
    u = await db.units.find_one({"id": fid, "vv1": True, **LIVE}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found")
    return u


@router.patch("/flats/{fid}", summary="VV1: edit a flat's code or floor ('Already added' when the new code is taken in this tower)")
async def edit_flat(fid: str, b: FlatEdit, user=Depends(editor)):
    u = await flat(fid)
    t = await tower(u["tower_id"])
    upd, said = {}, []
    code = norm(b.code) if b.code else u["number"]
    if code != u["number"]:
        if await taken(t, [code]):
            raise AppError(409, "Already added", code="duplicate", fields=["code"])
        upd.update(number=code, vv_key=code, label=f"{t['code']}-{code}", stack=code[-2:])
        said.append(f"{u['number']} → {code}")
    floor = None if b.floor_not_set else b.floor if b.floor is not None else (floor_from(code) if "number" in upd and u.get("floor") == floor_from(u["number"]) else u.get("floor"))
    if floor != u.get("floor"):
        upd.update(floor=floor, floor_id=await floor_doc(t, floor, user["name"]) if floor is not None else None)
        said.append(f"{code} floor → {floor_label(floor)}")
    if upd:
        await db.units.update_one({"id": fid}, {"$set": upd})
        await log(t["site_id"], "edit", f"{t['name']}: " + "; ".join(said), user, t["id"], unit_ids=[fid])
    u = await flat(fid)
    return {"id": fid, "code": u["number"], "floor": u.get("floor"), "floor_label": floor_label(u.get("floor"))}


@router.delete("/flats/{fid}", summary="VV1: remove a flat — refused 'Used by <family> — can't remove' when a family, meeting or selection uses it")
async def remove_flat(fid: str, user=Depends(editor)):
    u = await flat(fid)
    why = (await used([fid])).get(fid)
    if why:
        raise AppError(409, f"{why} — can't remove", code="in_use")
    t = await tower(u["tower_id"])
    await db.units.update_one({"id": fid}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"]}})
    await log(t["site_id"], "remove", f"Removed {u['number']} from {t['name']}", user, t["id"], unit_ids=[fid])
    return {"removed": u["number"], "count": await count(t["id"])}


class TypeIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=500)
    flat_type: str = Field("", max_length=20)


@router.post("/towers/{tid}/flat-type", summary="VV1: set the flat type (layout) for one or many selected flats; blank clears it")
async def set_type(tid: str, b: TypeIn, user=Depends(editor)):
    t = await tower(tid)
    ft = b.flat_type.strip().upper() or None
    r = await db.units.update_many({"id": {"$in": b.ids}, "tower_id": tid, **LIVE}, {"$set": {"flat_type": ft}})
    await log(t["site_id"], "type", f"{t['name']}: {r.matched_count} flat{'s' if r.matched_count != 1 else ''} → {ft or 'no type'}", user, tid, unit_ids=b.ids)
    return {"updated": r.matched_count, "flat_type": ft}


# ---------- walkthrough links ----------
class LinkIn(BaseModel):
    url: str = Field(min_length=1, max_length=600)


MALFORMED_LINK = "This link doesn't look right — check it starts with https://"


def check_link(url):
    """VVC2 REQ-2109: refuse a malformed walkthrough / gallery link instead of saving it (a VV-hosted /experience/… path is fine)."""
    u = (url or "").strip()
    if u.startswith("/experience/") and " " not in u:
        return u
    p = urlsplit(u)
    if p.scheme not in ("https", "http") or not p.netloc or "." not in p.netloc or any(c.isspace() for c in u):
        raise AppError(400, MALFORMED_LINK, fields=["url"])
    return u


async def save_walk(kind, target_id, site_id, title, url, user, tower_id=None):
    url = check_link(url)
    ok, status = await probe(url)
    at = now_iso()
    health = {"ok": ok, "status": status, "checked_at": at}
    embed = {"ok": ok, "message": tour1.PLAYS if ok else BAD_LINK, "reason": "" if ok else BAD_LINK, "checked_at": at}
    ln = await db.tour_links.find_one({"kind": kind, "target_id": target_id, "vv1": True}, {"_id": 0})
    if ln and await db.tours.find_one({"id": ln["tour_id"]}, {"_id": 1}):
        await db.tours.update_one({"id": ln["tour_id"]}, {"$set": {"url": url, "provider": urlsplit(url).netloc or "link", "title": title, "health": health, "embed": embed,
                                                                    "rooms": [{"name": "Auto walk", "url": views(url)["auto_walk"]}, {"name": "Gallery", "url": views(url)["gallery"]}]}})
        await db.tour_links.update_one({"id": ln["id"]}, {"$set": {"by": user["name"], "created_at": at}})
    else:
        tid = uid()
        doc = {**tour1.base(at, id=tid, url=url, provider=urlsplit(url).netloc or "link", type="Walkthrough", title=title,
                            rooms=[{"name": "Auto walk", "url": views(url)["auto_walk"]}, {"name": "Gallery", "url": views(url)["gallery"]}]),
               "health": health, "embed": embed, "added_by": user["name"], "vv1": True, "tour1": False}
        await db.tours.insert_one(dict(doc))
        await db.tour_links.insert_one({"id": uid(), "tour_id": tid, "kind": kind, "target_id": target_id, "level": "general", "by": user["name"], "created_at": at, "vv1": True})
    await log(site_id, "link", f"Walkthrough for {title.split(' · ')[-1]}: {url}" + ("" if ok else f" ({BAD_LINK})"), user, tower_id)
    return await walk(kind, target_id)


@router.put("/towers/{tid}/walkthrough", summary="VV1: save the tower's walkthrough link (tour_links kind tower); a bad link saves with 'Couldn't open this link — check it'")
async def tower_walk(tid: str, b: LinkIn, user=Depends(editor)):
    t = await tower(tid)
    s = await project(t["site_id"])
    return await save_walk("tower", tid, s["id"], f"{s['name']} · {t['name']}", b.url, user, tid)


@router.put("/projects/{sid}/walkthrough", summary="VV1: save the project's walkthrough link (tour_links kind project)")
async def project_walk(sid: str, b: LinkIn, user=Depends(editor)):
    s = await project(sid)
    return await save_walk("project", sid, sid, f"{s['name']} · Project", b.url, user)


# ---------- recent changes + undo ----------
UNDO_HOOKS = {}  # log kind → async fn(log row, user) → {"message": …} (PROD1 "products")


async def changes(site_id, tower_id=None):
    since = (datetime.now(timezone.utc) - timedelta(days=UNDO_DAYS)).isoformat()
    q = {"site_id": site_id, "at": {"$gte": since}, **({"tower_id": tower_id} if tower_id else {})}
    now = now_iso()
    return [{"id": x["id"], "kind": x["kind"], "text": x["text"], "by": x["by"], "at": x["at"], "undone_at": x.get("undone_at"), "model_id": x.get("model_id"),
             "can_undo": x["kind"] in ("paste", "apply", "patterns", *UNDO_HOOKS) and not x.get("undone_at") and x.get("undo_until", "") > now}
            async for x in db.vv1_log.find(q, {"_id": 0}).sort("at", -1).limit(30)]


@router.get("/projects/{sid}/changes", summary="VV1: recent changes (30 days) — who and when for every add, paste, edit, remove and link change")
async def project_changes(sid: str, user=Depends(viewer)):
    await project(sid)
    return {"changes": await changes(sid)}


@router.post("/changes/{cid}/undo", summary="VV1: undo a bulk add (paste) within 30 days — flats used since stay")
async def undo(cid: str, user=Depends(editor)):
    x = await db.vv1_log.find_one({"id": cid}, {"_id": 0})
    if not x or x["kind"] not in ("paste", "apply", "patterns", *UNDO_HOOKS):
        raise AppError(404, "Nothing to undo")
    if x.get("undone_at"):
        raise AppError(409, "Already undone")
    if x.get("undo_until", "") < now_iso():
        raise AppError(409, "Undo is only possible for 30 days")
    if x["kind"] in UNDO_HOOKS:  # later phases (PROD1 "products") plug their own undo in
        r = await UNDO_HOOKS[x["kind"]](x, user)
        await db.vv1_log.update_one({"id": cid}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
        await log(x["site_id"], "undo", f"Undid: {x['text']}", user, x.get("tower_id"))
        return {"removed": 0, "kept": 0, **r}
    if x["kind"] == "patterns":  # PAT1: a bulk pattern upload is removed / an archive restored
        import pat1
        n = await pat1.undo_items(x, user)
        await db.vv1_log.update_one({"id": cid}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
        await log(x["site_id"], "undo", f"Undid: {x['text']}", user, x.get("tower_id"))
        return {"removed": 0, "kept": 0, "patterns": n, "restored": x.get("undo") == "archive", "count": await count(x["tower_id"]) if x.get("tower_id") else None}
    if x["kind"] == "apply":  # MOD1: a bulk model apply goes back to each flat's previous model (flats changed since are left alone)
        import mod1
        back = await mod1.undo_apply(x, user)
        await db.vv1_log.update_one({"id": cid}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
        await log(x["site_id"], "undo", f"Undid: {x['text']} ({back} back)", user, x.get("tower_id"))
        return {"removed": 0, "kept": 0, "back": back, "count": await count(x["tower_id"])}
    use = await used(x["unit_ids"])
    gone = [i for i in x["unit_ids"] if i not in use]
    await db.units.update_many({"id": {"$in": gone}, **LIVE}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"], "deleted_by_undo": cid}})
    await db.vv1_log.update_one({"id": cid}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
    await log(x["site_id"], "undo", f"Undid: {x['text']} ({len(gone)} removed{f', {len(use)} kept — in use' if use else ''})", user, x.get("tower_id"))
    return {"removed": len(gone), "kept": len(use), "count": await count(x["tower_id"]) if x.get("tower_id") else None}


# ---------- focus project ----------
@router.get("/focus", summary="VV1: Focus project — ON: Studio home and Present pickers open on Veena Vatika first (default ON)")
async def focus(user=Depends(current_user)):
    s = await main_project()
    on = await focus_on()
    return {"on": on, "site_id": s["id"] if s else None, "name": s["name"] if s else None, "active": bool(on and s)}


class FocusIn(BaseModel):
    on: bool


@router.put("/focus", summary="VV1: Owner switches Focus project ON / OFF")
async def set_focus(b: FocusIn, user=Depends(owner)):
    await db.vv1_settings.update_one({"id": "focus"}, {"$set": {"id": "focus", "on": b.on, "by": user["name"], "at": now_iso()}}, upsert=True)
    s = await main_project()
    if s:
        await log(s["id"], "focus", f"Focus project {'ON' if b.on else 'OFF'}", user)
    return await focus(user)
