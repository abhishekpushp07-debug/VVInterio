"""Cycle 10.3 slice 2 · Style quiz (F-60): 6 contrasting pairs of Public-eligible editorial boards → level + one style with a one-line reason, saved on family."""
from collections import Counter

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["style quiz"])
STAFF = roles_only(["Owner", "Consultant", "Designer", "Front desk"], "Only studio staff can run the style quiz")
PAIRS = 6
LEVEL_PAIRS = [("minimal", "royal"), ("modern", "royal"), ("minimal", "modern"), ("royal", "minimal"), ("royal", "modern"), ("modern", "minimal")]


def lum(hexv):
    h = (hexv or "#888888").lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


async def boards():
    import public_site
    ok = await public_site.eligible_ids()
    out = []
    async for b in db.boards.find({"type": "editorial", "hidden": {"$ne": True}}, {"_id": 0}).sort("code", 1):
        img = next((i for i in b.get("images", []) if i.get("slot") == "hero" and i.get("asset_id") in ok), None) or next((i for i in b.get("images", []) if i.get("asset_id") in ok), None)
        if img:
            base = next((r["hex"] for r in b.get("roles", []) if r.get("role") == "Base"), None)
            out.append({"board_id": b["id"], "name": b["name"], "subtitle": b.get("subtitle", ""), "level": b["level"], "tone": "light" if lum(base) >= 150 else "rich",
                        "img": f"/api/public/img/{img['asset_id']}/card"})
    return out


def make_pairs(bs):
    """Deterministic: each pair contrasts level, and light vs rich palette where possible; no board repeats."""
    used, pairs = set(), []
    for la, lb in LEVEL_PAIRS:
        a = next((x for x in bs if x["level"] == la and x["board_id"] not in used and x["tone"] == "light"), None) or next((x for x in bs if x["level"] == la and x["board_id"] not in used), None)
        if not a:
            continue
        used.add(a["board_id"])
        b = next((x for x in bs if x["level"] == lb and x["board_id"] not in used and x["tone"] != a["tone"]), None) or next((x for x in bs if x["level"] == lb and x["board_id"] not in used), None)
        if not b:
            used.discard(a["board_id"])
            continue
        used.add(b["board_id"])
        pairs.append([a, b])
    return pairs[:PAIRS]


async def family(fid):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f:
        raise AppError(404, "Family not found")
    return f


@router.get("/families/{fid}/quiz", summary="Style quiz: 6 contrasting picture pairs (Public-eligible images only) + the saved result")
async def quiz(fid: str, user=Depends(STAFF)):
    f = await family(fid)
    pairs = make_pairs(await boards())
    if len(pairs) < PAIRS:
        raise AppError(409, "Not enough approved public pictures for the quiz yet")
    return {"pairs": [[{k: x[k] for k in ("board_id", "name", "img")} for x in p] for p in pairs], "result": f.get("style_quiz")}


class PicksIn(BaseModel):
    picks: list[str] = Field(min_length=PAIRS, max_length=PAIRS)


async def flat_type(f):
    for fl in f.get("flats", []):
        u = await db.units.find_one({"id": fl.get("unit_id")}, {"_id": 0, "layout_id": 1})
        lay = u and await db.layouts.find_one({"id": u.get("layout_id")}, {"_id": 0, "id": 1, "name": 1})
        if lay:
            return lay
    return None


@router.post("/families/{fid}/quiz", summary="Score 6 picks → level + one style for the family's flat type with a one-line reason; saved on the family")
async def score(fid: str, b: PicksIn, user=Depends(STAFF)):
    f = await family(fid)
    pairs = make_pairs(await boards())
    if len(pairs) < PAIRS:
        raise AppError(409, "Not enough approved public pictures for the quiz yet")
    picked = []
    for i, (p, pick) in enumerate(zip(pairs, b.picks)):
        x = next((y for y in p if y["board_id"] == pick), None)
        if not x:
            raise AppError(400, f"Pick one of the two pictures in pair {i + 1}", fields=["picks"])
        picked.append(x)
    levels = Counter(x["level"] for x in picked)
    top = max(levels.values())
    level = next(lv for lv in ("modern", "minimal", "royal") if levels.get(lv) == top)
    tone = Counter(x["tone"] for x in picked).most_common(1)[0][0]
    style = next(x for x in picked if x["level"] == level and x["tone"] == tone) if any(x["level"] == level and x["tone"] == tone for x in picked) else next(x for x in picked if x["level"] == level)
    lay = await flat_type(f)
    for_flat = lay and await db.package_revs.find_one({"layout_id": lay["id"], "theme": level, "status": "active"}, {"_id": 1})
    reason = (f"You chose {top} of {PAIRS} {level} rooms and mostly {tone} palettes — {style['name']}: {style['subtitle']}"
              + (f" (ready for your {lay['name']})." if for_flat else "."))
    res = {"picks": b.picks, "level": level, "style": style["name"], "style_board_id": style["board_id"], "tone": tone, "reason": reason,
           "flat_type": (lay or {}).get("name"), "ready_for_flat": bool(for_flat), "at": now_iso(), "by": user["name"]}
    await db.projects.update_one({"id": fid}, {"$set": {"style_quiz": res}})
    import families
    await families.log(fid, user["name"], f"Style quiz: {level} · {style['name']}")
    return {"result": res, "style_img": style["img"]}
