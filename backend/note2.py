"""NOTE2 — numbered notes on every presentation step (per room where the step is room-wise, + Whole home) and one note per hearted item.
db.step_notes {family_id, unit_id, kind: "step"|"item", key, step, room, points | text, title, rev, by, at}; every save audited (db.step_notes_audit),
10 s Undo. Staff edit, the Estimator reads; never on TV / share / public / microsite. NOTE1 (db.sum_notes) is untouched."""
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import note1
from core import AppError, db, now_iso
from families import front

router = APIRouter(prefix="/api/note2", tags=["NOTE2 notes on every step + item notes"])
STEPS = [("home", "Your home"), ("homesite", "Home"), ("indesign", "InDesign"), ("vibe", "Vibe board"), ("pattern", "Pattern"), ("specific", "Specific"), ("inspirational", "Inspirational"),
         ("woa", "World of Aesthetics"), ("products", "Products"), ("colours", "Colours"), ("jewels", "Home Jewels"), ("heart", "Heart"), ("summary", "Summary")]
LABEL = dict(STEPS)
ORDER = {k: i for i, (k, _) in enumerate(STEPS)}
MAX_POINTS, MAX_LEN = 30, 500
UNDO_S = 10
P = {"_id": 0, "session_id": 0}


async def ctx(sid):
    return await note1.ctx(sid)


async def rooms(fid, uid):
    return await note1.rooms_of(fid, uid) + [{"id": "whole", "name": "Whole home"}]


def out(d):
    return {k: d.get(k) for k in ("step", "room", "points", "text", "title", "item_key", "rev", "by", "at")}


async def docs(fid, uid):
    return [d async for d in db.step_notes.find({"family_id": fid, "unit_id": uid}, P)]


@router.get("/{sid}", summary="NOTE2: this meeting's step notes + item notes in one call (the UI loads it once per meeting)")
async def get_notes(sid: str, user=Depends(note1.readers)):
    try:
        fid, uid = await ctx(sid)
    except AppError as e:
        if e.status != 400:
            raise
        return {"no_flat": True, "rooms": [], "steps": {}, "items": {}, "can_edit": False, "limits": {"len": MAX_LEN, "points": MAX_POINTS}}
    ds = await docs(fid, uid)
    return {"rooms": await rooms(fid, uid), "steps": {d["key"]: out(d) for d in ds if d["kind"] == "step"},
            "items": {d["item_key"]: out(d) for d in ds if d["kind"] == "item"}, "can_edit": user["role"] != "Estimator",
            "labels": LABEL, "limits": {"len": MAX_LEN, "points": MAX_POINTS}}


class StepIn(BaseModel):
    step: str
    room: str = "whole"
    points: List[str] = Field(default_factory=list)
    base_rev: Optional[int] = None


class ItemIn(BaseModel):
    key: str = Field(..., max_length=200)
    text: str = ""
    title: str = Field("", max_length=160)
    step: Optional[str] = None
    room: Optional[str] = None


def check_len(ps):
    if any(len(p) > MAX_LEN for p in ps):
        raise AppError(422, f"Up to {MAX_LEN} characters a point", fields=["points"])


async def save(sid, q, doc, user, empty):
    prev = await db.step_notes.find_one(q, {"_id": 0})
    at = now_iso()
    new = None if empty else {**q, **doc, "rev": (prev or {}).get("rev", 0) + 1, "by": user["name"], "at": at, "session_id": sid}
    if new:
        await db.step_notes.update_one(q, {"$set": new}, upsert=True)
    elif prev:
        await db.step_notes.delete_one(q)
    undo = uuid.uuid4().hex[:12]
    await db.step_notes_audit.insert_one({"id": undo, **q, "before": prev, "after": new, "by": user["name"], "at": at})
    return {**out(new or {**q, **doc, "rev": 0}), "undo_id": undo}


@router.put("/{sid}/step", summary="NOTE2: save one step's points for a room (or Whole home); ≤30 points, ≤500 characters each; empty → removed; 10 s Undo")
async def save_step(sid: str, b: StepIn, user=Depends(front)):
    fid, uid = await ctx(sid)
    if b.step not in LABEL:
        raise AppError(404, "No such step")
    if b.room != "whole" and b.room not in {r["id"] for r in await rooms(fid, uid)}:
        raise AppError(404, "No such room in this flat")
    ps = [p.strip() for p in b.points if p and p.strip()]
    check_len(ps)
    if len(ps) > MAX_POINTS:
        raise AppError(422, f"Up to {MAX_POINTS} points for a step and room", fields=["points"])
    q = {"family_id": fid, "unit_id": uid, "kind": "step", "key": f"{b.step}|{b.room}"}
    return await save(sid, q, {"step": b.step, "room": b.room, "points": ps}, user, not ps)


@router.put("/{sid}/item", summary="NOTE2: the note on one hearted / selected item (≤500 characters); empty → removed; 10 s Undo")
async def save_item(sid: str, b: ItemIn, user=Depends(front)):
    fid, uid = await ctx(sid)
    t = b.text.strip()
    check_len([t])
    q = {"family_id": fid, "unit_id": uid, "kind": "item", "key": f"item|{b.key}"}
    return await save(sid, q, {"item_key": b.key, "text": t, "title": b.title.strip(), "step": b.step if b.step in LABEL else None, "room": b.room}, user, not t)


class UndoIn(BaseModel):
    undo_id: str


@router.post("/{sid}/undo", summary="NOTE2: undo a save within 10 s (restores exactly what was there before)")
async def undo(sid: str, b: UndoIn, user=Depends(front)):
    fid, uid = await ctx(sid)
    a = await db.step_notes_audit.find_one({"id": b.undo_id, "family_id": fid, "unit_id": uid}, {"_id": 0})
    if not a or a.get("undone"):
        raise AppError(404, "Nothing to undo")
    if (datetime.now(timezone.utc) - datetime.fromisoformat(a["at"])).total_seconds() > UNDO_S:
        raise AppError(409, "Undo is only possible for 10 seconds")
    q = {"family_id": fid, "unit_id": uid, "kind": a["kind"], "key": a["key"]}
    if a["before"]:
        await db.step_notes.replace_one(q, a["before"], upsert=True)
    else:
        await db.step_notes.delete_one(q)
    await db.step_notes_audit.update_one({"id": b.undo_id}, {"$set": {"undone": True, "undone_by": user["name"], "undone_at": now_iso()}})
    return {"before": out(a["before"]) if a["before"] else None, "kind": a["kind"], "key": a["key"]}


async def grouped(fid, uid, mask=False):
    """[{step, label, rooms: [{room, name, points, items: [{key, title, text}]}]}] in step order, then room-plan order (Whole home last)."""
    ds = await docs(fid, uid)
    if not ds:
        return []
    rs = await rooms(fid, uid)
    names, rord = {r["id"]: r["name"] for r in rs}, {r["id"]: i for i, r in enumerate(rs)}
    m = note1.mask if mask else (lambda x: x)
    g = {}
    for d in ds:
        st, rm = d.get("step") or "heart", d.get("room") or "whole"
        cell = g.setdefault(st, {}).setdefault(rm, {"room": rm, "name": names.get(rm, "Whole home" if rm == "whole" else "Earlier room"), "points": [], "items": []})
        if d["kind"] == "step":
            cell["points"] = [m(p) for p in d.get("points") or []]
        else:
            cell["items"].append({"key": d["item_key"], "title": m(d.get("title") or "Item"), "text": m(d.get("text") or "")})
    return [{"step": st, "label": LABEL.get(st, st), "rooms": sorted(v.values(), key=lambda c: rord.get(c["room"], 999))} for st, v in sorted(g.items(), key=lambda x: ORDER.get(x[0], 99))]


async def sig_rows(fid, uid):
    """CONF2 sel_sig input: any note add / edit / delete changes it (nothing saved → [] → the hash stays as before NOTE2)."""
    return sorted(([d["key"], d.get("points"), d.get("text"), d.get("room")] for d in await docs(fid, uid)), key=lambda r: r[0])


async def for_book(fid, uid):
    """Masked (no prices): step groups + {item key: note} for the book (frozen into a version at Confirm)."""
    gs = await grouped(fid, uid, mask=True)
    items = {i["key"]: i["text"] for g in gs for c in g["rooms"] for i in c["items"]}
    return {"steps": gs, "items": items}


def pages(n2, eyebrow=None):
    """One "Notes · <Step>" section per step: '<Room> — point' lines and '<Item> — note' lines (kind "notes": never on the TV)."""
    out_ = []
    for g in (n2 or {}).get("steps") or []:
        lines = [f"{c['name']} — {p}" for c in g["rooms"] for p in c["points"]] + [f"{c['name']} · {i['title']} — {i['text']}" for c in g["rooms"] for i in c["items"]]
        out_ += [{**pg, "note2": True} for pg in note1.pages_of(f"Notes · {g['label']}", lines, 1, eyebrow)]
    return out_


def public(b):
    """Family-facing copies (share link, its media, TV): no NOTE2 pages, no item notes; pages renumbered. The staff version PDF keeps them."""
    pages = [{**{k: v for k, v in pg.items()}, **{k: [{a: x for a, x in it.items() if a != "note2"} if isinstance(it, dict) else it for it in pg[k]]
                                                    for k in ("items", "hearts", "pieces") if isinstance(pg.get(k), list)}}
             for pg in b["pages"] if not pg.get("note2")]
    for i, pg in enumerate(pages):
        pg["n"] = i + 1
    return {**b, "pages": pages, "total": len(pages)}


@router.get("/families/{fid}", summary="NOTE2: the family's live step + item notes per flat (profile Overview); staff only")
async def family_notes(fid: str, user=Depends(note1.readers)):
    units = await db.step_notes.distinct("unit_id", {"family_id": fid})
    return {"flats": [{"unit_id": u, "groups": await grouped(fid, u)} for u in units]}
