"""MB23 board library: coverage dashboard per style, "Needs images" queue, cut-out and CC0 material supply, library boards (read-only)."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import AppError, db, now_iso, owner_only
from posters import studio

router = APIRouter(prefix="/api/mb23", tags=["MB23 board library"])
NEED = {"rooms": 12, "cutouts": 8, "materials": 8}


@router.get("/coverage", summary="Per-style supply (room photos / cut-outs / materials), board counts and the Needs-images queue")
async def coverage(user=Depends(studio)):
    cut = {c["asset_id"] async for c in db.board_cutouts.find({}, {"_id": 0, "asset_id": 1})}
    rows, heroes = {}, {}
    async for b in db.boards.find({"mb23": True}, {"_id": 0, "style": 1, "level": 1, "hero_room": 1, "mb23_status": 1, "poster_pool": 1, "images": 1,
                                                   "material_kit": 1, "cutout_kit": 1, "poster": 1}):
        r = rows.setdefault(b["style"], {"style": b["style"], "level": b["level"], "boards": 0, "approved": 0, "foci": set(), "rooms": set(), "cutouts": set(), "materials": set()})
        r["boards"] += 1
        r["approved"] += b.get("mb23_status") == "approved"
        r["foci"].add(b["hero_room"])
        r["rooms"].update(b.get("poster_pool") or [])
        imgs = [i["asset_id"] for i in b.get("images") or []]
        r["cutouts"].update([a for a in imgs if a in cut] + (b.get("cutout_kit") or []))
        r["materials"].update([a for a in imgs if a not in cut] + (b.get("material_kit") or []))
        h = ((b.get("poster") or {}).get("slots") or {}).get("hero")
        if h and b.get("mb23_status") == "approved":
            heroes[h] = heroes.get(h, 0) + 1
    out = []
    for r in sorted(rows.values(), key=lambda r: r["style"]):
        r = {**r, "foci": sorted(r["foci"]), **{k: len(r[k]) for k in NEED}}
        r["meets"] = all(r[k] >= n for k, n in NEED.items())
        out.append(r)
    needs = [x async for x in db.board_needs.find({}, {"_id": 0}).sort([("style", 1), ("focus", 1)])]
    return {"styles": out, "need": NEED, "meeting": sum(r["meets"] for r in out), "approved": sum(r["approved"] for r in out),
            "boards": sum(r["boards"] for r in out), "hero_max": max(heroes.values() or [0]), "needs_images": needs}


@router.get("/supply", summary="Cut-outs (transparent PNG, background removed locally) or CC0 materials, each with licence and credit")
async def supply(kind: str = "cutouts", user=Depends(studio)):
    coll = db.board_cutouts if kind == "cutouts" else db.board_materials
    return {"items": [x async for x in coll.find({}, {"_id": 0}).sort("id", 1)]}


@router.get("/boards", summary="Library boards MB-…: level, palette names, mood words, story, linked designs, status")
async def boards(style: Optional[str] = None, focus: Optional[str] = None, user=Depends(studio)):
    q = {"mb23": True, **({"style": style} if style else {}), **({"hero_room": focus} if focus else {})}
    f = {"_id": 0, "code": 1, "name": 1, "style": 1, "level": 1, "hero_room": 1, "roles": 1, "mood_words": 1, "story": 1, "linked_designs": 1, "mb23_status": 1,
         "collection": 1, "indian_touch": 1, "mb23_hold": 1}
    rows = [b async for b in db.boards.find(q, f).sort("code", 1)]
    latest = {}
    async for r in db.poster_renders.find({"board_code": {"$in": [b["code"] for b in rows]}}, {"_id": 0, "board_code": 1, "asset_id": 1, "rendered_at": 1}).sort("rendered_at", 1):
        latest[r["board_code"]] = r["asset_id"]
    return {"boards": [{**b, "render_asset": latest.get(b["code"])} for b in rows]}


def plain(job, title):
    """A render QA failure in words the Owner can act on."""
    qa = job.get("qa") or {}
    tpl = (job.get("template") or "").replace("_", " ")
    if qa.get("overflow"):
        t = qa["overflow"][0]
        return f"The title \u201c{title}\u201d is too long for the {tpl} layout and runs past the poster edge" if t.upper() == title.upper() else \
            f"The text \u201c{t.strip()}\u2026\u201d does not fit its box in the {tpl} layout"
    if qa.get("empty"):
        return f"{len(qa['empty'])} photo boxes stayed empty in the {tpl} layout"
    if qa.get("broken"):
        return f"{len(qa['broken'])} pictures could not be loaded"
    return (job.get("reason") or "The render stopped").rstrip(".")


async def failed_renders():
    """R2.2: library boards (not held) whose latest render failed."""
    last = {}
    async for j in db.poster_jobs.find({"board_code": {"$regex": "^MB-"}}, {"_id": 0}).sort("created_at", 1):
        last[j["board_code"]] = j
    out = []
    async for b in db.boards.find({"mb23": True, "code": {"$in": [c for c, j in last.items() if j.get("state") == "failed"]}, "mb23_hold": {"$exists": False}},
                                  {"_id": 0, "code": 1, "name": 1, "style": 1, "hero_room": 1, "mb23_status": 1}).sort("code", 1):
        j = last[b["code"]]
        out.append({"code": b["code"], "style": b["style"], "hero_room": b["hero_room"], "status": b.get("mb23_status"), "template": j.get("template"),
                    "failed_at": j.get("finished_at"), "error": plain(j, b["name"])})
    return out


@router.get("/held", summary="MBR2: every held library board with what it still needs (count + kind), and a per-style summary of open needs; MBR3: AI-photo spend (₹ of ₹1,500) and image count")
async def held(user=Depends(studio)):
    rows = [x async for x in db.mbr2_held.find({}, {"_id": 0}).sort("code", 1)]
    live = {b["code"]: b.get("mb23_status") async for b in db.boards.find({"code": {"$in": [r["code"] for r in rows]}}, {"_id": 0, "code": 1, "mb23_status": 1, "mb23_hold": 1}) if b.get("mb23_hold")}
    rows = [r for r in rows if r["code"] in live]  # a rescued board leaves the Held tab as soon as its hold is lifted
    by = {}
    for r in rows:
        s = by.setdefault(r["style"], {"style": r["style"], "boards": 0, "hero photo": 0, "room photo": 0, "material tile": 0, "cut-out": 0})
        s["boards"] += 1
        for n in r["needs"]:
            s[n["kind"]] += n["count"]
    import mbr3_ai
    return {"held": len(rows), "rows": rows, "failed": await failed_renders(), "mbr3": await mbr3_ai.spend(), "styles": sorted(by.values(), key=lambda s: (-s["boards"], s["style"])),
            "computed_at": max((r["computed_at"] for r in rows), default=None)}


class Review(BaseModel):
    decision: Literal["approved", "rejected"]
    reason: Optional[str] = None


@router.get("/review", summary="MB23R review: rounds of 60 with each board's current poster, decision and reason (phase=MBR2 / MBR3 / MBR4 for the held-boards rescue rounds)")
async def review(round: Optional[int] = None, phase: Literal["MB23R", "MBR2", "MBR3", "MBR4", "MBR5"] = "MB23R", user=Depends(studio)):
    ph = {"mb23_review.phase": {"MBR2": "MBR2", "MBR3": "mbr3", "MBR4": "mbr4", "MBR5": "mbr5"}[phase]} if phase != "MB23R" else {"mb23_review.phase": {"$exists": False}}
    rounds = {}
    async for b in db.boards.find({"mb23": True, "mb23_review": {"$exists": True}, "archived": {"$ne": True}, "code": {"$not": {"$regex": "^tscheck"}}, **ph}, {"_id": 0, "mb23_review": 1}):
        r = rounds.setdefault(b["mb23_review"]["round"], {"round": b["mb23_review"]["round"], "approved": 0, "rejected": 0})
        r[b["mb23_review"]["decision"]] += 1
    rows = []
    if round is not None:
        async for b in db.boards.find({"mb23": True, "mb23_review.round": round, "archived": {"$ne": True}, **ph}, {"_id": 0, "code": 1, "style": 1, "hero_room": 1, "level": 1, "mb23_review": 1}).sort("code", 1):
            r = await db.poster_renders.find_one({"board_code": b["code"], "outdated": {"$ne": True}}, {"_id": 0, "asset_id": 1}, sort=[("rendered_at", -1)])
            rows.append({**{k: b[k] for k in ("code", "style", "hero_room", "level")}, **b["mb23_review"], "asset_id": (r or {}).get("asset_id")})
    return {"rounds": sorted(rounds.values(), key=lambda r: r["round"]), "boards": rows, "phase": phase,
            "unreviewed": await db.boards.count_documents({"mb23": True, "mb23_review": {"$exists": False}})}


@router.post("/boards/{code}/review", summary="Owner approves or rejects one library board (a reason is required to reject); only approved boards reach meetings and Inspiration")
async def set_review(code: str, body: Review, user=Depends(owner_only("Only the Owner can approve or reject boards"))):
    b = await db.boards.find_one({"code": code, "mb23": True}, {"_id": 0, "mb23_review": 1})
    if not b:
        raise AppError(404, "No such library board")
    if body.decision == "rejected" and not (body.reason or "").strip():
        raise AppError(400, "Give a reason to reject", code="reason_required")
    rev = {**(b.get("mb23_review") or {"round": None}), "decision": body.decision, "reason": (body.reason or "").strip() or None, "by": user["name"], "at": now_iso()}
    await db.boards.update_one({"code": code}, {"$set": {"mb23_review": rev, "mb23_status": body.decision, "hidden": body.decision != "approved"}})
    import pres2
    pres2._cache.clear()  # INSP1: the gallery and meetings reflect a decision at once, not after the 60 s cache
    return {"code": code, **rev}
