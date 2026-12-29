"""HRT1 — Heart: one hub of every heart, room by room + Whole home, for VV flats and older families.
Reads card1 selections (new + earlier hearts) and the VV model pack. Writes only db.card1_selections (remove / move, with Undo) — never projects.sels.*."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import card1
import hj3
import pre5
import present2
from core import AppError, db
from families import front

router = APIRouter(prefix="/api/hrt1", tags=["HRT1 Heart hub"])

LOOK_KINDS = ("design", "board", "vibe", "palette", "colour", "gallery_vibe")
PICK_KINDS = ("picture", "poster", "specific", "starter", "item")


def row(r, det, label=None, locked=False):
    it = pre5.pick(r, det, label)
    if r.get("legacy"):  # the chip says "Earlier pick"; the label says what it is
        it["label"] = r.get("category") or ("Favourite" if str(r["id"]).startswith("legacy-fav:") else "Inspiration")
    return {**it, "id": r["id"], "kind": r.get("kind"), "room_id": r.get("room_id"), "legacy": bool(r.get("legacy")),
            "favourite": str(r["id"]).startswith("legacy-fav:"), "locked": bool(r.get("legacy")) or locked, "unavailable": bool(r.get("unavailable"))}


def home_row(r, det, hd):
    d = hd.get(r["key"]) or {}
    return {**row(r, det, "Home design"), "room": r.get("room"), "home": {k: d.get(k) for k in ("id", "link", "story", "colours", "finishes", "source", "site_space")}}


async def rooms_of(fid, uid):
    p = await present2.unit_pack(uid)
    lst = ((p or {}).get("spaces") or {}).get("list") or []
    if lst or await pre5.is_vv(uid):  # a VV flat whose model has no spaces yet is still VV
        return True, lst
    return False, await card1.flat_spaces(fid, uid, None)  # older family: the flat's layout rooms (read only)


async def mirrored(fid, uid):
    """Older families: hearts the book reads from sels.insp_hearts. Heart never writes sels, so those rows can't be removed here."""
    f = await db.projects.find_one({"id": fid}, {"_id": 0, f"sels.{uid}.insp_hearts": 1})
    return set((((f or {}).get("sels") or {}).get(uid) or {}).get("insp_hearts") or {})


async def heart_data(fid, uid):
    vv, lst = await rooms_of(fid, uid)
    st = await card1.state(fid, uid)
    rows = st["selections"]
    favs = [r["key"].split(":", 1)[1] for r in rows if str(r["id"]).startswith("legacy-fav:")]
    its = {i["key"]: i async for i in db.items.find({"key": {"$in": favs}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "family_name": 1})} if favs else {}
    for r in rows:  # earlier favourites: the catalogue item's name and picture (read only)
        i = its.get(r["key"].split(":", 1)[1]) if str(r["id"]).startswith("legacy-fav:") else None
        if i:
            r.update({"title": i.get("title"), "asset_id": i.get("hero_asset"), "category": i.get("family_name")})
    det = await pre5.vv_details(rows)
    lock = set() if vv else await mirrored(fid, uid)
    fill = await pre5.plan_filled(fid, uid) if vv else {}  # SEL1: what the vibe fills is not 'to choose'
    ids = {sp["id"] for sp in lst}
    import home2
    hd = await home2.details([r["key"] for r in rows if r.get("kind") == "home"])  # HOME H2: Home designs (picture, look, colours, finishes)
    out, total_missing = [], 0
    for sp in lst:
        mine = [r for r in rows if r.get("room_id") == sp["id"]]
        looks = [row(r, det, "Look", r["key"] in lock) for r in mine if r.get("look") or r.get("kind") in LOOK_KINDS]
        used = {x["id"] for x in looks}
        pats = [r for r in mine if r.get("kind") == "pattern" and r["id"] not in used]
        used |= {r["id"] for r in pats}
        pattern, cats, missing = None, [], []
        if vv:
            dp = next((x for x in sp.get("patterns") or [] if x.get("default")), None)
            if pats:
                pattern = row(pats[-1], det, "Pattern")
            elif dp:
                pattern = {**pre5.from_card(card1.pattern_card(dp, sp), "default", "Default"), "id": None}
            elif not sp.get("patterns"):
                pattern = None  # this room offers no patterns — nothing to choose
            else:
                pattern = {**pre5.item("missing", "Pattern", pre5.ref(None, None), "Not chosen"), "id": None}
            for c in sp.get("categories") or []:
                ps = [r for r in mine if r.get("category_id") == c["id"] and r["id"] not in used]
                used |= {r["id"] for r in ps}
                dflt = next((x for x in c.get("products") or [] if x.get("default")), None)
                if ps:
                    its, state = [row(r, det, r.get("source")) for r in ps], "picked"
                elif dflt:
                    its, state = [{**pre5.from_card(card1.product_card(dflt, c, sp), "default", "Default"), "id": None}], "default"
                else:
                    its, state = [], "missing"
                cats.append({"id": c["id"], "name": c["name"], "state": state, "items": its})
        if vv:  # the same rule as the Confirm sheet (pre5.missing_in), on available hearts
            missing = pre5.missing_in(sp, [r for r in mine if not r.get("unavailable")], fill.get(sp["id"]))
        extra_pats = [row(r, det, "Pattern", r["key"] in lock) for r in pats] if not vv else [row(r, det, "Pattern") for r in pats[:-1]]
        products = [row(r, det, r.get("category") or r.get("source"), r["key"] in lock) for r in mine if r["id"] not in used and r.get("kind") == "product"]
        used |= {x["id"] for x in products}
        jewels = [row(r, det, "Home Jewels") for r in await hj3.jewel_rows(mine) if r["id"] not in used]  # HJ3: approved jewels only
        used |= {r["id"] for r in mine if r.get("kind") == "jewel"}
        homes = [home_row(r, det, hd) for r in mine if r.get("kind") == "home" and r["id"] not in used]
        used |= {x["id"] for x in homes}
        picks = [row(r, det, r.get("source"), r["key"] in lock) for r in mine if r["id"] not in used]
        n = len(mine)
        total_missing += len(missing)
        out.append({"id": sp["id"], "name": sp["name"], "size": pre5.size(sp) if vv else None, "looks": looks, "pattern": pattern, "patterns": extra_pats,
                    "categories": cats, "products": products, "picks": picks, "jewels": jewels, "homes": homes, "n": n, "to_choose": len(missing), "missing": missing})
    whole = [row(r, det, "Whole home", r["key"] in lock) for r in rows if not r.get("room_id") or r.get("room_id") not in ids]
    n_all = len(rows)
    return {"vv": vv, "rooms": out, "whole": {"id": None, "name": "Whole home", "items": whole, "n": len(whole)},
            "n": n_all, "to_choose": total_missing, "targets": [{"id": sp["id"], "name": sp["name"]} for sp in lst],
            "kinds_whole": list(card1.WHOLE_KINDS)}


@router.get("/{sid}/heart", summary="HRT1: Heart — every heart of this family's flat, room by room (model / layout order) then Whole home; "
            "VV rooms add Pattern / product Default · Not chosen and '<m> to choose'. Older families: layout rooms, hearts only. No prices.")
async def heart(sid: str, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    return await heart_data(fid, uid)


class RowIn(BaseModel):
    id: str = Field(..., max_length=60)


class MoveIn(RowIn):
    room_id: Optional[str] = Field(None, max_length=60, description="target room; null = Whole home")
    replace: bool = False


async def native(fid, uid, rid):
    r = await db.card1_selections.find_one({"id": rid, "family_id": fid, "unit_id": uid}, {"_id": 0})
    if not r:
        raise AppError(404, "That heart is an earlier pick or no longer here")
    return r


async def undo_rows(fid, uid, rows, ids):
    """Undo that touches only the rows this action changed (a heart saved meanwhile from another device stays)."""
    u = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "kind": "hrt1", "rows": rows, "ids": sorted(set(ids)), "prev": [], "mirrors": [],
         "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=card1.UNDO_S + 3)).isoformat()}
    await db.card1_undo.insert_one(dict(u))
    return u["id"]


class UndoIn(BaseModel):
    undo_id: str = Field(..., max_length=40)


@router.post("/{sid}/undo", summary="HRT1: Undo a Heart remove / move within 10 s — restores exactly the rows it changed")
async def undo(sid: str, b: UndoIn, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    u = await db.card1_undo.find_one({"id": b.undo_id, "family_id": fid, "unit_id": uid, "kind": "hrt1"}, {"_id": 0})
    if not u or u["expires_at"] < datetime.now(timezone.utc).isoformat():
        raise AppError(409, "Undo has expired")
    await db.card1_selections.delete_many({"id": {"$in": u["ids"]}, "family_id": fid, "unit_id": uid})
    if u["rows"]:
        await db.card1_selections.insert_many([dict(x) for x in u["rows"]])
    await db.card1_undo.delete_one({"id": u["id"]})
    await card1.ping(sid, None)
    await card1.audit(user, fid, "undo", None, None, sorted({r.get("room") or "Whole home" for r in u["rows"]}))
    return await heart_data(fid, uid)


@router.post("/{sid}/remove", summary="HRT1: remove one native heart (this exact row) — 10 s Undo via /card1/{sid}/undo. Earlier picks are read-only")
async def remove(sid: str, b: RowIn, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    r = await native(fid, uid, b.id)
    vv, _ = await rooms_of(fid, uid)
    if not vv and r["key"] in await mirrored(fid, uid):
        raise AppError(409, "This heart is also in the family's book — remove it from Inspiration")
    await db.card1_selections.delete_one({"id": r["id"]})
    undo = await undo_rows(fid, uid, [r], [r["id"]])
    await card1.ping(sid, r["key"])
    await card1.audit(user, fid, "remove", r["key"], r.get("title"), [r.get("room") or "Whole home"])
    return {**await heart_data(fid, uid), "undo_id": undo}


@router.post("/{sid}/move", summary="HRT1: move one native heart to another room (or Whole home) with Undo; CARD1 rules — 409 'Replace <old> in <room>?' unless replace")
async def move(sid: str, b: MoveIn, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    r = await native(fid, uid, b.id)
    vv, lst = await rooms_of(fid, uid)
    names = {sp["id"]: sp["name"] for sp in lst}
    if b.room_id and b.room_id not in names:
        raise AppError(400, "That room is not in this flat", fields=["room_id"])
    if not b.room_id and r.get("kind") not in card1.WHOLE_KINDS:
        raise AppError(400, "Only designs, boards, home vibes and colours can be for the whole home")
    if b.room_id == r.get("room_id"):
        raise AppError(400, "It is already in that room")
    prev = [x async for x in db.card1_selections.find({"family_id": fid, "unit_id": uid}, {"_id": 0})]
    cid, several = r.get("category_id"), False
    if r.get("kind") == "product" and b.room_id:
        allc = await card1.room_cats(uid)
        rc = allc.get(b.room_id, [])
        old = next((c for sp in allc.values() for c in sp if c["id"] == cid), None)
        name = (old or {}).get("name") or r.get("category") or ""
        m = next((c for c in rc if card1.cat_key(c["name"]) == card1.cat_key(name)), None) if name else None
        cid, several = (m["id"], m["allow_several"]) if m else (cid, False)
    clash = [x for x in prev if x["id"] != r["id"] and x.get("room_id") == b.room_id and b.room_id and (
        (r.get("kind") == "pattern" and x.get("kind") == "pattern") or (r.get("kind") == "product" and cid and x.get("category_id") == cid and not several)
        or (r.get("look") and x.get("look")))]
    if clash and not b.replace:
        raise AppError(409, f"Replace {clash[0].get('title') or 'the current pick'} in {names[b.room_id]}?", fields=["replace"])
    same = [x for x in prev if x["id"] != r["id"] and x["key"] == r["key"] and x.get("room_id") == b.room_id]
    drop = [x["id"] for x in clash + same]
    if drop:
        await db.card1_selections.delete_many({"id": {"$in": drop}})
    await db.card1_selections.update_one({"id": r["id"]}, {"$set": {"room_id": b.room_id, "room": names.get(b.room_id) if b.room_id else "Whole home", "category_id": cid}})
    undo = await undo_rows(fid, uid, [r, *clash, *same], [r["id"], *drop])
    await card1.ping(sid, r["key"])
    for x in clash:
        await card1.audit(user, fid, "replaced", x["key"], x.get("title"), [x.get("room") or "Whole home"])
    await card1.audit(user, fid, "move", r["key"], r.get("title"), [r.get("room") or "Whole home", names.get(b.room_id) or "Whole home"])
    return {**await heart_data(fid, uid), "undo_id": undo, "replaced": [x.get("title") for x in clash]}


async def tv_heart(s):
    """TV mirror of Heart, read-only, every family: rooms with their hearts (no prices), the room in view and the open item."""
    uid = await present2.unit_of(s["id"])
    d = await heart_data(s["family_id"], uid)
    chip = {"picked": "♥", "default": "Default"}

    def tv(i):
        return {"title": i["title"], "asset_id": i.get("asset_id"), "img": i.get("img") if str(i.get("img") or "").startswith("http") else None, "chip": "Earlier pick" if i.get("legacy") else chip.get(i["state"]), "label": i.get("label")}
    sps = []
    for sp in d["rooms"]:
        its = sp["looks"] + ([sp["pattern"]] if sp["pattern"] and sp["pattern"]["state"] != "missing" else []) + sp["patterns"] + \
            [x for c in sp["categories"] for x in c["items"]] + sp["products"] + sp["picks"] + sp.get("homes", [])
        sps.append({"id": sp["id"], "name": sp["name"], "n": sp["n"], "missing": [m["category"] for m in sp["missing"]], "items": [tv(i) for i in its]})
    if d["whole"]["items"]:
        sps.append({"id": "whole", "name": "Whole home", "n": d["whole"]["n"], "missing": [], "items": [tv(i) for i in d["whole"]["items"]]})
    import roomplan  # SEL1: each room's plan (hearted wins, the vibe fills the rest)
    pl = {r["id"]: r for r in (await roomplan.plan(s["family_id"], uid))["rooms"]}
    for sp in sps:
        sp["plan"] = [{k: p.get(k) for k in ("category", "title", "label", "source", "asset_id")} for p in (pl.get(sp["id"]) or {}).get("products", [])]
    badge = None
    if d["vv"]:
        vs = await pre5.versions(s["family_id"], uid)
        if vs:
            cur = pre5.digest(await pre5.hub_data(s["family_id"], uid, (await rooms_of(s["family_id"], uid))[1]))
            badge = f"Changed since v{vs[0]['n']}" if await pre5.changed(vs[0], s["family_id"], uid, cur) else f"v{vs[0]['n']} confirmed"
    return {"heart": True, "spaces": sps, "badge": badge, "n": d["n"], "to_choose": d["to_choose"], "n_missing": d["to_choose"],
            "room": ((s.get("focus") or {}).get("heart_room"))}
