"""VVC2 — Present from inside Veena Vatika: a meeting always for the chosen VV flat, the profile's meetings / hearts / book versions, next step + due
chips, tower counts and a CSV export. Reuses the family Present engine (families.start_present), PRE5 versions, share links and visits."""
import csv
import io
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import families as fam
import vvc1
from core import AppError, db, now_iso

router = APIRouter(prefix="/api/vv", tags=["VVC2 Veena Vatika meetings"])
CHAPTER_ORDER = list(fam.CHAPTERS)
LABELS = {"welcome": "Welcome", "flat": "Your home", "indesign": "InDesign", "inspiration": "Inspiration", "jewels": "Home Jewels", "customise": "Heart", "review": "Summary"}
IST = timezone(timedelta(hours=5, minutes=30))


class PresentIn(BaseModel):
    unit_id: Optional[str] = None


@router.post("/customers/{fid}/present", summary="VVC2: start / resume the meeting for one VV flat of this customer (several flats → unit_id required); content resolves flat → model → tower → project")
async def present(fid: str, b: PresentIn, user=Depends(fam.front)):
    f = await vvc1.customer(fid)
    flats = [x["unit_id"] for x in f.get("flats") or []]
    if not flats:
        raise AppError(409, "Connect a flat first — a meeting is always for one flat")
    unit = b.unit_id or (flats[0] if len(flats) == 1 else None)
    if not unit:
        raise AppError(400, "Choose which flat to present", code="choose_flat", fields=["unit_id"])
    if unit not in flats:
        raise AppError(404, "That flat isn't on this customer")
    s = await db.present_sessions.find_one({"family_id": fid, "ended_at": None}, {"_id": 0, "id": 1, "unit_id": 1, "chapter": 1, "visited": 1})
    if s and s.get("unit_id") != unit:  # an open meeting for another flat: a used one ends (kept in Meetings); an untouched one just moves to the chosen flat
        if s.get("chapter") != "welcome" or s.get("visited"):
            await fam.end_present(s["id"], user)
        else:
            await db.present_sessions.update_one({"id": s["id"], "ended_at": None}, {"$set": {"unit_id": unit, "updated_at": now_iso()}, "$inc": {"seq": 1}})
    s = await fam.start_present(fid, user, unit)  # opens exactly one meeting, for the chosen flat (idempotent under double taps)
    if s.get("unit_id") != unit:  # a racing tap opened it for the other flat a moment ago — re-point the untouched meeting
        await db.present_sessions.update_one({"id": s["id"], "ended_at": None}, {"$set": {"unit_id": unit, "updated_at": now_iso()}, "$inc": {"seq": 1}})
    name = (await vvc1.flat_names([unit]))[unit]["name"]
    return {"id": s["id"], "unit_id": unit, "flat": name, "family": f["name"], "profile": f"/vv/customers/{fid}", "project": f["project_scope"]}


@router.get("/meet/{sid}", summary="VVC2: the VV meeting bar — family, tower flat and the profile to return to")
async def meet(sid: str, user=Depends(fam.front)):
    s = await fam.session(sid)
    f = await db.projects.find_one({"id": s.get("family_id"), "kind": "family"}, {"_id": 0, "id": 1, "name": 1, "project_scope": 1})
    if not f or not f.get("project_scope"):
        raise AppError(404, "This meeting isn't a Veena Vatika meeting")
    site = await db.sites.find_one({"id": f["project_scope"]}, {"_id": 0, "name": 1})
    n = (await vvc1.flat_names([s["unit_id"]])).get(s.get("unit_id"), {}) if s.get("unit_id") else {}
    return {"sid": sid, "family_id": f["id"], "family": f["name"], "flat": n.get("name"), "unit_id": s.get("unit_id"), "project": f["project_scope"],
            "site": (site or {}).get("name"), "ended": bool(s.get("ended_at"))}


def furthest(s):
    seen = [c for c in [*(s.get("visited") or []), s.get("chapter")] if c in CHAPTER_ORDER]
    return max(seen, key=CHAPTER_ORDER.index) if seen else "welcome"


@router.get("/customers/{fid}/meetings", summary="VVC2: meetings — date, staff, flat, duration, furthest chapter")
async def meetings(fid: str, user=Depends(vvc1.view)):
    await vvc1.customer(fid)
    rows = [s async for s in db.present_sessions.find({"family_id": fid}, {"_id": 0, "id": 1, "unit_id": 1, "started_at": 1, "ended_at": 1, "minutes": 1, "by": 1,
                                                                            "visited": 1, "chapter": 1}).sort("started_at", -1).limit(50)]
    names = await vvc1.flat_names({s["unit_id"] for s in rows if s.get("unit_id")})
    return {"meetings": [{"id": s["id"], "at": s["started_at"], "by": s.get("by"), "flat": names.get(s.get("unit_id"), {}).get("name"), "unit_id": s.get("unit_id"),
                          "minutes": s.get("minutes"), "open": not s.get("ended_at"), "furthest": LABELS.get(furthest(s), furthest(s))} for s in rows]}


def room_of(h):
    return h.get("room") or h.get("space") or h.get("room_name") or (h.get("focus") or {}).get("room") or "Whole home"


@router.get("/customers/{fid}/hearts", summary="VVC2: hearts summary by room for each connected flat (read from selections)")
async def hearts(fid: str, user=Depends(vvc1.view)):
    f = await vvc1.customer(fid)
    names = await vvc1.flat_names([x["unit_id"] for x in f.get("flats") or []])
    out = []
    card = {}
    async for h in db.card1_selections.find({"family_id": fid}, {"_id": 0, "unit_id": 1, "room": 1, "title": 1, "key": 1}):  # CARD1 meeting hearts
        card.setdefault(h["unit_id"], {})[h.get("key") or h.get("title")] = h
    for x in f.get("flats") or []:
        hs = {**(((f.get("sels") or {}).get(x["unit_id"]) or {}).get("insp_hearts") or {}), **card.get(x["unit_id"], {})}
        rooms = {}
        for h in hs.values():
            r = rooms.setdefault(room_of(h), {"room": room_of(h), "count": 0, "titles": []})
            r["count"] += 1
            if len(r["titles"]) < 3 and h.get("title"):
                r["titles"].append(h["title"][:60])
        out.append({"unit_id": x["unit_id"], "flat": names.get(x["unit_id"], {}).get("name"), "total": len(hs), "rooms": sorted(rooms.values(), key=lambda r: -r["count"])})
    return {"flats": out}


@router.get("/customers/{fid}/versions", summary="VVC2: confirmed book versions (newest first) with a PDF link")
async def versions(fid: str, user=Depends(vvc1.view)):
    await vvc1.customer(fid)
    rows = [v async for v in db.pre5_versions.find({"family_id": fid}, {"_id": 0, "id": 1, "unit_id": 1, "n": 1, "at": 1, "by": 1, "counts": 1, "pdf_path": 1, "pdf_pages": 1}).sort("at", -1)]
    names = await vvc1.flat_names({v["unit_id"] for v in rows})
    return {"versions": [{"id": v["id"], "n": v["n"], "flat": names.get(v["unit_id"], {}).get("name"), "at": v["at"], "by": v["by"], "counts": v.get("counts"),
                          "pages": v.get("pdf_pages"), "pdf": bool(v.get("pdf_path"))} for v in rows]}


@router.get("/customers/{fid}/versions/{vid}/pdf", summary="VVC2: a confirmed version's PDF, byte-for-byte (opens in the in-app viewer)")
async def version_pdf(fid: str, vid: str, user=Depends(vvc1.view)):
    from storage import get_object
    await vvc1.customer(fid)
    v = await db.pre5_versions.find_one({"id": vid, "family_id": fid}, {"_id": 0, "pdf_path": 1, "n": 1})
    if not v or not v.get("pdf_path"):
        raise AppError(404, "This version has no PDF")
    data, _ = await run_in_threadpool(get_object, v["pdf_path"])
    return Response(content=data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="book-v{v["n"]}.pdf"'})


class NextIn(BaseModel):
    date: Optional[str] = None
    note: str = Field(default="", max_length=200)


def today():
    return datetime.now(IST).date().isoformat()


def due(nx):
    d = (nx or {}).get("date")
    return None if not d else "Overdue" if d < today() else "Due today" if d == today() else None


@router.post("/customers/{fid}/next", summary="VVC2: next step — a date + a note; the Customers list shows Due today / Overdue on that date (empty date clears it)")
async def set_next(fid: str, b: NextIn, user=Depends(vvc1.edit)):
    await vvc1.customer(fid)
    if b.date:
        try:
            datetime.strptime(b.date, "%Y-%m-%d")
        except ValueError:
            raise AppError(400, "Pick a date", fields=["date"])
    nx = {"date": b.date, "note": b.note.strip(), "by": user["name"], "at": now_iso()} if b.date else None
    await db.projects.update_one({"id": fid}, {"$set": {"vv.next": nx, "updated_at": now_iso()}})
    if nx:
        await fam.log(fid, user["name"], f"Next step {b.date}: {nx['note'] or '—'}")
    return {"next": nx and {**nx, "due": due(nx)}}


@router.get("/projects/{pid}/tower-stats", summary="VVC2: per tower — customers, presented, confirmed (VV customers on its flats)")
async def tower_stats(pid: str, user=Depends(vvc1.view)):
    s = await vvc1.site_of(pid)
    towers = {u["id"]: u.get("tower_id") async for u in db.units.find({"site_id": s["id"]}, {"_id": 0, "id": 1, "tower_id": 1})}
    rows = [f async for f in db.projects.find({"kind": "family", "project_scope": s["id"], "archived": {"$ne": True}}, {"_id": 0, "id": 1, "flats.unit_id": 1, "vv.stage": 1})]
    met = set(await db.present_sessions.distinct("family_id", {"family_id": {"$in": [f["id"] for f in rows]}}))
    booked = set(await db.pre5_versions.distinct("family_id", {"family_id": {"$in": [f["id"] for f in rows]}}))
    out = {}
    for f in rows:
        st = vvc1.stage_of(f)
        for t in {towers.get(x["unit_id"]) for x in f.get("flats") or []} - {None}:
            c = out.setdefault(t, {"customers": 0, "presented": 0, "confirmed": 0})
            c["customers"] += 1
            c["presented"] += f["id"] in met or st in ("Presented", "Confirmed", "Handover")
            c["confirmed"] += f["id"] in booked or st in ("Confirmed", "Handover")
    return {"towers": out}


@router.get("/customers.csv", summary="VVC2: Customers as CSV (Owner / Sales Manager) — name, ref, stage, flats, members, primary phone, next step; no prices")
async def export(project: Optional[str] = None, user=Depends(vvc1.view)):
    vvc1.mover(user)
    s = await vvc1.site_of(project)
    rows = [f async for f in db.projects.find({"kind": "family", "project_scope": s["id"], "archived": {"$ne": True}},
                                              {"_id": 0, "id": 1, "ref": 1, "name": 1, "family.mobile": 1, "family.members": 1, "flats.unit_id": 1, "vv": 1, "updated_at": 1}).sort("name", 1)]
    names = await vvc1.flat_names({x["unit_id"] for f in rows for x in f.get("flats") or []})
    b = io.StringIO()
    w = csv.writer(b)
    w.writerow(["Family", "Ref", "Stage", "Flats", "Members", "Primary phone", "Next step", "Next step note", "Updated"])
    for f in rows:
        nx = (f.get("vv") or {}).get("next") or {}
        w.writerow([f["name"], f.get("ref"), vvc1.stage_of(f), "; ".join(names.get(x["unit_id"], {}).get("name", "") for x in f.get("flats") or []),
                    len(f["family"].get("members") or []), f["family"].get("mobile", ""), nx.get("date") or "", nx.get("note") or "", (f.get("updated_at") or "")[:10]])
    name = f"veena-vatika-customers-{today()}.csv"
    return Response(content=b.getvalue().encode("utf-8-sig"), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{name}"'})


async def booked_visit(family_id, vid):
    """visits.book hook: a VV customer at Lead moves to Visit booked (remembered, so cancelling that visit can undo it)."""
    f = await db.projects.find_one({"id": family_id, "kind": "family", "project_scope": {"$exists": True}}, {"_id": 0, "vv.stage": 1})
    if f and vvc1.stage_of(f) == "Lead":
        await db.projects.update_one({"id": family_id}, {"$set": {"vv.stage": "Visit booked", "vv.auto_visit": {"visit_id": vid, "from": "Lead"}, "updated_at": now_iso()},
                                                         "$push": {"vv.stage_log": {"stage": "Visit booked", "from": "Lead", "by": "Visit booked", "at": now_iso()}}})


async def cancelled_visit(v):
    """visits.cancel hook: if this visit set Visit booked automatically and no other visit is booked, go back to the earlier stage."""
    f = await db.projects.find_one({"id": v["family_id"], "kind": "family", "project_scope": {"$exists": True}}, {"_id": 0, "vv": 1})
    auto = ((f or {}).get("vv") or {}).get("auto_visit") or {}
    if not f or auto.get("visit_id") != v["id"] or vvc1.stage_of(f) != "Visit booked":
        return
    if await db.visits.count_documents({"family_id": v["family_id"], "status": "Booked", "id": {"$ne": v["id"]}}):
        return
    was = auto.get("from") or "Lead"
    await db.projects.update_one({"id": v["family_id"]}, {"$set": {"vv.stage": was, "updated_at": now_iso()}, "$unset": {"vv.auto_visit": ""},
                                                          "$push": {"vv.stage_log": {"stage": was, "from": "Visit booked", "by": "Visit cancelled", "at": now_iso()}}})
    await vvc1.fam.log(v["family_id"], "Visit cancelled", f"Stage Visit booked → {was} (visit {v.get('ref') or v['id']} cancelled)")



@router.get("/customers/{fid}/visits", summary="VVC2: this customer's visits (the existing visits engine), newest first")
async def visits_of(fid: str, user=Depends(vvc1.view)):
    import visits
    await vvc1.customer(fid)
    rows = [v async for v in db.visits.find({"family_id": fid}, {"_id": 0}).sort("start", -1).limit(30)]
    out = []
    for v in rows:
        r = visits.vrow(v, user, {})
        out.append({k: r.get(k) for k in ("id", "type", "status", "start", "end", "consultant_name", "when", "when_label", "label") if k in r} | {"start": v.get("start"), "status": v.get("status")})
    return {"visits": out}
