"""FM2 — flat-specific options curation on /studio/fit: choose a library picture per option, approve / reject dropped VV pictures by hand (no paid judge),
pin / hide / reorder per flat type, "Made for your flat" designs + covers, captions + private staff notes with history and undo, picture-card tag fixes,
"Most needed pictures", render kit ZIP + bulk drop by kit code, coverage. Zero AI calls."""
import asyncio
import hashlib
import io
import uuid
import re
import zipfile
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Response, UploadFile
from pydantic import BaseModel, Field

import fit as FIT
from core import AppError, db, now_iso
from routes_studio import editor

router = APIRouter(prefix="/api/fm2", tags=["FM2 options curation"])
SIZE = "SML"
TYPE_FIELD = {"Beds": "bed_type", "Sofa": "sofa_type", "Kitchen": "kitchen_shape", "False ceiling": "ceiling_type", "Storage": "storage_type"}
CODE_RX = re.compile(r"(?<![A-Za-z0-9])K([0-9A-F]{6})(?![A-Za-z0-9])", re.I)  # hex only; every match is tried against the kit list


def kit_code(oid):
    return "K" + hashlib.sha1(oid.encode()).hexdigest()[:6].upper()


async def option_ctx(oid):
    gid = FIT.group_of_option(oid)
    c, o = FIT.find_option(await FIT.group_cells(gid), oid)
    g = await db.fit_rooms.find_one({"id": gid}, {"_id": 0, "room_def": 1, "kind": 1}) or {}
    return gid, c, o, {**(g.get("room_def") or {}), "kind": g.get("kind")}


async def rooms_in_group(gid):
    n = 0
    async for d in db.fit_layouts.find({"rooms.group_id": gid}, {"_id": 0, "rooms.group_id": 1}):
        n += sum(1 for r in d["rooms"] if r["group_id"] == gid)
    return n


def card_val(card, field):
    v = card.get(field)
    return (v or {}).get("v") if isinstance(v, dict) else v


def warnings(card, c, o, rd):
    """REQ-915: warn, never block."""
    w = []
    kind = (rd.get("kind") or c.get("room_def", {}).get("kind") or "").lower()
    rc = (card.get("room_class") or "").lower()
    fits = {"False ceiling": {"ceiling"}, "Storage": {"tv_wall", "wardrobe_wall"}}.get(c["category"], set())  # close-ups made for this category fit any room
    if kind == "bedroom":
        fits = fits | {"kids"}
    if "dining" in (rd.get("name") or c.get("room") or "").lower():
        fits = fits | {"dining"}  # a living-and-dining room is both
    if kind and rc and rc not in fits and kind.split("_")[0] not in rc and rc.split("_")[0] not in kind:
        w.append(f"Picture is of a {FIT.ROOM_NAME.get(rc, rc)}, this option is for a {kind.replace('_', ' ')}")
    band = card.get("size_band")
    rband = "S" if rd.get("L", 12) * rd.get("W", 10) < 110 else "M" if rd.get("L", 12) * rd.get("W", 10) < 180 else "L"
    if band in SIZE and SIZE.index(band) > SIZE.index(rband):
        w.append(f"Picture shows a larger room (size {band}) than this one ({rband})")
    f = TYPE_FIELD.get(c["category"])
    want, got = FIT.base_type(o).lower(), (card_val(card, f) or "").lower() if f else ""
    if f and got and got != "none" and got not in want and want not in got:
        a = lambda x: "an" if x[:1] in "aeiou" else "a"  # noqa: E731
        w.append(f"Picture shows {a(got)} {got}, this option is {a(want)} {want}")
    return w


async def history(oid, field, old, new, user, **extra):
    await db.fit_cur.update_one({"oid": oid}, {"$set": {"id": f"cur-{oid}", "oid": oid}, "$push": {"hist": {"at": now_iso(), "by": user["name"], "field": field, "old": old, "new": new, **extra}}},
                                upsert=True)


# ---------- choose / approve (REQ-914..918) ----------
@router.get("/library", summary="Picture cards to choose from: room, furniture type, level, size band, colours, words")
async def library(room: Optional[str] = None, level: Optional[str] = None, size: Optional[str] = None, kind: Optional[str] = None, colour: Optional[str] = None,
                  q: Optional[str] = None, option: Optional[str] = None, page: int = 0, user=Depends(editor)):
    f = {"kind": "db", "status": {"$in": ["Approved", "Pre-approved"]}}
    if room:
        f["room_class"] = {"$regex": f"^{re.escape(room)}"}
    if level:
        f["level_clip.v"] = level
    if size:
        f["size_band"] = size
    if colour:
        f["colours"] = {"$regex": re.escape(colour), "$options": "i"}
    if kind:
        f["$and"] = [{"$or": [{f"{x}.v": {"$regex": re.escape(kind), "$options": "i"}} for x in TYPE_FIELD.values()]}]
    if q:
        f["colours"] = {"$regex": re.escape(q), "$options": "i"}
    total = await db.fit_cards.count_documents(f)
    cards = [x async for x in db.fit_cards.find(f, {"_id": 0}).sort("id", 1).skip(page * 24).limit(24)]
    pics = await FIT.pictures_of({x["id"] for x in cards})
    ctx = await option_ctx(option) if option else None
    return {"cards": [{"id": x["id"], "picture": pics[x["id"]], "room": FIT.ROOM_NAME.get(x.get("room_class"), x.get("room_class")), "size_band": x.get("size_band"),
                       "level": card_val(x, "level_clip") or x.get("level"), "colours": x.get("colours") or [],
                       "types": {k: card_val(x, v) for k, v in TYPE_FIELD.items() if card_val(x, v) not in (None, "none")},
                       "warnings": warnings(x, ctx[1], ctx[2], ctx[3]) if ctx else []} for x in cards if x["id"] in pics], "page": page, "more": (page + 1) * 24 < total}


class Choose(BaseModel):
    picture_id: Optional[str] = None
    vv_id: Optional[str] = None


@router.post("/options/{oid}/choose", summary="Set the picture of this option (library picture or a VV original); shared by every room within ±4″; warns, never blocks")
async def choose(oid: str, b: Choose, user=Depends(editor)):
    gid, c, o, rd = await option_ctx(oid)
    cur = await db.fit_cur.find_one({"oid": oid}, {"_id": 0}) or {}
    if b.picture_id:
        card = await db.fit_cards.find_one({"id": b.picture_id}, {"_id": 0})
        if not card or not await FIT.pictures_of({b.picture_id}):
            raise AppError(404, "That picture is not in the approved library")
        pic, warn = {"kind": "picture", "id": b.picture_id}, warnings(card, c, o, rd)
    elif b.vv_id:
        if not await db.eng0_pictures.find_one({"id": b.vv_id, "slot_id": oid, "judge.pass": True, "archived": {"$exists": False}}, {"_id": 1}):
            raise AppError(404, "Approve this VV picture first")
        pic, warn = {"kind": "vv", "id": b.vv_id}, []
    else:
        pic, warn = None, []
    await history(oid, "picture", cur.get("pic"), pic, user, old_shared=cur.get("shared_from"))
    await db.fit_cur.update_one({"oid": oid}, {"$set": {"id": f"cur-{oid}", "oid": oid, "group_id": gid, "pic": pic, "shared_from": None, "at": now_iso(), "by": user["name"]}}, upsert=True)
    await share_choice(gid, c, o, pic if (pic or {}).get("kind") == "picture" else None, oid)
    return {"ok": True, "warnings": warn, "also_used": await also_used(oid)}


async def share_choice(gid, c, o, pic, src):
    """REQ-918 (root decision): a chosen library picture is shared by every room within ±4″ of this one — library and plan-derived rooms alike —
    on that room's option of the same category, level and furniture type; options stay per room. Never overwrites a room's own choice."""
    g0 = await db.fit_rooms.find_one({"id": gid}, {"_id": 0, "kind": 1, "a_in": 1, "b_in": 1})
    want = FIT.base_type(o)
    out = []
    async for g in db.fit_rooms.find({"id": {"$ne": gid}, "kind": g0["kind"], "cells": {"$ne": None}, "a_in": {"$gte": g0["a_in"] - FIT.LIKE, "$lte": g0["a_in"] + FIT.LIKE},
                                      "b_in": {"$gte": g0["b_in"] - FIT.LIKE, "$lte": g0["b_in"] + FIT.LIKE}}, {"_id": 0, "id": 1}):
        cells = await FIT.group_cells(g["id"])
        twins = [x for cc in cells if cc["category"] == c["category"] for x in cc["options"] if x["level"] == o["level"] and FIT.base_type(x) == want]
        if not twins:
            continue
        twin = min(twins, key=lambda x: abs(x["n"] - o["n"]))
        mine = await db.fit_cur.find_one({"oid": twin["id"]}, {"_id": 0, "pic": 1, "shared_from": 1}) or {}
        if mine.get("pic") and mine.get("shared_from") != src:
            continue  # the room's own choice (or another room's share) wins
        await db.fit_cur.update_one({"oid": twin["id"]}, {"$set": {"id": f"cur-{twin['id']}", "oid": twin["id"], "group_id": g["id"], "pic": pic, "shared_from": src if pic else None,
                                                                   "at": now_iso()}}, upsert=True)
        out.append(g["id"])
    return out


async def also_used(oid):
    gids = [FIT.group_of_option(oid)] + [x["group_id"] async for x in db.fit_cur.find({"shared_from": oid}, {"_id": 0, "group_id": 1})]
    return sum([await rooms_in_group(g) for g in gids])


@router.post("/vv/{pid}/{verdict}", summary="Approve or reject a dropped VV picture by hand (no paid judge); approved ones show in meetings at once as 'VV visualisation'")
async def review(pid: str, verdict: str, user=Depends(editor)):
    if verdict not in ("approve", "reject"):
        raise AppError(400, "approve or reject")
    p = await db.eng0_pictures.find_one({"id": pid, "archived": {"$exists": False}}, {"_id": 0, "slot_id": 1, "judge": 1})
    if not p:
        raise AppError(404, "No such picture")
    j = {"pass": verdict == "approve", "manual": True, "by": user["name"], "at": now_iso(), "was": p.get("judge")}
    await db.eng0_pictures.update_one({"id": pid}, {"$set": {"judge": j, "fm2_reviewed": True}})
    await history(p["slot_id"], "vv", pid, verdict, user)
    return {"ok": True, "judge": {k: j[k] for k in ("pass", "manual", "by", "at")}}


@router.get("/vv/{pid}.jpg", summary="A dropped VV picture for review (Owner + Designer; never served to meeting / TV / public until approved)")
async def vv_jpg(pid: str, user=Depends(editor)):
    from storage import get_object
    from starlette.concurrency import run_in_threadpool
    p = await db.eng0_pictures.find_one({"id": pid}, {"_id": 0, "path": 1})
    if not p:
        raise AppError(404, "No such picture")
    return Response((await run_in_threadpool(get_object, p["path"]))[0], media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


# ---------- captions, notes, history, undo (REQ-924, 925) ----------
class OptionPatch(BaseModel):
    caption: Optional[str] = Field(default=None, max_length=160)
    note: Optional[str] = Field(default=None, max_length=1000)


@router.patch("/options/{oid}", summary="Edit the fit caption (shown to the family) or the private staff note (never in the meeting or on the TV)")
async def patch_option(oid: str, b: OptionPatch, user=Depends(editor)):
    gid = (await option_ctx(oid))[0]
    cur = await db.fit_cur.find_one({"oid": oid}, {"_id": 0}) or {}
    upd = {k: (v.strip() or None) for k, v in b.model_dump(exclude_none=True).items()}
    upd = {k: v for k, v in upd.items() if v != cur.get(k)}  # unchanged fields leave no history (Undo reverts the real change)
    for k, v in upd.items():
        await history(oid, k, cur.get(k), v, user)
    await db.fit_cur.update_one({"oid": oid}, {"$set": {"oid": oid, "group_id": gid, **upd}}, upsert=True)
    return {"ok": True}


@router.get("/options/{oid}/history", summary="Per-option history (who, when, what) — newest first")
async def option_history(oid: str, user=Depends(editor)):
    cur = await db.fit_cur.find_one({"oid": oid}, {"_id": 0}) or {}
    return {"history": list(reversed(cur.get("hist") or [])), "also_used": await also_used(oid)}


@router.post("/options/{oid}/undo", summary="Undo the last change of this option (picture, caption, note or a VV verdict)")
async def undo(oid: str, user=Depends(editor)):
    cur = await db.fit_cur.find_one({"oid": oid}, {"_id": 0}) or {}
    h = (cur.get("hist") or [])
    if not h:
        raise AppError(409, "Nothing to undo")
    last = h[-1]
    if last["field"] == "vv":
        p = await db.eng0_pictures.find_one({"id": last["old"]}, {"_id": 0, "judge": 1})
        await db.eng0_pictures.update_one({"id": last["old"]}, {"$set": {"judge": (p.get("judge") or {}).get("was") or {"pending": "Judge waits"}}, "$unset": {"fm2_reviewed": 1}})
        upd = {}
    else:
        upd = {"pic" if last["field"] == "picture" else last["field"]: last["old"]}
        if last["field"] == "picture" and last.get("old_shared"):  # it came from a room like this one: follow that room's picture as it is now
            src = await db.fit_cur.find_one({"oid": last["old_shared"]}, {"_id": 0, "pic": 1}) or {}
            sp = src.get("pic") if (src.get("pic") or {}).get("kind") == "picture" else None
            upd.update(pic=sp, shared_from=last["old_shared"] if sp else None)
        elif last["field"] == "picture":
            upd["shared_from"] = None
    await db.fit_cur.update_one({"oid": oid}, {"$set": upd, "$pop": {"hist": 1}} if upd else {"$pop": {"hist": 1}})
    if last["field"] == "picture":
        gid, c, o, _ = await option_ctx(oid)
        own = (last["old"] or {}).get("kind") == "picture" and not last.get("old_shared")
        await share_choice(gid, c, o, last["old"] if own else None, oid)
    return {"ok": True, "undone": last}


# ---------- per flat type: pin / hide / order, Made for your flat (REQ-922, 923) ----------
class FlatPatch(BaseModel):
    pins: Optional[List[str]] = None
    hidden: Optional[List[str]] = None
    order: Optional[Dict[str, List[str]]] = None
    made_for: Optional[Dict[str, List[str]]] = None
    covers: Optional[Dict[str, Optional[str]]] = None


@router.get("/layouts/{lid}", summary="This flat type's curation: pins, hidden, order, Made for your flat, covers + the designs to choose from")
async def flat(lid: str, user=Depends(editor)):
    d = await db.fit_flat.find_one({"layout_id": lid}, {"_id": 0}) or {"layout_id": lid}
    fl = await FIT.fit_of(lid)
    designs = [{"style_id": p["style_id"], "style_no": p.get("style_no"), "theme": p["theme"], "name": p.get("name")}
               async for p in db.packages.find({"layout_id": lid, "active_rev": {"$ne": None}}, {"_id": 0, "style_id": 1, "style_no": 1, "theme": 1, "name": 1}).sort("style_no", 1)]
    return {**d, "designs": designs, "ranking": (fl or {}).get("ranking")}


@router.patch("/layouts/{lid}", summary="Pin / hide / reorder options and change 'Made for your flat' designs + covers for this flat type")
async def patch_flat(lid: str, b: FlatPatch, user=Depends(editor)):
    if not await db.layouts.find_one({"id": lid}, {"_id": 1}):
        raise AppError(404, "No such flat type")
    upd = b.model_dump(exclude_none=True)
    old = await db.fit_flat.find_one({"layout_id": lid}, {"_id": 0}) or {}
    await db.fit_flat.update_one({"layout_id": lid}, {"$set": {"id": f"flat-{lid}", "layout_id": lid, **upd, "at": now_iso(), "by": user["name"]},
                                                      "$push": {"hist": {"at": now_iso(), "by": user["name"], "old": {k: old.get(k) for k in upd}}}}, upsert=True)
    return {"ok": True}


@router.post("/layouts/{lid}/undo", summary="Undo the last pin / hide / order / Made-for-your-flat change")
async def undo_flat(lid: str, user=Depends(editor)):
    d = await db.fit_flat.find_one({"layout_id": lid}, {"_id": 0}) or {}
    if not d.get("hist"):
        raise AppError(409, "Nothing to undo")
    await db.fit_flat.update_one({"layout_id": lid}, {"$set": {k: v for k, v in d["hist"][-1]["old"].items()}, "$pop": {"hist": 1}})
    return {"ok": True}


# ---------- tag fixes (REQ-926) ----------
class TagFix(BaseModel):
    field: str
    value: str = Field(max_length=60)


REVIEWED_TAG = {"FC": "ceiling_type", "BED": "bed_type", "SOF": "sofa_type", "KIT": "kitchen_shape", "WR": "storage_type", "TV": "storage_type", "CR": "storage_type"}


@router.post("/cards/{pid}/tag", summary="Fix a wrong tag on a picture card (e.g. ceiling 'coffered ceiling' → 'slat wall'); future matching uses it")
async def fix_tag(pid: str, b: TagFix, user=Depends(editor)):
    fields = set(TYPE_FIELD.values()) | {"room_class", "size_band", "lighting", "level_clip"}
    if b.field not in fields:
        raise AppError(400, f"Fixable tags: {', '.join(sorted(fields))}")
    card = await db.fit_cards.find_one({"id": pid}, {"_id": 0, b.field: 1, "reviewed": 1})
    if card is None:
        raise AppError(404, "No such picture card")
    rv = card.get("reviewed") or {}
    extra = {"reviewed.type": b.value} if REVIEWED_TAG.get(rv.get("cat")) == b.field else {}  # QA1: FM4 reviewed cards match on reviewed.type — the fix must reach it
    val = {"v": b.value, "p": 1.0, "fixed_by": user["name"], "fixed_at": now_iso(), "was": card.get(b.field)} if b.field not in ("room_class", "size_band", "lighting") else b.value
    stamp = now_iso().replace("+00:00", "Z")  # a new carded_at re-runs the group fills with the fixed tag
    await db.fit_cards.update_one({"id": pid}, {"$set": {b.field: val, "carded_at": stamp, **extra}, "$push": {"tag_fixes": {"field": b.field, "value": b.value, "by": user["name"], "at": now_iso()}}})
    return {"ok": True}


# ---------- most needed + render kit + bulk drop (REQ-919..921) ----------
async def empty_options(lid=None):
    q = {"layout_id": lid} if lid else {}
    out = {}
    async for d in db.fit_layouts.find(q, {"_id": 0, "layout_id": 1}):
        lay = await db.layouts.find_one({"id": d["layout_id"]}, {"_id": 0, "code": 1, "key": 1, "name": 1, "site_id": 1, "archived": 1})
        if not lay or lay.get("archived"):
            continue
        rooms = await FIT.fit_rooms_view(await FIT.fit_of(d["layout_id"]), layout_id=d["layout_id"])
        for r in rooms:
            for cat in r["categories"]:
                for o in cat["options"]:
                    x = out.setdefault(o["id"], {"oid": o["id"], "group_id": r["group_id"], "room": r["name"], "category": cat["category"], "type": o["type"],
                                                 "level": o["level_label"], "caption": o["caption"], "empty": not o["picture"], "layouts": set(), "kit": kit_code(o["id"])})
                    x["layouts"].add(d["layout_id"])
    return out


@router.get("/needed", summary="Most needed pictures: empty options ranked by the real flats (and meetings) they serve")
async def needed(user=Depends(editor)):
    ops = [x for x in (await empty_options()).values() if x["empty"]]
    flats, meets = {}, {}
    for lid in {lid for x in ops for lid in x["layouts"]}:
        units = [u["id"] async for u in db.units.find({"layout_id": lid, "test_only": {"$ne": True}}, {"_id": 0, "id": 1})]
        flats[lid] = len(units)
        meets[lid] = await db.present_sessions.count_documents({"unit_id": {"$in": units}}) if units else 0
    rows = [{**{k: v for k, v in x.items() if k != "layouts"}, "flats": sum(flats[i] for i in x["layouts"]), "meetings": sum(meets[i] for i in x["layouts"]),
             "flat_types": sorted({c.get("code") or "?" async for c in db.layouts.find({"id": {"$in": list(x["layouts"])}}, {"_id": 0, "code": 1})})} for x in ops]
    rows.sort(key=lambda r: (-r["flats"], -r["meetings"], r["oid"]))
    return {"needed": rows[:200], "total": len(rows)}


@router.get("/layouts/{lid}/kit.zip", summary="Render kit for this flat type: per empty option its prompt, to-scale sketch, grey-box view and kit code (name your files with the code)")
async def kit_zip(lid: str, user=Depends(editor)):
    import eng0
    import eng0_fit as F
    ops = [x for x in (await empty_options(lid)).values() if x["empty"]]
    if not ops:
        raise AppError(409, "Every option of this flat type already has a picture")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        lines = ["Kit code\tRoom\tCategory\tOption\tLevel"]
        for x in ops:
            gid, c, o, rd = await option_ctx(x["oid"])
            folder = f"{x['kit']}_{re.sub(r'[^A-Za-z0-9]+', '-', x['room'])}_{re.sub(r'[^A-Za-z0-9]+', '-', x['category'])}_{o['n']}"
            z.writestr(f"{folder}/prompt.txt", eng0.kit_prompt({**c, "room": x["room"], "L": c["room_def"]["L"], "W": c["room_def"]["W"]}, o)
                       + f"\n\nKit code: {x['kit']} — put it in the picture's file name, e.g. {x['kit']}.jpg\n")
            z.writestr(f"{folder}/sketch.png", F.sketch_png(c, o))
            z.writestr(f"{folder}/greybox.png", F.greybox_png(c, o))
            await db.fit_kits.update_one({"code": x["kit"]}, {"$set": {"code": x["kit"], "oid": x["oid"]}}, upsert=True)
            lines.append(f"{x['kit']}\t{x['room']}\t{x['category']}\t{o['n']}\t{x['level']}")
        z.writestr("README.txt", "VV Interio render kit — one folder per empty option. Name each finished picture with its kit code (e.g. KAB12CD.jpg or "
                   "bedroom_KAB12CD_v2.png) and drop them all at once on /studio/fit → Bulk drop.\n\n" + "\n".join(lines) + "\n")
    lay = await db.layouts.find_one({"id": lid}, {"_id": 0, "code": 1, "key": 1})
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="render-kit-{(lay or {}).get("code") or lid}.zip"'})


@router.post("/bulk-drop", summary="Drop many pictures whose file names carry kit codes: each lands on its option (judge waits — approve by hand); lists the ones it could not place")
async def bulk_drop(files: List[UploadFile] = File(...), user=Depends(editor)):
    import eng0_ai as AI
    from storage import put_object
    placed, missed, todo = [], [], []
    for f in files:
        codes = ["K" + m.group(1).upper() for m in CODE_RX.finditer(re.sub(r"[_.-]", " ", f.filename))]
        k = None
        for c in codes:
            k = await db.fit_kits.find_one({"code": c}, {"_id": 0})
            if k:
                break
        if not k:
            missed.append({"file": f.filename, "why": "no kit code in the file name" if not codes else f"unknown kit code {codes[0]} (download the render kit first)"})
            continue
        data = await f.read(FIT.MAX_DROP + 1)
        if len(data) > FIT.MAX_DROP:
            missed.append({"file": f.filename, "why": f"too large (max {FIT.MAX_DROP // (1024 * 1024)} MB)"})
            continue
        try:
            jpg = AI.jpeg(data, 1600, 88)
        except Exception:
            missed.append({"file": f.filename, "why": "not a picture"})
            continue
        gid, c, o, rd = await option_ctx(k["oid"])
        pid = uuid.uuid4().hex[:12]
        path = f"vv-interio/eng0/owner/{pid}.jpg"
        await asyncio.to_thread(put_object, path, jpg, "image/jpeg")
        await db.eng0_pictures.insert_one({"id": pid, "slot_id": o["id"], "room": c["room"], "category": c["category"], "level": o["level"], "source": "owner",
                                           "model": f"{user.get('role', 'Designer')} upload", "method": f"bulk drop {f.filename}", "prompt": None, "path": path, "cost_inr": 0.0,
                                           "licence": "VV original", "created_at": now_iso(), "card": None, "card_pending": True,
                                           "judge": {"pending": "Judge waits: approve by hand (no AI call made)"}})
        placed.append({"file": f.filename, "kit": k["code"], "oid": k["oid"], "picture_id": pid})
        todo.append((pid, jpg))
    job = uuid.uuid4().hex[:10]
    await db.fm2_jobs.insert_one({"id": job, "total": len(todo), "done": 0, "at": now_iso()})
    if todo:
        asyncio.create_task(build_cards(job, todo))
    return {"placed": placed, "missed": missed, "job": job, "cards_total": len(todo)}


async def build_cards(job, todo):
    """Picture cards (local, no AI) are slow — built after the drop returns; the page shows 'cards n/N'."""
    import eng0
    for pid, jpg in todo:
        try:
            card = await asyncio.to_thread(eng0.local_card, jpg)
            await db.eng0_pictures.update_one({"id": pid}, {"$set": {"card": card}, "$unset": {"card_pending": 1}})
        except Exception:  # a card is a nicety; the picture is placed and reviewable without it
            await db.eng0_pictures.update_one({"id": pid}, {"$unset": {"card_pending": 1}})
        await db.fm2_jobs.update_one({"id": job}, {"$inc": {"done": 1}})


@router.get("/bulk-drop/{job}", summary="Progress of the picture cards of one bulk drop")
async def bulk_progress(job: str, user=Depends(editor)):
    j = await db.fm2_jobs.find_one({"id": job}, {"_id": 0})
    if not j:
        raise AppError(404, "No such drop")
    return j


# ---------- coverage (REQ-927) ----------
@router.get("/coverage", summary="% of options with a real picture, per flat type and per project")
async def coverage(user=Depends(editor)):
    per, sites = [], {}
    async for d in db.fit_layouts.find({}, {"_id": 0, "layout_id": 1}):
        lay = await db.layouts.find_one({"id": d["layout_id"], "archived": {"$ne": True}}, {"_id": 0, "code": 1, "key": 1, "name": 1, "site_id": 1})
        if not lay:
            continue
        rooms = await FIT.fit_rooms_view(await FIT.fit_of(d["layout_id"]), layout_id=d["layout_id"])
        ops = [o for r in rooms for c in r["categories"] for o in c["options"]]
        n = sum(1 for o in ops if o["picture"])
        per.append({"layout_id": d["layout_id"], "code": lay.get("code") or lay.get("key"), "name": lay["name"], "options": len(ops), "with_picture": n,
                    "pct": round(100 * n / len(ops), 1) if ops else 0, "vv": sum(1 for o in ops if o["source"] == FIT.VV_LABEL)})
        units = await db.units.distinct("site_id", {"layout_id": d["layout_id"], "test_only": {"$ne": True}})
        for sid in set(units) | ({lay["site_id"]} if lay.get("site_id") else set()):
            s = sites.setdefault(sid, {"options": 0, "with_picture": 0})
            s["options"] += len(ops)
            s["with_picture"] += n
    names = {s["id"]: s.get("name") async for s in db.sites.find({"id": {"$in": list(sites)}}, {"_id": 0, "id": 1, "name": 1})}
    proj = [{"site_id": k, "project": names.get(k), **v, "pct": round(100 * v["with_picture"] / v["options"], 1) if v["options"] else 0} for k, v in sites.items() if k in names]
    return {"flat_types": sorted(per, key=lambda x: -x["pct"]), "projects": sorted(proj, key=lambda x: -x["pct"])}
