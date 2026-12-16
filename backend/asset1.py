"""ASSET1: one read-only library over every asset VV has, draft import of external asset cards (schema-checked, idempotent, never deletes),
Owner review, and fit-engine suggestions per flat room. Assigning uses the existing FM1 links / FM2 option picture endpoints."""
import hashlib
import io
import json
import os
import re
import zipfile
from typing import Optional

import jsonschema
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel

import fit as FIT
from core import AppError, db, now_iso, owner_only
from routes_studio import editor

router = APIRouter(prefix="/api/asset1", tags=["ASSET1 asset library"])
SCHEMA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "schemas", "asset_card.schema.json")))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)
ROOMS = {"living": "living", "dining": "dining", "kitchen": "kitchen", "guest": "guest", "master": "master", "balcony": "balcony", "ensuite": "bath", "common-bath": "bath", "common": "bath",
         "bath": "bath", "bedroom": "bedroom", "kids": "kids", "study": "study", "pooja": "pooja", "foyer": "foyer"}
KIND = {"pano": "pano", "image": "picture", "gallery": "picture", "picture": "picture", "still": "picture", "video": "film", "film": "film", "plan": "plan", "tour": "walkthrough",
        "walkthrough": "walkthrough", "pdf": "document", "model": "model"}


TAGS = ("quality", "materials", "colours", "level", "style", "camera_angle", "india_fit")


def _blank(v):
    return v is None or v == [] or v == "" or (isinstance(v, dict) and v.get("v") in (None, "", []))


async def _all():
    cards, gaps = {}, {}
    async for c in db.fit_cards.find({}, {"_id": 0, "id": 1, "reviewed": 1, "needs_review": 1, **{f: 1 for f in TAGS}}):
        cards[c["id"]] = c.get("reviewed") or {}
        gaps[c["id"]] = [f.replace("_", " ") for f in TAGS if _blank(c.get(f)) or f in (c.get("needs_review") or [])]  # A1.12: blank = needs review; never guessed
    out = []
    async for p in db.pictures.find({"status": "Pre-approved"}, {"_id": 0, "id": 1, "source": 1, "room_class": 1, "style": 1, "display": 1, "asset_id": 1, "credit": 1, "licence": 1, "title": 1}):
        rv = cards.get(p["id"], {})
        out.append({"id": p["id"], "kind": "picture", "source": p.get("source"), "room": rv.get("room") or p.get("room_class"), "option": rv.get("type"), "level": rv.get("level"),
                    "title": p.get("title") or "", "thumb": (p.get("display") or {}).get("card") or (p.get("display") or {}).get("src"), "asset_id": p.get("asset_id"), "missing": gaps.get(p["id"]), "credit": (p.get("credit") or {}).get("name") if isinstance(p.get("credit"), dict) else p.get("credit")})
    async for f in db.films.find({"archived": {"$ne": True}}, {"_id": 0, "id": 1, "title": 1, "thumbnail": 1, "source": 1, "tags": 1}):
        out.append({"id": f["id"], "kind": "film", "source": "youtube", "room": (f.get("tags") or {}).get("room"), "option": None, "level": (f.get("tags") or {}).get("level"),
                    "title": f.get("title") or "", "thumb": f.get("thumbnail"), "credit": f.get("source")})
    async for t in db.tours.find({"archived": {"$ne": True}}, {"_id": 0, "id": 1, "title": 1, "cover": 1, "provider": 1, "type": 1}):
        out.append({"id": t["id"], "kind": "walkthrough", "source": t.get("provider"), "room": None, "option": None, "level": None, "title": t.get("title") or "", "thumb": t.get("cover"), "credit": t.get("provider")})
    async for x in db.poster_renders.find({"outdated": {"$ne": True}}, {"_id": 0, "id": 1, "title": 1, "board_code": 1}):
        out.append({"id": x["id"], "kind": "poster", "source": "vv-original", "room": None, "option": None, "level": None, "title": x.get("title") or x.get("board_code") or "", "thumb": None, "credit": "VV Interio"})
    async for x in db.plan_files.find({"deleted_at": None}, {"_id": 0, "id": 1, "name": 1, "kind": 1}):
        out.append({"id": x["id"], "kind": "plan", "source": "vv-original", "room": "whole-flat", "option": None, "level": None, "title": x.get("name") or "", "thumb": None, "credit": "VV Interio"})
    async for c in db.asset_cards.find({"status": "approved"}, {"_id": 0}):
        k = c["card"]
        out.append({"id": c["id"], "kind": k["kind"], "source": k["source"], "room": k["roomType"], "option": next((i["optionType"] for i in k.get("items", [])), None), "level": k.get("level"),
                    "title": k.get("title") or k["assetId"], "thumb": None, "credit": k.get("credit"), "card": True})
    return out


@router.get("/library", summary="Every asset VV has (pictures, films, walkthroughs, posters, plans, approved cards), filterable; read-only")
async def library(kind: str = "", room: str = "", option: str = "", level: str = "", source: str = "", q: str = "", page: int = 0, user=Depends(editor)):
    allx = await _all()
    rx = re.compile(re.escape(q.strip()), re.I) if q.strip() else None
    xs = [x for x in allx if (not kind or x["kind"] == kind) and (not room or x["room"] == room) and (not option or (x["option"] or "") == option)
          and (not level or x["level"] == level) and (not source or x["source"] == source) and (not rx or rx.search(f"{x['title']} {x['option'] or ''} {x['credit'] or ''}"))]
    facet = lambda k: sorted({x[k] for x in allx if x[k]})  # noqa: E731
    counts = {}
    for x in allx:
        counts[x["kind"]] = counts.get(x["kind"], 0) + 1
    carded = [x for x in allx if x.get("missing") is not None]
    return {"total": len(xs), "counts": counts, "complete": sum(1 for x in carded if not x["missing"]), "needs_review": sum(1 for x in carded if x["missing"]), "items": xs[page * 60:(page + 1) * 60], "more": (page + 1) * 60 < len(xs),
            "facets": {"kind": facet("kind"), "room": facet("room"), "option": facet("option"), "level": facet("level"), "source": facet("source")}}


def to_card(a, collection):
    """Experience manifest asset → asset card (Marine v2 has no geometry: roomType + kind only)."""
    if "roomType" in a:
        return a
    vs = a.get("variants") or []
    vs = [{"role": k, **v} for k, v in vs.items()] if isinstance(vs, dict) else vs
    var = [{"role": v.get("role") or "file", **({"variantId": v["variantId"]} if v.get("variantId") else {}),
            **({"path": v.get("file") or v["path"]} if v.get("file") or v.get("path") else {}),
            **{x: v[x] for x in ("stableVariantId", "version", "mime", "url", "width", "height", "bytes", "sha256", "previousFiles") if x in v}} for v in vs]
    c = {"assetId": a.get("assetId"), "source": "experience", **({"collection": a.get("collection") or collection} if a.get("collection") or collection else {}), "kind": KIND.get(a.get("kind"), a.get("kind")),
         "title": a.get("title") or "", "variants": var, "credit": a.get("credit") or "", "roomType": ROOMS.get(a.get("roomId"), a.get("roomId") or "whole-flat")}
    if a.get("level"):
        c["level"] = a["level"]
    return c


class Import(BaseModel):
    manifest: dict
    extract: bool = False  # a selected extract of cards already imported (e.g. the film alone): no new cards may appear


MATERIAL = ("source", "credit", "licence")
VKEYS = ("variantId", "sha256", "bytes", "path")


def _vkey(v):
    return v.get("stableVariantId") or v.get("variantId") or v["role"]


def check_card(c, old, extract):
    """A1.007 rules. Returns (errors, held reason or None)."""
    errs = []
    for v in c.get("variants", []):
        if v.get("bytes") == 0 or (v.get("sha256") or "").strip("0") == "" and "sha256" in v:
            errs.append(f"Substituted zero file in {_vkey(v)}")
    for it in c.get("items", []):
        if it.get("visible") and it.get("confirmed") is False:
            errs.append(f"Item {it.get('itemId')} is claimed visible but is not confirmed")
    if old is None:
        if extract:
            errs.append("Extra card: not in the imported set")
        return errs, None
    if old.get("status") == "retired":
        return errs, "Retired: no text or file is applied to a retired record"
    ov = {_vkey(v): v for v in old["card"].get("variants", [])}
    nv = {_vkey(v): v for v in c.get("variants", [])}
    for k, o in ov.items():
        if o.get("role") == "supporting" and k not in nv and extract:
            errs.append(f"Lost supporting file {k} (e.g. the poster)")
    for k, v in nv.items():
        o = ov.get(k)
        if o and any(v.get(x) != o.get(x) for x in ("sha256", "bytes") if x in v) and (v.get("version") or 1) <= (o.get("version") or 1):
            errs.append("File or history changed in place")
    return errs, None


def merge(old, c):
    """Replace = a new version under the same assetId / stableVariantId, prior name, version and digest kept. Material changes are recorded, never ignored."""
    card, changes = old["card"], []
    by = {_vkey(v): v for v in card.get("variants", [])}
    for v in c.get("variants", []):
        k, o = _vkey(v), by.get(_vkey(v))
        if o is None:
            card.setdefault("variants", []).append(v)
            changes.append(f"added file {k}")
        elif any(v.get(x) != o.get(x) for x in VKEYS if x in v):
            prev = (o.get("previousFiles") or []) + [{x: o[x] for x in ("path", "variantId", "version", "bytes", "sha256", "mime") if x in o}]
            o.clear()
            o.update({**v, "version": v.get("version") or (prev[-1].get("version") or 1) + 1, "previousFiles": prev})
            changes.append(f"new version of {k}")
    for f in MATERIAL:
        if c.get(f) is not None and c.get(f) != card.get(f):
            changes.append(f"{f} changed")
            card[f] = c[f]
    return card, changes


@router.post("/import", summary="Import external asset cards as DRAFTS: schema-checked, idempotent, replace keeps history, retire hides, in-place changes refused, never deletes")
async def import_cards(b: Import, user=Depends(owner_only("Only the Owner imports asset cards"))):
    assets = b.manifest.get("assets") if "assets" in b.manifest else [b.manifest]
    if not isinstance(assets, list) or not assets:
        raise AppError(400, "No assets in this file", fields=["manifest"])
    out = {"imported": 0, "unchanged": 0, "versioned": 0, "retired": 0, "held": [], "errors": []}
    for a in assets:
        c = to_card(a, b.manifest.get("collection"))
        retire = bool(a.get("retired") or a.get("action") == "retire")
        c.pop("retired", None)
        c.pop("action", None)
        errs = [e.message for e in VALIDATOR.iter_errors(c)]
        old = await db.asset_cards.find_one({"id": c.get("assetId")}, {"_id": 0}) if c.get("assetId") else None
        more, held = check_card(c, old, b.extract) if not errs else ([], None)
        if errs or more:
            out["errors"].append({"assetId": a.get("assetId"), "errors": (errs + more)[:4]})
            continue
        if held:
            out["held"].append({"assetId": c["assetId"], "reason": held})
            continue
        for v in c.get("variants", []):  # one stored copy per file digest, however many cards use it (the Living poster on the pano and the film)
            if v.get("sha256"):
                await db.asset_files.update_one({"sha256": v["sha256"]}, {"$setOnInsert": {"sha256": v["sha256"], "file": v.get("path"), "bytes": v.get("bytes"), "mime": v.get("mime"),
                                                                                          "first_asset": c["assetId"], "at": now_iso()}, "$addToSet": {"used_by": c["assetId"]}}, upsert=True)
        if old is None:
            await db.asset_cards.insert_one({"id": c["assetId"], "card": c, "status": "retired" if retire else "draft", "vocabulary": "unresolved", "history": [],
                                             "imported_at": now_iso(), "imported_by": user["name"]})
            out["imported"] += 1
            continue
        card, changes = merge(old, c)
        if retire:
            await db.asset_cards.update_one({"id": c["assetId"]}, {"$set": {"status": "retired", "card": card}, "$push": {"history": {"at": now_iso(), "by": user["name"], "change": "retired", "was": old["status"]}}})
            out["retired"] += 1
        elif changes:  # material change: back to draft for review, recorded in history
            await db.asset_cards.update_one({"id": c["assetId"]}, {"$set": {"card": card, "status": "draft"}, "$push": {"history": {"at": now_iso(), "by": user["name"], "change": changes, "was": old["status"]}}})
            out["versioned"] += 1
        else:
            out["unchanged"] += 1
    out["drafts"] = await db.asset_cards.count_documents({"status": "draft"})
    return out


@router.get("/cards/{aid}/export", summary="One card exactly as stored (unknown sizes and openings stay blank), with its supporting files")
async def export_card(aid: str, user=Depends(editor)):
    c = await db.asset_cards.find_one({"id": aid}, {"_id": 0})
    if not c:
        raise AppError(404, "No such card")
    return c


@router.get("/cards", summary="Imported cards by status (draft / approved / rejected)")
async def cards(status: str = "draft", user=Depends(editor)):
    return {"cards": [x async for x in db.asset_cards.find({"status": status}, {"_id": 0}).sort("id", 1).limit(500)]}


class Review(BaseModel):
    decision: str


@router.post("/cards/{aid}/review", summary="Owner: approve (joins the library) or reject a draft card; nothing is placed")
async def review(aid: str, b: Review, user=Depends(owner_only("Only the Owner approves or rejects asset cards"))):
    st = {"approve": "approved", "reject": "rejected", "draft": "draft"}.get(b.decision)
    if not st:
        raise AppError(400, "Choose Approve or Reject", fields=["decision"])
    r = await db.asset_cards.update_one({"id": aid}, {"$set": {"status": st, "reviewed_at": now_iso(), "reviewed_by": user["name"]}})
    if not r.matched_count:
        raise AppError(404, "No such card")
    return {"id": aid, "status": st}


async def shared_reach(gid):
    """A1.13: flats a choice reaches — this room-size group plus every same-kind group within ±4″ (FM2 sharing, fm2.share_choice)."""
    g0 = await db.fit_rooms.find_one({"id": gid}, {"_id": 0, "kind": 1, "a_in": 1, "b_in": 1}) or {}
    ids = [gid] + ([g["id"] async for g in db.fit_rooms.find({"id": {"$ne": gid}, "kind": g0["kind"], "cells": {"$ne": None},
                                                                "a_in": {"$gte": g0["a_in"] - FIT.LIKE, "$lte": g0["a_in"] + FIT.LIKE},
                                                                "b_in": {"$gte": g0["b_in"] - FIT.LIKE, "$lte": g0["b_in"] + FIT.LIKE}}, {"_id": 0, "id": 1})] if g0 else [])
    lids = await db.layouts.distinct("id", {"id": {"$in": await db.fit_layouts.distinct("layout_id", {"rooms.group_id": {"$in": ids}})}, "archived": {"$ne": True}})
    return await db.units.count_documents({"layout_id": {"$in": lids}, "archived": {"$ne": True}})


@router.get("/suggest/{flat_id}", summary="Approved assets for each room of a flat, ranked by the fit engine (exact → ±4″ → ±12% → sketch), with size and spacing lines")
async def suggest(flat_id: str, user=Depends(editor)):
    u = await db.units.find_one({"id": flat_id}, {"_id": 0, "layout_id": 1, "name": 1})
    if not u:
        raise AppError(404, "Flat not found")
    if not u.get("layout_id") or not await db.fit_layouts.find_one({"layout_id": u["layout_id"]}, {"_id": 1}):
        return {"flat": u.get("name"), "rooms": [], "note": "Room sizes are not set for this flat type yet"}
    view = await FIT.fit_rooms_view(await FIT.fit_of(u["layout_id"]), layout_id=u["layout_id"], meeting=True)
    rooms = []
    for r in view:
        reach = await shared_reach(r["group_id"])
        cats = []
        for c in r["categories"]:
            opts = [{"option_id": o["id"], "level": o["level"], "type": o.get("type"), "tier": o.get("tier") or o.get("label") or ("Exact fit" if o.get("picture") else "To-scale sketch"),
                     "picture": o.get("picture"), "size_line": (o.get("spec") or "").split(" · ")[0], "spacing_line": o.get("caption") or "", "sketch": o.get("sketch")} for o in c["options"]]
            cats.append({"category": c["label"], "options": opts})
        rooms.append({"room_id": r["room_id"], "name": r["name"], "size": r["size"], "categories": cats, "shared_flats": reach})
    return {"flat": u.get("name"), "layout_id": u["layout_id"], "rooms": rooms}


HANDOFF = ["exp4/reply_005.md", "asset1/vv_option_types.json", "asset1/vv_clearance_rules.json", "asset1/asset_card.schema.json",
           "asset1/measure_sheet.schema.json", "asset1/schema_diff.md", "asset1/sample_room_master.json"]
PRODUCT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory", "product")


def handoff_zip():
    buf, sums = io.BytesIO(), []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in HANDOFF:
            data = open(os.path.join(PRODUCT, rel), "rb").read()
            z.writestr(os.path.basename(rel), data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {os.path.basename(rel)}")
        z.writestr("SHA256SUMS", "\n".join(sums) + "\n")
    return buf.getvalue()


@router.get("/handoff.zip", summary="H1: Owner-only Experience-team handoff bundle (reply, vocabulary, clearance, schemas, schema diff, sample room) + SHA256SUMS")
async def handoff(user=Depends(owner_only("Only the Owner can download the handoff bundle"))):
    return Response(handoff_zip(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="vv-experience-handoff.zip"', "Cache-Control": "no-store"})
