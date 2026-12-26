import copy
import re
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, db, now_iso
from designs import label_of
from families import display_name, family, front, get_family, ist, log
from looks import PRICE_LABEL, style_columns
from packages import count_label, item_brief, uid

router = APIRouter(prefix="/api", tags=["InDesign selection & customise (cycle 6)"])
STALE = "Updated on another device — reload"
REACTIONS = ("love", "maybe", "no")
BLANK = {"version": 0, "reactions": {}, "compare": [], "notes": {}, "chosen": None, "history": [], "swaps": {}, "extras": {},
         "item_notes": {}, "favourites": [], "changes": [], "dropped": [],
         "boards": {}, "board_hist": [], "mood_words": {}, "board_compare": [], "samples": [], "remarks": "", "versions": [], "pic_reactions": {}}
EXTRA_OPS = {}
ITEM_FIELDS = {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "family": 1, "family_name": 1, "finish": 1, "images": 1, "approved_themes": 1, "audience": 1}
COLOURS = ["white", "ivory", "cream", "beige", "grey", "black", "walnut", "oak", "teak", "brass", "gold", "blue", "pink", "rose", "cognac", "brown", "natural", "charcoal", "silver"]
MATERIALS = ["leather", "linen", "velvet", "cotton", "boucle", "wool", "oak", "walnut", "teak", "ash", "marble", "glass", "brass", "metal", "cane", "rattan",
             "laminate", "veneer", "lacquer", "stone", "quartz", "fabric", "timber", "wood", "acrylic", "ceramic"]


def words_in(text, vocab):
    t = (text or "").lower()
    return [w for w in vocab if re.search(rf"\b{w}", t)]


def tag_item(i, spec=None):
    return {**i, "colours": words_in(i.get("finish"), COLOURS), "materials": sorted(set(words_in(i.get("finish"), MATERIALS) + ([spec["material"]] if (spec or {}).get("material") else [])))}


# ---------- context ----------
async def context(fid, unit_id=None, model_type=False):
    f = await get_family(fid)
    full = await family(fid)
    if not full["flats"]:
        raise AppError(400, "Add the family's flat first")
    fl = next((x for x in full["flats"] if x["unit_id"] == unit_id), full["flats"][0])
    u = await db.units.find_one({"id": fl["unit_id"]}, {"_id": 0})
    if u and not u.get("layout_id") and model_type:  # IND2: a VV flat uses its model's InDesign type (never written to the flat)
        import ind2
        lid = await ind2.layout_for_unit(u)
        u = {**u, "layout_id": lid, "layout_rev": None, "ind2_type": True} if lid else u
    if not u or not u.get("layout_id"):
        raise AppError(400, "This flat has no flat type yet")
    lay = await db.layouts.find_one({"id": u["layout_id"]}, {"_id": 0})
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": u.get("layout_rev") or lay["current_rev"]}, {"_id": 0})
    if u.get("ind2_type") and not fl["rooms"]:
        fl = {**fl, "rooms": [{"room_id": x["id"], "name": x.get("display_name") or x["name"], "area_type": x.get("area_type"), "L": (x.get("size") or {}).get("L"),
                               "W": (x.get("size") or {}).get("W"), "scope": "in" if x.get("in_scope_default", True) else "out", "retained": "", "member": ""}
                              for x in sorted(lr["rooms"], key=lambda x: x["tour_order"])]}
    site = await db.sites.find_one({"id": u["site_id"]}, {"_id": 0}) or {}
    sel = {**copy.deepcopy(BLANK), **((f.get("sels") or {}).get(u["id"]) or {})}
    return {"f": f, "flat": fl, "u": u, "lay": lay, "lr": lr, "site": site, "sel": sel, "rooms": {r["room_id"]: r for r in fl["rooms"]}}


async def write(fid, unit_id, version, new):
    cond = {f"sels.{unit_id}.version": version} if version else {"$or": [{f"sels.{unit_id}": {"$exists": False}}, {f"sels.{unit_id}.version": 0}]}
    new["version"] = version + 1
    if not (await db.projects.update_one({"id": fid, **cond}, {"$set": {f"sels.{unit_id}": new, "updated_at": now_iso()}})).matched_count:
        raise AppError(409, STALE)
    return new


def retained_match(room, slot):
    toks = [t.rstrip("s") for t in re.findall(r"[a-z]{3,}", (room or {}).get("retained", "").lower())]
    hay = (slot["name"] + " " + " ".join(slot.get("families", []))).lower()
    return bool(toks) and any(t in hay for t in toks)


def why_text(brief, st):
    likes = [x.strip(" .") for x in re.split(r",|;|\band\b|\.", brief or "") if len(x.strip()) > 2]
    story = " ".join(st.get("story", [])).lower()
    hit = next((x for x in likes if any(w in story for w in re.findall(r"[a-z]{4,}", x.lower()))), likes[0] if likes else None)
    line = (st.get("story") or [""])[0]
    if not hit:
        return f"{st['name']}: {line} Add the family's likes to the brief to tailor this note."
    return f"You asked for “{hit}”. {st['name']} answers with {line[0].lower() + line[1:] if line else 'a calm, considered palette.'}"


async def chosen_rev(sel):
    c = sel.get("chosen")
    return c and await db.package_revs.find_one({"id": c["rev_id"]}, {"_id": 0})


# ---------- InDesign chapter ----------
async def indesign_view(c, theme, public=False, show_prices=False):
    sel, rooms = c["sel"], c["rooms"]
    cols = await style_columns(c["lay"], c["lr"], c["site"], theme, c["u"])
    names = {r["room_id"]: r for r in cols["rooms"]}
    sim = bool(c.get("u", {}).get("sim"))
    out = []
    preparing = sum(not st["prepared"] for st in cols["styles"])
    for st in cols["styles"]:
        if not st["prepared"]:  # HOT1 REQ-770: a design that is not ready is hidden from the meeting and the TV
            continue
        tour = []
        for r in st.get("rooms", []):
            fam = rooms.get(r["room_id"], {})
            if fam.get("scope", "in") != "in":
                continue
            tour.append({"room_id": r["room_id"], "name": fam.get("name") or names.get(r["room_id"], {}).get("name"), "L": fam.get("L"), "W": fam.get("W"),
                         "retained": fam.get("retained", ""), "cover": r["cover"], "items": [{k: i[k] for k in ("slot", "key", "title", "hero_asset")} for i in r["items"]],
                         **({"designed_with_you": True, "note": r["note"]} if r.get("designed_with_you") else {}),
                         **({"price": r.get("price")} if show_prices else {})})
        row = {"style_id": st["style_id"], "name": st["name"], "label": st.get("label"), "code": st.get("code"), "story": st["story"], "palette": st["palette"], "prepared": st["prepared"],
               "message": st.get("message"), "rev": st.get("rev"), "rooms": tour, "chosen": (sel.get("chosen") or {}).get("style_id") == st["style_id"]}
        if show_prices and st.get("price"):
            row["price"] = st["price"]
        if not public:
            row.update({"package_id": st.get("package_id"), "reaction": sel["reactions"].get(st["style_id"]), "compare": st["style_id"] in sel["compare"],
                        "note": sel["notes"].get(st["style_id"], ""), "why": why_text(c["f"]["family"].get("brief"), st)})
        out.append(row)
    from designs import design_pictures  # ID3: picture-first cards
    fam_areas = [names[rid].get("area_type") for rid in names if rooms.get(rid, {}).get("scope", "in") == "in"]
    dp = await design_pictures([r["style_id"] for r in out], fam_areas)
    from designs import AREA_SLOT
    for r in out:
        r.update(dp.get(r["style_id"]) or {"hero": None, "strip": []})
        if not public:
            pr = sel["pic_reactions"]
            mark = lambda pid: (pr.get(f"{r['style_id']}:{pid}") or (pr.get(pid) if (pr.get(pid) or {}).get("style_id") == r["style_id"] else None) or {}).get("value")  # noqa: E731
            r["pic_reactions"] = {x["picture"]["id"]: mark(x["picture"]["id"]) for x in r["strip"] if mark(x["picture"]["id"])}
        by_slot = {x["slot"]: x["picture"] for x in r["strip"]}
        for room in r.get("rooms") or []:  # ID3.17: room cover = the design's picture of that room
            at = (names.get(room.get("room_id")) or {}).get("area_type") or room.get("area_type")
            room["picture"] = by_slot.get(AREA_SLOT.get(at)) or (by_slot.get("bedroom") or by_slot.get("master_bedroom") if AREA_SLOT.get(at) in ("master_bedroom", "bedroom", "kids") else None)
            if sim and room["picture"] and (room.get("cover") or {}).get("kind") == "board":  # SIM2 Q-976: a strong approved picture instead of a pale product board
                room["cover"] = {"kind": "picture", "picture": room["picture"]}
    cats = [{"code": t["code"], "label": t["label"]} async for t in db.themes.find({}, {"_id": 0}).sort("order", 1)]
    import ind3
    made = await ind3.made_for((c.get("u") or {}).get("id"), [{"room_id": rid, "name": r.get("name")} for rid, r in names.items() if rooms.get(rid, {}).get("scope", "in") == "in"])
    return {"theme": theme, "theme_label": cols["theme_label"], "categories": cats, "styles": out, "made": made,  # IND3: "Made for your flat" first **({"price_label": PRICE_LABEL} if show_prices else {}),
            "flat_type": {"name": c["lay"]["name"], "code": c["lay"].get("code", c["lay"]["key"])},
            **({} if public or not preparing else {"preparing": preparing, "preparing_note": "Getting designs ready…"})}


@router.get("/families/{fid}/indesign", summary="InDesign chapter: the 5 styles of a category for the family's own flat type, with tour (in-scope rooms, own sizes, retained), reactions, compare, staff notes, 'Why this style'")
async def indesign(fid: str, theme: str = "minimal", unit_id: Optional[str] = None, prices: bool = False, user=Depends(front)):
    import pres4
    c = await context(fid, unit_id, model_type=True)
    from looks import ready_soon
    await ready_soon(c["lay"]["id"])  # SIM2: prepared in the background; the meeting shows "Getting designs ready…"
    sel = c["sel"]
    v = await indesign_view(c, theme, show_prices=prices and await pres4.can_show(user))  # PRES4: prices only when the Owner allows them
    hist = [{**h, "ist": ist(h["at"])} for h in sel["history"]]
    await fit_badges(c["lay"]["id"], theme, v)
    import ind2
    ind2.dedupe_covers(v["styles"])
    v["flat_type"]["model_type"] = bool(c["u"].get("ind2_type"))
    return {**v, "unit_id": c["u"]["id"], "version": sel["version"], "chosen": sel["chosen"], "history": hist, "compare": sel["compare"]}


async def fit_badges(lid, theme, v):
    """SIM2: every design gets "Fits your home" / "Changes needed in <room>" from the FIT1 ranking, plain lines per room; best fit first."""
    import fit as FIT
    d = await db.fit_layouts.find_one({"layout_id": lid}, {"_id": 0, "ranking": 1, "rank_v": 1}) or {}
    if d and d.get("rank_v") != FIT.RANK_V and lid not in FIT._reranking:  # older ranking without named replacements: re-rank in the background
        FIT._reranking.add(lid)
        FIT.build_soon(lid, done=lambda: FIT._reranking.discard(lid))
    rank = {x["style_id"]: (i, x) for i, x in enumerate((d.get("ranking") or {}).get(theme, []))}
    for s in v.get("styles", []):
        i, x = rank.get(s["style_id"], (999, None))
        s["fit_rank"] = i
        if not x:
            continue
        rooms = list(dict.fromkeys(m.split(":")[0] for m in x["misses"]))
        s["fit"] = {"fits": not x["misses"], "badge": "Fits your home" if not x["misses"] else f"Changes needed in {', '.join(rooms[:2])}{' +' if len(rooms) > 2 else ''}",
                    "lines": [FIT.plain_miss(m) for m in x["misses"]], "at": x.get("misses_at") or []}
    v.get("styles", []).sort(key=lambda s: s["fit_rank"])


@router.get("/families/{fid}/indesign/compare", summary="Compare 2–4 ticked designs side by side, room by room (ID3 REQ-697)")
async def compare(fid: str, unit_id: Optional[str] = None, prices: bool = False, user=Depends(front)):
    import pres4
    c = await context(fid, unit_id, model_type=True)
    out = []
    show = prices and await pres4.can_show(user)
    for sid in c["sel"]["compare"]:
        theme = sid.rsplit("-", 1)[0]
        v = await indesign_view(c, theme, show_prices=show)
        out += [s for s in v["styles"] if s["style_id"] == sid]
    rooms = list(dict.fromkeys(r["name"] for s in out for r in s["rooms"]))
    return {"styles": out, "rooms": rooms}


# ---------- Customise chapter ----------
async def customise_view(c, public=False):
    sel, rooms = c["sel"], c["rooms"]
    rev = await chosen_rev(sel)
    if not rev:
        return {"chosen": None, "message": "Choose an InDesign style first", "version": sel["version"], "unit_id": c["u"]["id"]}
    keys = {(s.get("included") or {}).get("item_key") for r in rev["rooms"] for s in r["slots"]} | {x["item_key"] for x in sel["swaps"].values()}
    keys |= {e["item_key"] for ex in sel["extras"].values() for e in ex} | {x["item_key"] for x in sel["favourites"]}
    import pres3
    b = await pres3.lib_items(keys)
    brief = lambda k: k and b.get(k) and {x: b[k].get(x) for x in ("key", "title", "hero_asset", "family", "family_name", "reference")}  # noqa: E731
    off = sel.get("off") or {}
    touches = await pres3.all_touches(c, rev)
    out = []
    for r in sorted(rev["rooms"], key=lambda x: list(rooms).index(x["room_id"]) if x["room_id"] in rooms else 99):
        fam = rooms.get(r["room_id"])
        if not fam or fam["scope"] != "in":
            continue
        lines = []
        for s in r["slots"]:
            k = f"{r['room_id']}:{s['id']}"
            inc = (s.get("included") or {}).get("item_key")
            if not inc and s.get("empty_extra"):
                continue
            sw = sel["swaps"].get(k)
            line = {"key": k, "slot_id": s["id"], "slot": s["name"], "families": s.get("families", []), "count_label": count_label(s),
                    "included": brief(inc), "item": brief(sw["item_key"]) if sw else brief(inc), "changed": bool(sw), "retained": retained_match(fam, s), "off": k in off,
                    "group": pres3.group_of((s.get("families") or ["?"])[0])}
            if not public:
                line.update({"note": sel["item_notes"].get(k, ""), "favourites": [x for x in sel["favourites"] if x.get("slot_key") == k]})
            lines.append(line)
        if not public:
            await pres3.mark_fit(c, rev, r["room_id"], lines)
        extras = [{**e, "item": brief(e["item_key"]), "off": e["id"] in off, "group": pres3.group_of((b.get(e["item_key"]) or {}).get("family")),
                   **({} if public else {"note": sel["item_notes"].get(e["id"], "")})} for e in sel["extras"].get(r["room_id"], [])]
        tch = [{**t, "off": t["key"] in off} for t in touches.get(r["room_id"], [])]
        cus = [{**x, "off": x["id"] in off} for x in (sel.get("custom") or {}).get(r["room_id"], [])]
        room = {"room_id": r["room_id"], "name": fam["name"], "area_type": fam.get("area_type"), "L": fam["L"], "W": fam["W"], "retained": fam["retained"],
                "lines": lines, "extras": extras, "touches": tch, "custom": cus, "changes": sum(1 for x in lines if x["changed"]) + len(extras),
                "taking": sum(not x["off"] for x in lines + extras + tch + cus), "not_taking": sum(x["off"] for x in lines + extras + tch + cus)}
        if not public:
            room["favourites"] = [{**x, "item": brief(x["item_key"])} for x in sel["favourites"] if x.get("room_id") == r["room_id"]]
        out.append(room)
    st = await db.indesign_styles.find_one({"id": sel["chosen"]["style_id"]}, {"_id": 0, "name": 1, "palette": 1, "theme": 1, "order": 1})
    res = {"chosen": {**sel["chosen"], "name": st and st["name"], "label": label_of(st), "palette": st and st.get("palette")}, "rooms": out, "unit_id": c["u"]["id"]}
    if not public:
        res.update({"version": sel["version"], "dropped": sel["dropped"], "changes": [{**x, "ist": ist(x["at"])} for x in reversed(sel["changes"][-60:])]})
    return res


@router.get("/families/{fid}/customise", summary="Customise chapter: chosen look's in-scope rooms with included / changed items, extras, favourites, per-room change counter, change log")
async def customise(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    return await customise_view(await context(fid, unit_id))


def find_slot(rev, room_id, slot_id):
    r = next((x for x in rev["rooms"] if x["room_id"] == room_id), None)
    s = next((x for x in (r or {}).get("slots", []) if x["id"] == slot_id), None)
    if not s:
        raise AppError(404, "Slot not found in the chosen look")
    return s


async def alternatives(c, rev, room_id, slot_id, q="", colour="", material=""):
    """PRES3: every product source that fits the room ('Matches this design' then 'More from our library')."""
    import pres3
    s, matches, more, _ = await pres3.options(c, rev, room_id, slot_id, q, "", colour, material)
    return s, matches + more


@router.get("/families/{fid}/customise/alternatives", summary="Compatible alternatives for a slot: approved for the category AND the look's level; 'Check fit' when wider than the wall; favourites first; search + colour / material filters")
async def slot_alternatives(fid: str, room_id: str, slot_id: str, unit_id: Optional[str] = None, q: str = "", colour: str = "", material: str = "", user=Depends(front)):
    c = await context(fid, unit_id)
    rev = await chosen_rev(c["sel"])
    if not rev:
        raise AppError(400, "Choose an InDesign style first")
    s, items = await alternatives(c, rev, room_id, slot_id, q, colour, material)
    return {"slot": {"id": s["id"], "name": s["name"]}, "items": items, "count": len(items), "colours": COLOURS, "materials": MATERIALS,
            **({"message": "No matching items"} if not items else {})}


# ---------- one write endpoint with optimistic concurrency ----------
class SelOp(BaseModel):
    op: str = Field(description="react · compare · note · choose · undo_choose · swap · restore · extra_add · extra_remove · fav_add · fav_remove · fav_move · fav_final · item_note · undo_last · apply_rooms · board_room · board_flat · board_undo · mood_words · board_compare · sample_add · sample_remove · remarks")
    version: int = Field(description="Selection version you loaded; a stale version is rejected with 'Updated on another device — reload'")
    unit_id: Optional[str] = None
    style_id: Optional[str] = None
    value: Optional[str] = None
    room_id: Optional[str] = None
    slot_id: Optional[str] = None
    item_key: Optional[str] = None
    target_id: Optional[str] = None
    note: Optional[str] = None
    rooms: list = Field(default_factory=list)
    confirm: bool = False


def change(sel, user, c, room_id, slot, old, new, kind, undo):
    at = now_iso()
    sel["changes"].append({"id": uid()[:8], "at": at, "actor": user["name"], "room_id": room_id, "room": c["rooms"].get(room_id, {}).get("name", room_id), "slot": slot,
                           "old": old and old.get("title"), "new": new and new.get("title"), "kind": kind, "undo": undo})


async def do_choose(c, sel, user, sid):
    st = await db.indesign_styles.find_one({"id": sid}, {"_id": 0})
    if not st:
        raise AppError(404, "Style not found")
    p = await db.packages.find_one({"layout_id": c["lay"]["id"], "theme": st["theme"], "style_no": st["order"]}, {"_id": 0})
    if not p or not p.get("active_rev"):
        raise AppError(400, "This style is being prepared for this flat type")
    rev = await db.package_revs.find_one({"package_id": p["id"], "rev": p["active_rev"]}, {"_id": 0})
    old_rev = await chosen_rev(sel)
    swaps, dropped = {}, []
    for k, sw in sel["swaps"].items():
        room_id, _, slot_id = k.partition(":")
        old_s = next((s for r in (old_rev or {}).get("rooms", []) if r["room_id"] == room_id for s in r["slots"] if s["id"] == slot_id), None)
        new_r = next((r for r in rev["rooms"] if r["room_id"] == room_id), None)
        item = await db.items.find_one({"key": sw["item_key"]}, {"_id": 0, "family": 1, "title": 1, "approved_themes": 1})
        tgt = next((s for s in (new_r or {}).get("slots", []) if item and item["family"] in s.get("families", []) and rev["theme"] in item.get("approved_themes", [])), None)
        if tgt:
            swaps[f"{room_id}:{tgt['id']}"] = sw
        else:
            dropped.append({"room": c["rooms"].get(room_id, {}).get("name", room_id), "slot": (old_s or {}).get("name", slot_id), "item": (item or {}).get("title", sw["item_key"])})
    label = (await db.themes.find_one({"code": st["theme"]}, {"label": 1}) or {}).get("label", st["theme"])
    for x in sel["changes"]:
        x["undo"] = None
        x["previous_look"] = True
    prev = {"chosen": sel["chosen"], "swaps": sel["swaps"], "dropped": sel["dropped"]}
    sel.update({"chosen": {"style_id": sid, "theme": st["theme"], "package_id": p["id"], "rev": rev["rev"], "rev_id": rev["id"], "at": now_iso(), "by": user["name"]},
                "swaps": swaps, "dropped": dropped})
    sel["history"].append({"action": "chose", "style_id": sid, "style": st["name"], "category": label, "rev": rev["rev"], "actor": user["name"], "at": now_iso(), "prev": prev})
    return f"Chose {st['name']} ({label})"


@router.patch("/families/{fid}/selection", summary="Change the family's selection (reactions, compare, notes, choose / undo, swaps, extras, favourites, notes, undo last, apply to rooms). Never mutates the InDesign look.")
async def selection(fid: str, b: SelOp, user=Depends(front)):
    c = await context(fid, b.unit_id, model_type=True)
    sel = copy.deepcopy(c["sel"])
    if b.version != sel["version"]:
        raise AppError(409, STALE)
    msg, rev = None, await chosen_rev(sel)
    if b.op == "react":
        if b.value and b.value not in REACTIONS:
            raise AppError(400, "React with love, maybe or no")
        sel["reactions"][b.style_id] = b.value
    elif b.op == "react_pic":  # ID3.09: Heart / Maybe / No on one picture of a design (saved on the family, never on the TV)
        if b.value and b.value not in REACTIONS:
            raise AppError(400, "React with love, maybe or no")
        from designs import SLOTS
        if not b.target_id or not await db.indesign_styles.find_one({"id": b.style_id, "$or": [{f"rooms.{s}": b.target_id} for s in SLOTS]}, {"_id": 1}):
            raise AppError(400, "This picture is not part of that design")
        if (sel["pic_reactions"].get(b.target_id) or {}).get("style_id") == b.style_id:  # older marks were keyed by picture id only
            sel["pic_reactions"].pop(b.target_id)
        key = f"{b.style_id}:{b.target_id}"  # a picture may sit in 2 designs: marks are per design
        if b.value:
            sel["pic_reactions"][key] = {"value": b.value, "style_id": b.style_id, "picture_id": b.target_id, "at": now_iso(), "by": user["name"]}
        else:
            sel["pic_reactions"].pop(key, None)
    elif b.op == "compare":
        sel["compare"] = [x for x in sel["compare"] if x != b.style_id]
        if b.value == "on":
            if len(sel["compare"]) >= 4:
                raise AppError(400, "Compare up to 4 designs")
            sel["compare"].append(b.style_id)
    elif b.op == "note":
        sel["notes"][b.style_id] = (b.note or "").strip()
    elif b.op == "choose":
        msg = await do_choose(c, sel, user, b.style_id)
    elif b.op == "undo_choose":
        last = next((h for h in reversed(sel["history"]) if h["action"] == "chose" and not h.get("undone")), None)
        if not last:
            raise AppError(400, "Nothing to undo")
        last["undone"] = True
        sel.update(last["prev"])
        back = sel["chosen"] and await db.indesign_styles.find_one({"id": sel["chosen"]["style_id"]}, {"_id": 0, "name": 1})
        sel["history"].append({"action": "undo", "style_id": sel["chosen"] and sel["chosen"]["style_id"], "style": back and back["name"], "actor": user["name"], "at": now_iso()})
        msg = f"Undid choice of {last['style']}" + (f" — back to {back['name']}" if back else "")
    elif b.op in ("swap", "restore", "extra_add", "apply_rooms") and not rev:
        raise AppError(400, "Choose an InDesign style first")
    elif b.op in ("swap", "restore"):
        s = find_slot(rev, b.room_id, b.slot_id)
        room = c["rooms"].get(b.room_id) or {}
        if room.get("scope") != "in":
            raise AppError(400, "This room is not in scope")
        if retained_match(room, s):
            raise AppError(400, f"Yours (retained): {room['retained']} — retained items are not swapped")
        k = f"{b.room_id}:{b.slot_id}"
        inc = (s.get("included") or {}).get("item_key")
        old_key = (sel["swaps"].get(k) or {}).get("item_key") or inc
        if b.op == "swap":
            _, ok = await alternatives(c, rev, b.room_id, b.slot_id)
            if b.item_key not in {i["key"] for i in ok}:
                raise AppError(400, "Choose a design approved for this category and level")
            sel["swaps"][k] = {"item_key": b.item_key, "by": user["name"], "at": now_iso()}
            change(sel, user, c, b.room_id, s["name"], await item_brief(old_key), await item_brief(b.item_key), "Changed", {"key": k, "prev": c["sel"]["swaps"].get(k)})
        else:
            if k not in sel["swaps"]:
                raise AppError(400, "This item is already the included one")
            prev = sel["swaps"].pop(k)
            change(sel, user, c, b.room_id, s["name"], await item_brief(old_key), await item_brief(inc), "Restored", {"key": k, "prev": prev})
    elif b.op == "extra_add":
        it = await db.items.find_one({"key": b.item_key, "approved_themes": rev["theme"]}, {"_id": 0, "key": 1, "title": 1})
        if not it or (c["rooms"].get(b.room_id) or {}).get("scope") != "in":
            raise AppError(400, "Choose an in-scope room and a design approved for this level")
        e = {"id": uid()[:8], "item_key": b.item_key, "at": now_iso(), "by": user["name"]}
        sel["extras"].setdefault(b.room_id, []).append(e)
        change(sel, user, c, b.room_id, "Extra", None, it, "Extra added", {"extra_add": e["id"], "room_id": b.room_id})
    elif b.op == "extra_remove":
        room_id, e = next(((r, e) for r, ex in sel["extras"].items() for e in ex if e["id"] == b.target_id), (None, None))
        if not e:
            raise AppError(404, "Extra not found")
        sel["extras"][room_id] = [x for x in sel["extras"][room_id] if x["id"] != b.target_id]
        change(sel, user, c, room_id, "Extra", await item_brief(e["item_key"]), None, "Extra removed", {"extra_remove": e, "room_id": room_id})
    elif b.op == "fav_add":
        import woa_lib1
        if not await db.items.find_one({"key": b.item_key}, {"_id": 1}) and not await woa_lib1.by_keys([b.item_key]):
            raise AppError(404, "Item not found")
        k = f"{b.room_id}:{b.slot_id}" if b.room_id and b.slot_id else None
        if not any(x["item_key"] == b.item_key and x.get("room_id") == b.room_id and x.get("slot_key") == k for x in sel["favourites"]):
            sel["favourites"].append({"id": uid()[:8], "item_key": b.item_key, "room_id": b.room_id, "slot_key": k, "final": False, "at": now_iso(), "by": user["name"]})
    elif b.op in ("fav_remove", "fav_move", "fav_final"):
        fav = next((x for x in sel["favourites"] if x["id"] == b.target_id), None)
        if not fav:
            raise AppError(404, "Favourite not found")
        if b.op == "fav_remove":
            sel["favourites"].remove(fav)
        elif b.op == "fav_move":
            fav.update({"room_id": b.room_id, "slot_key": None, "final": False})
        else:
            if not fav.get("slot_key"):
                raise AppError(400, "Final pick applies to a favourite saved for a slot")
            on = not fav["final"]
            for x in sel["favourites"]:
                if x.get("slot_key") == fav["slot_key"]:
                    x["final"] = False
            fav["final"] = on
    elif b.op == "item_note":
        sel["item_notes"][b.target_id] = (b.note or "").strip()
    elif b.op == "undo_last":
        last = next((x for x in reversed(sel["changes"]) if not x.get("undone") and x.get("undo")), None)
        if not last:
            raise AppError(400, "Nothing to undo")
        u = last["undo"]
        if "key" in u:
            if u["prev"]:
                sel["swaps"][u["key"]] = u["prev"]
            else:
                sel["swaps"].pop(u["key"], None)
        elif "extra_add" in u:
            sel["extras"][u["room_id"]] = [x for x in sel["extras"].get(u["room_id"], []) if x["id"] != u["extra_add"]]
        else:
            sel["extras"].setdefault(u["room_id"], []).append(u["extra_remove"])
        last["undone"] = True
        sel["changes"].append({"id": uid()[:8], "at": now_iso(), "actor": user["name"], "room_id": last["room_id"], "room": last["room"], "slot": last["slot"],
                               "old": last["new"], "new": last["old"], "kind": "Undone"})
    elif b.op == "apply_rooms":
        it = await db.items.find_one({"key": b.item_key}, {"_id": 0, "family": 1, "title": 1})
        if not it:
            raise AppError(404, "Item not found")
        cands = []
        for r in rev["rooms"]:
            room = c["rooms"].get(r["room_id"]) or {}
            if room.get("scope") != "in":
                continue
            for s in r["slots"]:
                if it["family"] in s.get("families", []) and not retained_match(room, s):
                    cands.append({"room_id": r["room_id"], "room": room["name"], "slot_id": s["id"], "slot": s["name"],
                                  "already": (sel["swaps"].get(f"{r['room_id']}:{s['id']}") or {}).get("item_key") == b.item_key})
        if not b.confirm:
            return {"preview": True, "item": it["title"], "rooms": cands, "version": sel["version"]}
        chosen = [x for x in cands if x["room_id"] in b.rooms and not x["already"]]
        for x in chosen:
            _, ok = await alternatives(c, rev, x["room_id"], x["slot_id"])
            if b.item_key not in {i["key"] for i in ok}:
                raise AppError(400, f"{x['room']}: choose a design approved for this category and level")
        for x in chosen:
            k = f"{x['room_id']}:{x['slot_id']}"
            s = find_slot(rev, x["room_id"], x["slot_id"])
            old = (sel["swaps"].get(k) or {}).get("item_key") or (s.get("included") or {}).get("item_key")
            prev = sel["swaps"].get(k)
            sel["swaps"][k] = {"item_key": b.item_key, "by": user["name"], "at": now_iso()}
            change(sel, user, c, x["room_id"], x["slot"], await item_brief(old), {"title": it["title"]}, "Changed", {"key": k, "prev": prev})
        msg = f"Applied {it['title']} to {len(chosen)} room{'s' if len(chosen) != 1 else ''}"
    elif b.op in EXTRA_OPS:
        msg = await EXTRA_OPS[b.op](b, c, sel, user)
    else:
        raise AppError(400, "Unknown selection change")
    new = await write(fid, c["u"]["id"], sel["version"], sel)
    if msg:
        await log(fid, user["name"], msg)
        if b.op == "choose" and c["f"].get("status") in ("New", "In meeting"):
            await db.projects.update_one({"id": fid}, {"$set": {"status": "Selected"}})
    return {"ok": True, "version": new["version"], "message": msg, "dropped": new["dropped"] if b.op == "choose" else None}


# ---------- favourites page + share ----------
async def favourites_of(fid, unit_id=None, public=False):
    c = await context(fid, unit_id)
    favs = c["sel"]["favourites"]
    items = {i["key"]: i async for i in db.items.find({"key": {"$in": [x["item_key"] for x in favs]}}, ITEM_FIELDS)}
    import woa_lib1
    for k, d in (await woa_lib1.by_keys([x["item_key"] for x in favs])).items():  # LIB1-W crops / library products (public only when public_safe)
        items[k] = {**d, "audience": "public" if d.get("public_safe") else None}
    rows = []
    for x in favs:
        i = items.get(x["item_key"]) or {}
        room = c["rooms"].get(x.get("room_id") or "", {}).get("name") or "Any room"
        row = {"id": x["id"], "item_key": x["item_key"], "title": i.get("title"), "category": i.get("family_name"), "room": room, "room_id": x.get("room_id"), "final": x.get("final", False)}
        if not public or (i.get("audience") or "").lower() == "public":
            row["hero_asset"] = i.get("hero_asset")
        rows.append(row)
    by_room, by_cat = {}, {}
    for r in rows:
        by_room.setdefault(r["room"], []).append(r)
        by_cat.setdefault(r["category"] or "Other", []).append(r)
    return {"family": display_name(c["f"]["family"]["name"]), "count": len(rows), "by_room": by_room, "by_category": by_cat,
            "rooms": [{"room_id": k, "name": v["name"]} for k, v in c["rooms"].items() if v["scope"] == "in"], "version": c["sel"]["version"], "unit_id": c["u"]["id"]}


@router.get("/families/{fid}/favourites", summary="Family favourites grouped by room and by category")
async def favourites(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    return await favourites_of(fid, unit_id)
