"""PRE5 — Choose items (review hub), Confirm (immutable versions), book "Your selections" (Phase 10). VV flats = flats with a MOD1 pack.
Per space in model order: Look → Pattern → categories (♥ picks, else In-walkthrough "Default", else "Not chosen") → Inspirational / WoA picks with source.
Confirm is staff-only; each version (snapshot + book + PDF) is written once and never updated. No prices anywhere."""
import hashlib
import json
import logging
import re
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, Response
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import card1
import note2
import present2
from book1 import STUDIO_LINE, TITLE, TITLE_HI, clean_title
from core import AppError, db, now_iso
from families import display_name, front

log = logging.getLogger("vv")
NO_MODEL = "This flat has no model yet — add one in Studio"


def failure(what, reason, e, code):
    """GAL2 REQ-2350/2351/2354: a plain message with an 8-character Ref; the Ref goes to the log with the stack trace."""
    ref = uuid.uuid4().hex[:8].upper()
    log.error("%s failed ref=%s", what, ref, exc_info=e)
    return AppError(503 if code == "storage_failed" else 500, f"{what} — {reason}. Ref {ref}", code=code)

router = APIRouter(prefix="/api/card1", tags=["PRE5 Choose items + Confirm + book"])
LOOKS = ("vibe", "poster", "design", "gallery_vibe", "board", "palette")
PER_PAGE = 6
_MEDIA = re.compile(r"^/api/media/([0-9a-f-]{8,})/")


def ref(asset_id, img):
    """An image as {asset_id, img}: a /api/media/<id>/… link becomes its asset (print quality in the PDF)."""
    m = not asset_id and img and _MEDIA.match(img)
    return {"asset_id": asset_id or (m.group(1) if m else None), "img": None if (asset_id or m) else img}


def dline(d):
    return " · ".join(x for x in ((d or {}).get("size"), (d or {}).get("material"), (d or {}).get("finish")) if x)


async def vv_details(rows):
    ids = [r["key"].split(":", 1)[1] for r in rows if r["kind"] in ("pattern", "product")]
    return {i["id"]: i async for i in db.vv_items.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1, "title": 1, "w": 1, "d": 1, "h": 1, "material": 1, "finish": 1})} if ids else {}


def item(state, title, image, label=None, details=None, key=None, category=None, source=None):
    label = None if label == title else label
    return {"state": state, "key": key, "title": clean_title(title), **image, "label": label,
            "details": dline(details), "category": category, "source": source}


def pick(r, det, label=None):
    d = det.get(r["key"].split(":", 1)[1]) if r["kind"] in ("pattern", "product") else None
    details = {"size": card1.dims(d), "material": d.get("material"), "finish": d.get("finish")} if d else {}
    title = r.get("title") or (d or {}).get("name") or (d or {}).get("title") or "Your pick"
    return item("picked", title, ref(r.get("asset_id"), r.get("img")), label or r.get("source"), details, r["key"], r.get("category"), r.get("source"))


def from_card(c, state, label):
    return item(state, c.get("title") or "", ref(c.get("asset_id"), None), label, c.get("details"), c["key"], c.get("category"))


async def vv_site(uid):
    u = uid and await db.units.find_one({"id": uid}, {"_id": 0, "site_id": 1})
    return bool(u and await db.sites.find_one({"id": u["site_id"], "vv1": True}, {"_id": 1}))


async def flat_of(sid):
    s, fid, uid = await card1.ctx(sid)
    p = await present2.unit_pack(uid)
    return s, fid, uid, ((p or {}).get("spaces") or {}).get("list") or []


async def hub_data(fid, uid, lst):
    st = await card1.state(fid, uid)
    rows = [r for r in st["selections"] if not r.get("unavailable")]
    det = await vv_details(rows)
    whole = [pick(r, det, "Whole home look" if r["kind"] in LOOKS else r.get("source") or "Whole home") for r in rows if not r.get("room_id") and r["kind"] not in ("pattern", "product")]
    spaces, missing = [], []
    fill = await plan_filled(fid, uid)
    import home2
    hd = await home2.details([r["key"] for r in rows if r["kind"] == "home"])  # HOME H3 REQ-3062: Home designs in the Summary (picture, look, chips)
    for sp in lst:
        mine = [r for r in rows if r.get("room_id") == sp["id"]]
        cats = sp.get("categories") or []
        used = set()
        looks = [pick(r, det, "Look") for r in mine if r.get("look")]
        used |= {r["key"] for r in mine if r.get("look")}
        pats = [r for r in mine if r["kind"] == "pattern"]
        dp = next((x for x in sp.get("patterns") or [] if x.get("default")), None)
        if pats:
            pattern = pick(pats[-1], det, "Pattern")
        elif dp:
            pattern = from_card(card1.pattern_card(dp, sp), "default", "Default")
        else:
            pattern = item("missing", "Pattern", ref(None, None), "Not chosen")
        used |= {r["key"] for r in pats}
        out_c = []
        for c in cats:
            ps = [r for r in mine if r.get("category_id") == c["id"] and r["key"] not in used]
            used |= {r["key"] for r in ps}
            dflt = next((x for x in c.get("products") or [] if x.get("default")), None)
            if ps:
                its = [pick(r, det, r.get("source")) for r in ps]
            elif dflt:
                its = [from_card(card1.product_card(dflt, c, sp), "default", "Default")]
            else:
                its = []
            out_c.append({"id": c["id"], "name": c["name"], "state": "picked" if ps else "default" if dflt else "missing", "items": its})
        missing += missing_in(sp, mine, fill.get(sp["id"]))
        homes = [{**pick(r, det, "Home design"), "colours": [c["hex"] for c in (hd.get(r["key"]) or {}).get("colours") or []][:8]} for r in mine if r["kind"] == "home"]
        used |= {r["key"] for r in mine if r["kind"] == "home"}
        extras = [pick(r, det, r.get("source")) for r in mine if r["key"] not in used]
        spaces.append({"id": sp["id"], "name": sp["name"], "size": size(sp), "looks": looks, "pattern": pattern, "categories": out_c, "extras": extras,
                       **({"homes": homes} if homes else {})})  # only when there are some: every other family's digest stays the same
    return {"whole": whole, "spaces": spaces, "missing": missing}


def missing_in(sp, mine, filled=()):
    """HRT1: the one 'to choose' rule (Confirm sheet + Heart). A room's pattern is to choose when the room offers patterns and has
    no pick and no default; a product category (allow-several or not) when it has no pick and no default — unless it is optional.
    `mine` = this room's available selections."""
    out = []
    if sp.get("patterns") and not any(r["kind"] == "pattern" for r in mine) and not any(x.get("default") for x in sp["patterns"]):
        out.append({"space_id": sp["id"], "space": sp["name"], "category_id": None, "category": "Pattern"})
    for c in sp.get("categories") or []:
        if c.get("optional") or any(r.get("category_id") == c["id"] for r in mine) or any(x.get("default") for x in c.get("products") or []) or \
                (filled and roomplan_norm(c["name"]) in filled):  # SEL1: the vibe fills it (or it was left out)
            continue
        out.append({"space_id": sp["id"], "space": sp["name"], "category_id": c["id"], "category": c["name"]})
    return out


def roomplan_norm(name):
    from roomplan import norm
    return norm(name)


async def plan_filled(fid, uid):
    import roomplan
    return roomplan.filled(await roomplan.plan(fid, uid))


def size(sp):
    f = 0.3048 if sp.get("unit", "ft") == "ft" else 1
    lm, wm = (sp.get("size_l") or 0) * f, (sp.get("size_w") or 0) * f
    return f"{present2.ftin(lm)} × {present2.ftin(wm)}" if lm and wm else None


def digest(snap):
    return hashlib.sha256(json.dumps({"whole": snap["whole"], "spaces": snap["spaces"]}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


async def versions(fid, uid):
    return [v async for v in db.pre5_versions.find({"family_id": fid, "unit_id": uid}, {"_id": 0, "book": 0, "snapshot": 0, "plan": 0}).sort("n", -1)]


async def plan_sig(fid, uid):
    import roomplan
    return roomplan.sig(await roomplan.plan(fid, uid))


async def plan_record(fid, uid):
    import roomplan
    pl = await roomplan.plan(fid, uid)
    return {"plan_sig": roomplan.sig(pl), "plan": pl["rooms"]}  # SEL1: the version keeps the room plan it was made from


async def sel_sig(fid, uid):
    rows = sorted([r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid}, {"_id": 0})], key=lambda r: (r.get("key") or "", r.get("room_id") or ""))
    notes = await note2.sig_rows(fid, uid)  # NOTE2: any note change re-enables Confirm; no notes → the same hash as before
    return hashlib.sha256(json.dumps([rows, notes] if notes else rows, sort_keys=True, default=str).encode()).hexdigest()


async def changed(last, fid, uid, cur):
    """'Changed since vN': the hearts (digest, as before) or the room plan's vibe rows / unticks (SEL1). Versions made before SEL1 carry no
    plan signature — for them only a tick / untick made after the version counts, so nothing shows as changed by this release alone."""
    if last["hash"] != cur:
        return True
    if "sel_sig" in last and last["sel_sig"] != await sel_sig(fid, uid):  # CONF2: a note, Keep / Rejected or any heart field change counts too
        return True
    if "plan_sig" in last:
        return last["plan_sig"] != await plan_sig(fid, uid)
    e = await db.roomplan_edits.find_one({"family_id": fid, "unit_id": uid}, {"_id": 0, "at": 1})
    return bool(e and e["at"] > last["at"])


async def hub_for(fid, uid, lst):
    d = await hub_data(fid, uid, lst)
    vs = await versions(fid, uid)
    cur = digest(d)
    last = vs[0] if vs else None
    return {"vv": True, **d, "n_missing": len(d["missing"]), "hash": cur,
            "version": last and {"n": last["n"], "at": last["at"], "changed": await changed(last, fid, uid, cur)},
            "versions": [{"n": v["n"], "at": v["at"], "by": v["by"], "counts": v["counts"], "pages": v.get("pdf_pages")} for v in vs]}


@router.get("/{sid}/hub", summary="PRE5: Choose items — every space of this VV flat in model order: Look, Pattern, categories (♥ / Default / Not chosen), "
            "Inspirational / WoA picks with source; Whole home on top; '<n> to choose'; latest version + 'Changed since'. Non-VV flats → {vv: false}")
async def hub(sid: str, user=Depends(front)):
    try:
        s, fid, uid, lst = await flat_of(sid)
    except AppError as e:  # CONF2: no family / flat linked → a plain reason + one action, never a vanished button
        if e.status != 400:
            raise
        sess = await card1.session(sid)
        return {"vv": False, "no_flat": True, "reason": "Link the family's flat to this meeting to confirm", "family_id": sess.get("family_id")}
    try:
        if not lst:  # SEL1: older families confirm too (a VV flat without a model still can't)
            return {"vv": False, "no_flat": True, "family_id": fid} if not uid else await older_hub(fid, uid)  # MEET3: a VV flat without a model confirms too
        import book2
        try:
            lo = await book2.leaves_out(fid, uid)
        except Exception:  # noqa: BLE001 — CONF2: the Confirm sheet's book note is optional; never let it hide Confirm
            lo = []
        return {**await hub_for(fid, uid, lst), "book_leaves_out": lo}  # BOOK2: shown on the Confirm sheet
    except AppError:
        raise
    except Exception as e:  # noqa: BLE001 — CONF2: unexpected live data → plain message + Ref (the UI shows Retry), never a silent hide
        raise failure("Couldn't load Confirm", "something went wrong — try again", e, "hub_failed")


# ---------- the book (BOOK1 look) ----------
def sel_pages(title_of, groups, eyebrow):
    """'Your selections': one page or more per space — large images, names, size · material · finish. Never prices."""
    out = []
    for g in groups:
        its = [x for x in g["items"] if x.get("asset_id") or x.get("img") or x.get("plan")]  # SEL1 plan rows print even without a picture
        if not its and not g.get("missing"):
            continue
        chunks = [its[i:i + PER_PAGE] for i in range(0, len(its), PER_PAGE)] or [[]]
        for j, ch in enumerate(chunks):
            out.append({"kind": "selections", "title": title_of(g) + (" (continued)" if j else ""), "eyebrow": eyebrow, "size": g.get("size"),
                        "items": [{k: x.get(k) for k in ("title", "asset_id", "img", "label", "details", "plan") if k != "plan" or x.get("plan")} for x in ch],
                        "missing": g.get("missing") if j == len(chunks) - 1 else [], "note": None if ch else "Still to choose"})
    return out


async def older_pages(fid, uid):
    """Older (non-VV) families: a 'Your selections' chapter from their own CARD1 selections, grouped by room — nothing when there are none."""
    rows = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid, "kind": {"$ne": "jewel"}}, {"_id": 0}).sort("at", 1)]  # HJ3: jewels have their own chapter
    if not rows:
        return []
    det = await vv_details(rows)
    gs = {}
    for r in rows:
        gs.setdefault(r.get("room") if r.get("room_id") else "Whole home", []).append(pick(r, det, "Look" if r.get("look") else r.get("source")))
    return sel_pages(lambda g: g["name"], [{"name": k, "items": v} for k, v in gs.items()], "Your selections")


def groups_of(snap):
    gs = [{"name": "Whole home", "items": snap["whole"]}] if snap["whole"] else []
    for sp in snap["spaces"]:
        its = sp["looks"] + ([sp["pattern"]] if sp["pattern"]["state"] != "missing" else []) + [x for c in sp["categories"] for x in c["items"]] + sp["extras"] + sp.get("homes", [])
        gs.append({"name": sp["name"], "size": sp["size"], "items": its, "missing": [c["name"] for c in sp["categories"] if c["state"] == "missing"]})
    return gs


async def vv_book(fid, uid, lst, snap, n, at):
    f = await db.projects.find_one({"id": fid}, {"_id": 0, "family": 1})
    nm = await present2.names(uid)
    fam = display_name(((f or {}).get("family") or {}).get("name"))
    gs = groups_of(snap)
    hero = next((x["asset_id"] for g in gs[1 if snap["whole"] else 0:] + gs for x in g["items"] if x.get("asset_id")), None)  # a room's own pick before a whole-home board
    date = datetime.fromisoformat(at).strftime("%-d %B %Y")
    pages = [{"kind": "cover", "title": TITLE, "title_hi": TITLE_HI, "family": fam, "place": " · ".join(x for x in (nm.get("project"), nm.get("tower"), nm.get("code")) if x),
              "date": date, "hero": hero, "style": f"Your selections · v{n}"},
             {"kind": "home", "title": "Your home", "plan": None, "rooms": [{"name": sp["name"], "size": size(sp) or ""} for sp in lst], "flat_type": None}]
    pages += sel_pages(lambda g: g["name"], groups_of(snap), f"Your selections · v{n} · {date}")
    st2 = await db.settings.find_one({"id": "cus2"}, {"_id": 0, "studio_phone": 1, "address": 1}) or {}
    pages.append({"kind": "closing", "title": STUDIO_LINE, "contact": " · ".join(x for x in (st2.get("studio_phone"), st2.get("address")) if x), "family": fam})
    for i, p in enumerate(pages):
        p["n"] = i + 1
    return {"title": TITLE, "title_hi": TITLE_HI, "family": fam, "unit_id": uid, "pages": pages, "total": len(pages), "version": n}


async def pdf_of(book):
    import book1
    from book1_pdf import render
    paths = {}
    large = {h["asset_id"] for p in book["pages"] for h in p.get("hearts") or [] if h.get("variant") == "large"}  # HJ3 jewels only; every other page unchanged
    async for a in db.assets.find({"id": {"$in": list(book1.assets_of(book))}}, {"_id": 0, "id": 1, "variants": 1}):
        v = a.get("variants") or {}
        best = (v.get("large") if a["id"] in large else None) or v.get("original") or v.get("large") or v.get("card")
        if best:
            paths[a["id"]] = best["path"]
    skipped = []
    data = await run_in_threadpool(render, book, paths, skipped)
    if skipped:
        log.warning("book PDF for %s: %d image(s) skipped: %s", book.get("family"), len(skipped), skipped[:10])
    return data


async def older_snap(fid, uid):
    """SEL1: an older family's version — its room plan (hearted, Items & swaps, the look's items; read only) + whole-home hearts."""
    import roomplan
    pl = await roomplan.plan(fid, uid)
    rows = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid, "kind": {"$ne": "jewel"}}, {"_id": 0}).sort("at", 1)]
    det = await vv_details(rows)
    ids = {rm["id"] for rm in pl["rooms"]}
    st = {"hearted": "picked", "upload": "picked", "swapped": "picked", "vibe": "default", "default": "default"}
    spaces = []
    for rm in pl["rooms"]:
        mine = [r for r in rows if r.get("room_id") == rm["id"]]
        refs = {p.get("item_ref") for p in rm["products"]}
        prods = [{**item(st[p["source"]], p["title"], ref(p.get("asset_id"), None), f"{p['category'].capitalize()} · {p['label']}", key=p.get("item_ref"), category=p["category"],
                         source=p["label"]), "plan": True} for p in rm["products"] if p["source"] in st]
        spaces.append({"id": rm["id"], "name": rm["name"], "size": None, "looks": [pick(r, det, "Look") for r in mine if r.get("look")],
                       "pattern": item("missing", "Pattern", ref(None, None), "Not chosen"), "categories": [],
                       "extras": prods + [pick(r, det, r.get("source")) for r in mine if not r.get("look") and r["key"] not in refs]})
    whole = [pick(r, det, "Look" if r.get("look") else r.get("source") or "Whole home") for r in rows if not r.get("room_id") or r["room_id"] not in ids]
    return {"whole": whole, "spaces": spaces, "missing": []}, [{"id": rm["id"], "name": rm["name"]} for rm in pl["rooms"]]


async def older_hub(fid, uid):
    snap, _ = await older_snap(fid, uid)
    vs = await versions(fid, uid)
    cur, last = digest(snap), (vs[0] if vs else None)
    return {"vv": False, "older": True, "whole": snap["whole"], "spaces": snap["spaces"], "missing": [], "n_missing": 0, "hash": cur,
            "version": last and {"n": last["n"], "at": last["at"], "changed": await changed(last, fid, uid, cur)},
            "versions": [{"n": v["n"], "at": v["at"], "by": v["by"], "counts": v["counts"], "pages": v.get("pdf_pages")} for v in vs]}


async def confirm_book(fid, uid, lst, snap, n, at, older=False):
    """GAL2: Confirm always gets a book — rich → rich without pictures → the simple VV book; each step down is logged with its Ref.
    SEL1: older families get the plan-built book (their rooms from the plan) straight away."""
    import book2
    if older:
        book = await vv_book(fid, uid, lst, snap, n, at)
    else:
        try:
            book = await book2.vv_rich(fid, uid, lst, n, at)  # BOOK2: new versions get the richer book (earlier versions are never rebuilt)
        except Exception as e:  # noqa: BLE001
            ref = failure("Confirm", "rich book", e, "book_failed").message[-8:]
            book = await vv_book(fid, uid, lst, snap, n, at)
            return book, await pdf_of(book), f"made as the simple book (Ref {ref})"
    try:
        return book, await pdf_of(book), None
    except Exception as e:  # noqa: BLE001 — a picture reportlab can't handle: the same book without pictures
        ref = failure("Confirm", "book pictures", e, "book_failed").message[-8:]
        try:
            from book1_pdf import render
            return book, await run_in_threadpool(render, book, {}), f"made without pictures (Ref {ref})"
        except Exception as e2:  # noqa: BLE001
            raise failure("Couldn't confirm", "the book couldn't be made — try again", e2, "book_failed")


class ConfirmIn(BaseModel):
    anyway: bool = False


@router.post("/{sid}/confirm", summary="PRE5 staff: freeze version N (choices + images + sources), its book and PDF — never altered later. "
             "Items 'Not chosen' → 409 with the list unless anyway=true. The TV / share token / signed-out can't call this")
async def confirm(sid: str, b: ConfirmIn, user=Depends(front)):
    try:
        return await _confirm(sid, b, user)
    except AppError:
        raise
    except Exception as e:  # noqa: BLE001 — GAL2: every unexpected failure gets a plain message + Ref
        raise failure("Couldn't confirm", "something went wrong — try again", e, "confirm_failed")


async def _confirm(sid, b, user):
    """MEET3: Confirm only FREEZES the version (choices, snapshot, plan) — no book, no PDF, no storage write. Works with nothing chosen and
    for every family kind (VV with or without a model, older, new). Idempotent: nothing changed since the last version → that version."""
    s, fid, uid, lst = await flat_of(sid)
    older = not lst
    snap, lst = (await older_snap(fid, uid)) if older else (await hub_data(fid, uid, lst), lst)
    if snap["missing"] and not b.anyway:
        raise AppError(409, f"{len(snap['missing'])} to choose", fields=[f"{m['space']} · {m['category']}" for m in snap["missing"]])
    try:  # CONF3: the unique index guards double taps; if it can't be built (e.g. old duplicate rows) the version is still saved
        await db.pre5_versions.create_index([("family_id", 1), ("unit_id", 1), ("n", 1)], unique=True)
    except Exception as e:  # noqa: BLE001
        failure("Confirm", "version index", e, "confirm_index")
    last = await db.pre5_versions.find_one({"family_id": fid, "unit_id": uid}, {"_id": 0, "n": 1, "hash": 1, "at": 1, "plan_sig": 1, "sel_sig": 1}, sort=[("n", -1)])
    h = digest(snap)
    if last and not await _safe(changed(last, fid, uid, h), True, "change check", []):  # a second tap / nothing new: the same version, no duplicate
        out = await older_hub(fid, uid) if older else await hub_for(fid, uid, lst)
        out["confirm_note"] = f"Already confirmed as version {last['n']}"
        return out
    n, at = (last or {}).get("n", 0) + 1, now_iso()
    import book2
    skipped = []  # CONF3 REQ-2961: an optional part that can't be read is left out of the version (recorded here), never a failed Confirm
    rich = None if older else await _safe(book2.rich_inputs(fid, uid), None, "book inputs", skipped)  # MEET3: the choices the VV book is built from
    counts = _safe_sync(lambda: {"picked": sum(1 for g in groups_of(snap) for x in g["items"] if x.get("state") == "picked"),
                                 "default": sum(1 for g in groups_of(snap) for x in g["items"] if x.get("state") == "default"), "missing": len(snap["missing"])},
                        {"picked": 0, "default": 0, "missing": len(snap.get("missing") or [])}, "counts", skipped)
    plan = await _safe(plan_record(fid, uid), {"plan_sig": None, "plan": []}, "room plan", skipped)
    v = {"id": hashlib.sha1(f"{fid}{uid}{n}".encode()).hexdigest()[:12], "family_id": fid, "unit_id": uid, "n": n, "at": at, "by": user.get("name") or user.get("email") or "Staff",
         "counts": counts, "snapshot": snap, "hash": h, "lst": lst, "older": older, "rich": rich, "book": None, "pdf_path": None, "pdf_status": "to_make", "pdfs": [], "meet3": True,
         **plan, "sel_sig": await _safe(sel_sig(fid, uid), None, "selection signature", skipped), "notes2": await _safe(note2.grouped(fid, uid), [], "notes", skipped)}
    import home3
    v["home"] = await _safe(home3.freeze(fid, uid, v["id"]), [], "home designs", skipped)  # HOME H3 REQ-3083/3084: own blocks + picture copies
    if v.get("rich"):
        v["rich"]["home"] = v["home"]  # the classic book reads its frozen inputs
    v = _storable(v, skipped)
    v["skipped"] = skipped
    try:
        await db.pre5_versions.insert_one(v)
    except DuplicateKeyError:  # two taps at once: the unique (family, flat, n) index keeps one
        raise AppError(409, "Someone just confirmed — please refresh")
    try:
        await card1.audit(user, fid, "confirm", f"v{n}", f"Version {n}", [f"{counts['picked']} picked · {counts['default']} default · {counts['missing']} not chosen"]
                          + [f"Skipped: {x['part']} (Ref {x['ref']})" for x in skipped])
        await card1.ping(sid, None)
    except Exception as e:  # noqa: BLE001 — the version is saved; an audit / TV ping failure must not report a failed Confirm
        failure("Confirm", "audit / TV ping", e, "confirm_after")
    out = await older_hub(fid, uid) if older else await hub_for(fid, uid, lst)
    out["confirm_note"] = f"Confirmed as version {n}"
    if skipped:
        out["confirm_skipped"] = [x["part"] for x in skipped]
    return out


async def _safe(coro, default, part, skipped):
    """CONF3: an optional part of Confirm — on any error: logged with its Ref (Studio → Error log), recorded as skipped, default used."""
    try:
        return await coro
    except AppError:
        raise
    except Exception as e:  # noqa: BLE001
        skipped.append({"part": part, "ref": failure("Confirm", part, e, "confirm_part").message[-8:], "error": type(e).__name__})
        return default


def _safe_sync(fn, default, part, skipped):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        skipped.append({"part": part, "ref": failure("Confirm", part, e, "confirm_part").message[-8:], "error": type(e).__name__})
        return default


OPTIONAL = (("rich", None, "book inputs"), ("notes2", [], "notes"), ("plan", [], "room plan"), ("lst", [], "space list"))


def _storable(v, skipped):
    """CONF3: the version must be a valid Mongo document under 16 MB — computed parts are made BSON-safe (sets → lists, keys → text);
    if it is still too big, optional parts are dropped in order and recorded as skipped."""
    import bson
    from fastapi.encoders import jsonable_encoder
    for k, default, part in OPTIONAL + (("snapshot", None, None),):
        try:
            bson.encode({k: v[k]})
        except Exception as e:  # noqa: BLE001
            try:
                v[k] = jsonable_encoder(v[k])
                bson.encode({k: v[k]})
            except Exception as e2:  # noqa: BLE001
                if not part:
                    raise
                skipped.append({"part": part, "ref": failure("Confirm", part, e2, "confirm_part").message[-8:], "error": type(e).__name__})
                v[k] = default
    for k, default, part in OPTIONAL:
        if len(bson.encode(v)) < 15_000_000:
            break
        skipped.append({"part": part, "ref": failure("Confirm", part, ValueError("version over 15 MB"), "confirm_part").message[-8:], "error": "TooLarge"})
        v[k] = default
    return v


async def book_of(v):
    """MEET3: a version frozen without a book → its book made from the FROZEN snapshot (the same builder Confirm used; not stored)."""
    if v.get("book"):
        return v["book"]
    import book2
    if v.get("older"):
        return await book2.older_filtered(v["family_id"], v["unit_id"], await vv_book(v["family_id"], v["unit_id"], v.get("lst") or [], v["snapshot"], v["n"], v["at"]))  # Book options
    try:
        if v.get("rich"):
            return await book2.vv_rich(v["family_id"], v["unit_id"], v.get("lst") or [], v["n"], v["at"], frozen=v["rich"])
        return {**await book2.vv_rich(v["family_id"], v["unit_id"], v.get("lst") or [], v["n"], v["at"]), "footer_note": "Built from current choices"}  # a version frozen before MEET3 stored its choices
    except Exception as e:  # noqa: BLE001
        failure("Book", "rich book", e, "book_failed")
        return await vv_book(v["family_id"], v["unit_id"], v.get("lst") or [], v["snapshot"], v["n"], v["at"])


async def version_doc(fid, uid, n):
    v = await db.pre5_versions.find_one({"family_id": fid, "unit_id": uid, "n": n}, {"_id": 0})
    if not v:
        raise AppError(404, "No such version")
    return v


@router.get("/{sid}/versions/{n}", summary="PRE5: a confirmed version's frozen book (its own family's staff only)")
async def version(sid: str, n: int, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    v = await version_doc(fid, uid, n)
    return await book_of(v)


@router.get("/{sid}/versions/{n}/pdf", summary="PRE5: a confirmed version's PDF, byte-for-byte as made at Confirm")
async def version_pdf(sid: str, n: int, user=Depends(front)):
    from storage import get_object
    s, fid, uid = await card1.ctx(sid)
    v = await version_doc(fid, uid, n)
    last = (v.get("pdfs") or [None])[-1]
    path, sha = (v["pdf_path"], v.get("pdf_sha256")) if v.get("pdf_path") else ((last["path"], last["sha256"]) if last else (None, None))
    if not path:
        raise AppError(404, "No PDF yet — create it from the family profile (Confirmed selections)", code="no_pdf")
    data, _ = await run_in_threadpool(get_object, path)
    name = f"{(v.get('book') or {}).get('family') or 'Family'} - Your selections v{n}.pdf".encode("ascii", "ignore").decode() or "book.pdf"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "X-Content-SHA256": sha})


# ---------- share link + TV ----------
PENDING = "Your selections will appear here after confirmation"


async def is_vv(uid):
    p = uid and await present2.unit_pack(uid)
    return bool(((p or {}).get("spaces") or {}).get("list"))


async def share_book(fid, uid):
    """The latest confirmed version's book, else a single calm page."""
    import book1
    v = await db.pre5_versions.find_one({"family_id": fid, "unit_id": uid}, {"_id": 0}, sort=[("n", -1)])
    if v:
        v["book"] = await book_of(v)  # REL1: a share link can be forwarded — the cover shows project · tower, never the flat code (the stored version stays as it is)
        code = (await present2.names(uid)).get("code")
        pages = [{**pg, "place": " · ".join(x for x in pg["place"].split(" · ") if x != code)} if pg.get("kind") == "cover" and pg.get("place") and code else pg for pg in v["book"]["pages"]]
        b = note2.public({**v["book"], "pages": pages})  # NOTE2: notes stay staff-only
        return b, book1.assets_of(b)
    f = await db.projects.find_one({"id": fid}, {"_id": 0, "family": 1})
    fam = display_name(((f or {}).get("family") or {}).get("name"))
    return {"title": TITLE, "title_hi": TITLE_HI, "family": fam, "unit_id": uid, "pending": PENDING, "total": 1,
            "pages": [{"kind": "pending", "title": TITLE, "title_hi": TITLE_HI, "note": PENDING, "family": fam, "n": 1}]}, set()


async def tv_hub(s):
    """TV mirror of Choose items, read-only: spaces, chosen images, Default chips, version badge. No staff controls."""
    uid = await present2.unit_of(s["id"])
    p = await present2.unit_pack(uid)
    lst = ((p or {}).get("spaces") or {}).get("list") or []
    d = await hub_for(s["family_id"], uid, lst)
    sps = [{"name": "Whole home", "items": d["whole"]}] if d["whole"] else []
    for sp in d["spaces"]:
        sps.append({"name": sp["name"], "items": sp["looks"] + [sp["pattern"]] + [x for c in sp["categories"] for x in c["items"]] + sp["extras"],
                    "missing": [c["name"] for c in sp["categories"] if c["state"] == "missing"]})
    v = d["version"]
    badge = None if not v else f"Changed since v{v['n']}" if v["changed"] else f"v{v['n']} confirmed"
    return {"spaces": [{"name": x["name"], "missing": x.get("missing") or [], "items": [{"title": i["title"], "asset_id": i.get("asset_id"), "chip": "Default" if i["state"] == "default" else "♥" if i["state"] == "picked" else None,
                                                                                         "label": i.get("label")} for i in x["items"] if i["state"] != "missing"]} for x in sps],
            "badge": badge, "n_missing": d["n_missing"]}

