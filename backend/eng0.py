"""ENG0 — Fit & Render engine proof on ONE real 3BHK flat type (Owner only). Isolated: own collections (eng0_cards, eng0_pictures, eng0_runs),
storage under eng0/; nothing here is read by the meeting, TV, designs, looks, PDFs or public pages (REQ-796/797)."""
import asyncio
import io
import json
import os
import subprocess
import tempfile
import time
import uuid
import zipfile
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

import eng0_ai as AI
import eng0_fit as F
import paid_ai
from core import AppError, db, now_iso
from routes_studio import roles_only
from storage import get_object, put_object

router = APIRouter(prefix="/api/eng0", tags=["ENG0 fit & render proof (Owner)"])
owner = roles_only(["Owner"], "Only the owner can open this page.")
FLAT_CODE = "OWNER-3BHK"
CHOICE = ("The Owner's own 3BHK plan (\"Iska banao\", Dec 14) — created in preview as the demo project \"VV Proof — Owner plan Dec 14\" → flat type OWNER-3BHK → flat P-101. "
          "Sizes, doors, windows and openings are read from the plan image and stored with ENG0; anything unclear is printed on that room's sketches. Toilets and the balcony are out of scope.")
BAND = "SML"
OK_EXT = (".png", ".jpg", ".jpeg", ".webp", ".zip", ".pdf")
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
CURATION_PY = os.path.join(os.environ.get("VV_CURATION_VENV") or "/root/vv-curation-venv", "bin", "python")
_cache = {}


async def flat():
    from eng0_owner_plan import ROOMS
    lay = await db.layouts.find_one({"code": FLAT_CODE, "site_id": (await db.sites.find_one({"name": "VV Proof — Owner plan Dec 14"}, {"id": 1}) or {}).get("id")}, {"_id": 0})
    if not lay:
        raise AppError(404, "The Owner-plan proof flat type is not created yet")
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
    if not _cache:
        await db.eng0_plan.update_one({"id": "owner-3bhk"}, {"$set": {"id": "owner-3bhk", "layout_id": lay["id"], "image": "memory/product/eng0/owner_plan_3bhk.jpg",
                                                                     "rooms": [{**r, "voids": [list(v) for v in r["voids"]]} for r in ROOMS]}}, upsert=True)
    return lay, lr, [dict(r) for r in ROOMS]


async def cells():
    lay, lr, rooms = await flat()
    k = (lay["id"], lr["rev"])
    if k not in _cache:
        _cache.clear()
        _cache[k] = (lay, rooms, F.plan(rooms))
    return _cache[k]


def slot_of(cs, sid):
    for c in cs:
        for o in c["options"]:
            if o["id"] == sid:
                return c, o
    raise AppError(404, "No such slot")


def room_band(c):
    a = c["L"] * c["W"]
    return "S" if a <= 120 else "M" if a <= 182 else "L"


PRESENCE = {"Beds": "bed", "Sofa": "sofa", "False ceiling": "ceiling_feature"}
MIN_TYPE, MIN_PRESENT = 0.5, 0.65


def present(c, card):
    key = PRESENCE.get(c["category"]) or ("wardrobe" if c["kind"] == "bedroom" else "crockery" if c["kind"] == "dining" else "tv_unit" if c["kind"] == "living" else None)
    return 1.0 if not key else (card.get("presence") or {}).get(key, 0)


def type_ok(c, o, card):
    cat, t = c["category"], o["type"]
    if cat == "Beds":
        return card["bed_type"]["v"] == t, card["bed_type"]["p"]
    if cat == "False ceiling":
        return card["ceiling_type"]["v"] == t, card["ceiling_type"]["p"]
    if cat == "Sofa":
        want = {"3+2 set": "3-seater + 2 armchairs", "2-seater + 2 armchairs": "3-seater + 2 armchairs"}.get(t, t)
        return card["sofa_type"]["v"] == want, card["sofa_type"]["p"]
    if cat == "Kitchen":
        return card["kitchen_shape"]["v"] == t.replace(" with breakfast counter", ""), card["kitchen_shape"]["p"]
    v = card["storage_type"]["v"]
    if c["kind"] == "bedroom":
        return v == t, card["storage_type"]["p"]
    if c["kind"] == "dining":
        return v in ({"crockery unit", "sideboard"} if "crockery" in t or "sideboard" in t or "wall-hung" in t else {"sideboard", "crockery unit", "display showcase"}), card["storage_type"]["p"]
    if "crockery" in t:
        return v in ("crockery unit", "sideboard"), card["storage_type"]["p"]
    want = "display showcase" if "display" in t or "showcase" in t else "sideboard" if "credenza" in t else "TV wall unit"
    return v == want, card["storage_type"]["p"]


def db_fill(cs, cards, pics):
    """REQ-784/785: a slot is filled only by a picture whose card matches room, category type and level, with size band ≤ the room's."""
    out, used = {}, set()  # a picture fills at most one slot in the flat
    for c in cs:
        rb = room_band(c)
        rooms = {c["kind"]} | ({"ceiling"} if c["category"] == "False ceiling" else set())
        for o in c["options"]:
            best = None
            for cd in cards:
                if cd["id"] in used or cd["room"] not in rooms or o["level"] not in cd["levels"] or BAND.index(cd["size_band"]) > BAND.index(rb):
                    continue
                if float(cd.get("dated") or 0) >= 0.5:
                    continue
                ok, p = type_ok(c, o, cd)
                hard = c["category"] == "False ceiling" or (c["kind"] == "bedroom" and c["category"] == "Storage")  # weak for the local model (CTO review): strict bar
                mt, mp = (0.75, 0.9) if hard else (MIN_TYPE, MIN_PRESENT)
                if ok and p >= mt and present(c, cd) >= mp and (cd["room"] == c["kind"] or not hard) and (not best or p > best[1]):
                    best = (cd, p)
            if best:
                cd, p = best
                used.add(cd["id"])
                pic = pics.get(cd["id"], {})
                out[o["id"]] = {"picture_id": cd["id"], "src": (pic.get("display") or {}).get("src"), "asset_id": pic.get("asset_id"), "card": cd,
                                "reason": f"{cd['room']} picture · {o['type']} (model {p:.0%}, visible {present(c, cd):.0%}) · {F.LEVEL_LABEL[o['level']]} · size band {cd['size_band']} ({cd['size_band_ft']}) ≤ room {rb} · {cd['source']} · {cd['licence']}"}
    return out


def kit_prompt(c, o):
    lvl = F.LEVEL_LABEL[o["level"]]
    ops = "; ".join(f"{x.get('name', x['kind'])} on the {dict(N='top', S='bottom', E='right', W='left')[x['wall']]} wall" for x in c["room_def"].get("openings", []))
    return (f"Photoreal interior photo of an Indian apartment {c['room'].lower()}, exactly {F.ft(c['L'])} × {F.ft(c['W'])} (a compact room, not a big one). "
            f"{lvl} level. {o['spec']}. As on the plan: {ops}. Plain plastered walls, vitrified floor, "
            f"realistic switchboards, no people, no text. Eye-level camera standing at the room's door, 24 mm lens, true proportions. Use the attached top-view sketch for placement and sizes.")


async def sheet_data():
    lay, rooms, cs = await cells()
    cards = [x async for x in db.eng0_cards.find({}, {"_id": 0})]
    pics = {p["id"]: p async for p in db.pictures.find({"id": {"$in": [c["id"] for c in cards]}}, {"_id": 0, "id": 1, "display": 1, "asset_id": 1})}
    fill = db_fill(cs, cards, pics)
    made = {}
    async for p in db.eng0_pictures.find({"archived": {"$exists": False}}, {"_id": 0}).sort("created_at", 1):
        made.setdefault(p["slot_id"], []).append(p)
    out, kit = [], []
    for c in cs:
        slots = []
        for o in c["options"]:
            f = fill.get(o["id"])
            s = {k: o.get(k) for k in ("id", "n", "level", "type", "size", "spec", "stepped_from", "walkway_violations", "relaxed", "variant_of")}
            s.update(level_label=F.LEVEL_LABEL[o["level"]], fill=f, made=made.get(o["id"], []), kit=None if f else {"prompt": kit_prompt(c, o)})
            if not f:
                kit.append({"slot_id": o["id"], "room": c["room"], "category": c["category"], "prompt": s["kit"]["prompt"]})
            slots.append(s)
        rd = c["room_def"]
        out.append({k: c[k] for k in ("room_id", "room", "area_type", "kind", "L", "W", "category")} | {"size": f"{F.ft(c['L'])} × {F.ft(c['W'])}", "band": room_band(c), "slots": slots,
                    "openings": rd.get("openings", []), "unclear": rd.get("unclear")})
    try_list, seen = [], set()
    for k in kit:  # 10 prompts across rooms / categories
        if (k["room"], k["category"]) not in seen and len(try_list) < 10:
            seen.add((k["room"], k["category"]))
            try_list.append(k)
    for k in kit:
        if len(try_list) >= 10:
            break
        if k not in try_list:
            try_list.append(k)
    return lay, out, kit, try_list[:10], len(cards)


async def totals(out, n_cards):
    slots = [s for c in out for s in c["slots"]]
    filled = sum(1 for s in slots if s["fill"])
    ai = [p for s in slots for p in s["made"] if p["source"] == "ai"]
    per = {}
    for p in ai:
        k = f"{p['model']} · {p['method']}"
        r = per.setdefault(k, {"made": 0, "judged": 0, "passed": 0, "inr": 0.0})
        r["made"] += 1
        r["inr"] += p.get("cost_inr", 0)
        if (p.get("judge") or {}).get("scores"):
            r["judged"] += 1
            r["passed"] += bool(p["judge"]["pass"])
    for r in per.values():
        r["pass_pct"] = round(100 * r["passed"] / r["judged"]) if r["judged"] else None
    spent = await AI.spent()
    calls = await db.ai_calls.count_documents({"kind": {"$regex": "^eng0"}})
    judged = [p for p in ai if (p.get("judge") or {}).get("scores")]
    judge_inr = (sum(p["judge"].get("cost_inr", 0) for p in judged) / len(judged)) if judged else 0
    best = max(per.items(), key=lambda kv: ((kv[1]["pass_pct"] or 0), -kv[1]["inr"]), default=None)
    empty = len(slots) - filled
    proj = None
    if best and best[1]["passed"]:
        per_pic = best[1]["inr"] / best[1]["made"] + judge_inr
        proj = {"method": best[0], "empty_slots": empty, "inr_per_passing_picture": round(per_pic / (best[1]["passed"] / best[1]["judged"]), 1),
                "inr_per_flat_type": round(empty * per_pic / (best[1]["passed"] / best[1]["judged"]))}
    runs = [r async for r in db.eng0_runs.find({}, {"_id": 0}).sort("started_at", 1)]
    return {"slots": len(slots), "cells": len(out), "cells_with_10": sum(1 for c in out if len(c["slots"]) == 10), "db_filled": filled,
            "db_fill_pct": round(100 * filled / len(slots), 1) if slots else 0, "cards": n_cards, "ai_by_model_method": per, "ai_made": len(ai), "ai_passed": sum(1 for p in ai if (p.get("judge") or {}).get("pass")),
            "inr_spent": spent, "inr_cap": AI.CAP_INR, "paid_calls": calls, "projection": proj, "walkway_violations": sum(len(s["walkway_violations"]) for s in slots),
            "runs": [{k: r.get(k) for k in ("id", "state", "started_at", "finished_at", "seconds", "made", "errors", "stopped")} for r in runs],
            "switch_on": await paid_ai.is_on("eng0_proof")}


@router.get("/sheet", summary="Owner: the ENG0 proof sheet — rooms × categories × 10 fitted slots (fit spec, sketch, DB fill or render kit, AI / Owner pictures with judge scores) + totals")
async def sheet(user=Depends(owner)):
    lay, out, kit, try_list, n_cards = await sheet_data()
    return {"flat_type": {"key": lay["key"], "name": lay["name"], "id": lay["id"], "code": FLAT_CODE}, "choice": CHOICE, "assumption": "Doors / windows from the Owner's plan",
            "walkways": "2′ beside a bed · 2′6″ at its foot · 2′6″ in front of wardrobes and kitchen counters", "cells": out, "try_in_chatgpt": try_list,
            "empty_slots": len(kit), "totals": await totals(out, n_cards)}


@router.get("/sketch/{sid}.png", summary="Owner: to-scale top-view sketch of one option (walkways in blue, assumed door / window printed)")
async def sketch(sid: str, user=Depends(owner)):
    _, _, cs = await cells()
    c, o = slot_of(cs, sid)
    return Response(F.sketch_png(c, o), media_type="image/png", headers={"Cache-Control": "private, max-age=600"})


@router.get("/greybox/{sid}.png", summary="Owner: grey-box perspective render of one option (true-scale boxes); ?depth=1 for the depth map")
async def greybox(sid: str, depth: bool = False, user=Depends(owner)):
    _, _, cs = await cells()
    c, o = slot_of(cs, sid)
    return Response(F.greybox_png(c, o, depth=depth), media_type="image/png", headers={"Cache-Control": "private, max-age=600"})


@router.get("/pic/{pid}.jpg", summary="Owner: an ENG0 proof picture (AI or Owner upload) — never served to meeting / TV / public")
async def pic(pid: str, user=Depends(owner)):
    p = await db.eng0_pictures.find_one({"id": pid}, {"_id": 0, "path": 1})
    if not p:
        raise AppError(404, "No such proof picture")
    data, _ = await asyncio.to_thread(get_object, p["path"])
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


def local_card(jpg):
    with tempfile.NamedTemporaryFile(suffix=".jpg") as t:
        t.write(jpg)
        t.flush()
        r = subprocess.run([CURATION_PY, os.path.join(os.path.dirname(__file__), "curation_env", "eng0_cards.py"), "image", t.name], capture_output=True, text=True, timeout=300)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return {"error": "Picture models not installed on this server" if not os.path.isfile(CURATION_PY) else (r.stderr or "card failed")[-200:]}


async def save_pic(c, o, jpg, source, model, method, prompt=None, cost=0.0, judge=True):
    pid = uuid.uuid4().hex[:12]
    path = f"vv-interio/eng0/{source}/{pid}.jpg"
    await asyncio.to_thread(put_object, path, jpg, "image/jpeg")
    doc = {"id": pid, "slot_id": o["id"], "room": c["room"], "category": c["category"], "level": o["level"], "source": source, "model": model, "method": method,
           "prompt": prompt, "path": path, "cost_inr": round(cost, 2), "licence": "VV original" if source == "owner" else "VV original (AI)", "created_at": now_iso()}
    doc["card"] = await asyncio.to_thread(local_card, jpg)
    if judge:
        doc["judge"] = await run_judge(c, o, jpg)
    await db.eng0_pictures.insert_one(dict(doc))
    return doc


async def run_judge(c, o, jpg):
    if not await paid_ai.is_on("eng0_proof"):
        return {"pending": "Judge waits: the ENG0 proof switch is off (no AI call made)"}
    before = await AI.spent()
    try:
        j = await AI.judge(jpg, F.sketch_png(c, o), {"room": c["room"], "size": f"{F.ft(c['L'])} × {F.ft(c['W'])}", "category": c["category"], "level": F.LEVEL_LABEL[o["level"]], "spec": o["spec"]})
        j["cost_inr"] = round(await AI.spent() - before, 2)
        return j
    except AppError as e:
        return {"error": e.message}


def unpack(name, data):
    n = name.lower()
    if n.endswith(IMG_EXT):
        return [data]
    if n.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return [z.read(i) for i in z.namelist() if i.lower().endswith(IMG_EXT) and not i.startswith("__MACOSX")]
    if n.endswith(".pdf"):
        import fitz
        doc, out = fitz.open(stream=data, filetype="pdf"), []
        for page in doc:
            imgs = page.get_images(full=True)
            if imgs:
                out += [doc.extract_image(x[0])["image"] for x in imgs]
            else:
                out.append(page.get_pixmap(dpi=150).tobytes("png"))
        return out
    raise AppError(415, "Only PNG, JPG, WebP, a ZIP of them, or a PDF of them can be dropped here")


@router.post("/slots/{sid}/drop", summary="Owner: drop pictures into an empty slot (PNG / JPG / WebP / ZIP / PDF) → stored as VV originals, carded locally, judged")
async def drop(sid: str, files: List[UploadFile] = File(...), user=Depends(owner)):
    _, _, cs = await cells()
    c, o = slot_of(cs, sid)
    for f in files:
        if not f.filename.lower().endswith(OK_EXT):
            raise AppError(415, f"{f.filename}: only PNG, JPG, WebP, a ZIP of them, or a PDF of them can be dropped here")
    done = []
    for f in files:
        for b in unpack(f.filename, await f.read()):
            try:
                jpg = AI.jpeg(b, 1600, 88)
            except Exception:
                continue
            done.append(await save_pic(c, o, jpg, "owner", "Owner ChatGPT", f"dropped {f.filename}"))
    if not done:
        raise AppError(422, "No pictures found in the dropped file")
    return {"stored": len(done), "pictures": done}


class RunIn(BaseModel):
    slots: int = 12
    combos: Optional[List[str]] = None
    slot_ids: Optional[List[str]] = None


COMBOS = ["gemini:sketch", "gemini:greybox", "openai:sketch", "openai:greybox", "flux:depth"]


def pick_slots(out, n):
    empty = [(c, s) for c in out for s in c["slots"] if not s["fill"] and not [p for p in s["made"] if p["source"] == "ai"]]
    picked, seen = [], set()
    for c, s in empty:  # one per room × category first, small bedroom first
        k = (c["room"], c["category"])
        if k not in seen:
            seen.add(k)
            picked.append(s["id"])
    room = {s["id"]: c["room"] for c, s in empty}
    order = sorted(picked, key=lambda x: 0 if room[x] == "Kids bedroom" else 1)  # the small bedroom first
    rest = [s["id"] for c, s in empty if s["id"] not in order and c["room"] == "Kids bedroom"]
    return (order[:1] + rest[:2] + order[1:])[:n]


METHOD = {"sketch": "a · prompt + top-view sketch", "greybox": "b · grey-box render", "depth": "b · grey-box depth ControlNet",
          "greybox2": "c · labelled grey-box + wall-by-wall layout"}
LABEL_NOTE = (" The grey boxes in the reference image are placeholders labelled in red: replace each one with real furniture of that type at the same size and position, "
              "keep the same camera, walls, door and window, and remove every label.")


async def run_proof(rid, n, combos, slot_ids=None):
    t0 = time.time()
    made, errors, stopped = 0, [], None
    try:
        _, out, _, _, _ = await sheet_data()
        _, _, cs = await cells()
        ids = slot_ids or pick_slots(out, n)
        pairs = [slot_of(cs, i) for i in ids]
        v2 = any(x.endswith("greybox2") for x in combos)
        prompts, pmodel = await AI.write_prompts([{"room": c["room"], "size": f"{F.ft(c['L'])} × {F.ft(c['W'])}", "category": c["category"], "level": F.LEVEL_LABEL[o["level"]], "spec": o["spec"],
                                                   **({"view": F.view_text(c, o)} if v2 else {})} for c, o in pairs])
        for (c, o), prompt in zip(pairs, prompts):
            refs = {"sketch": F.sketch_png(c, o), "greybox": F.greybox_png(c, o), "depth": F.greybox_png(c, o, depth=True), "greybox2": F.greybox_png(c, o, labels=True)}
            for combo in combos:
                model, method = combo.split(":")
                try:
                    before = await AI.spent()
                    fn = {"gemini": AI.gen_gemini, "openai": AI.gen_openai, "flux": AI.gen_flux}[model]
                    p2 = prompt + (" " + F.view_text(c, o) + LABEL_NOTE if method == "greybox2" else "")
                    img, mname = await fn(p2, refs[method])
                    cost = await AI.spent() - before
                    await save_pic(c, o, AI.jpeg(img, 1600, 88), "ai", mname, METHOD[method], p2, cost)
                    made += 1
                except AppError as e:
                    if e.status in (402, 423):
                        stopped = e.message
                        raise
                    errors.append(f"{combo} {o['id']}: {e.message}"[:200])
                except Exception as e:
                    errors.append(f"{combo} {o['id']}: {e}"[:200])
                await db.eng0_runs.update_one({"id": rid}, {"$set": {"made": made, "errors": errors[-30:], "seconds": round(time.time() - t0)}})
        state = "done"
    except AppError as e:
        state, stopped = "stopped", stopped or e.message
    except Exception as e:
        state = "failed"
        errors.append(str(e)[:300])
    await db.eng0_runs.update_one({"id": rid}, {"$set": {"state": state, "made": made, "errors": errors[-30:], "stopped": stopped, "finished_at": now_iso(), "seconds": round(time.time() - t0)}})


_tasks = set()


@router.post("/run", summary="Owner: generate the automatic sample (Way 2) for N empty slots × model/method combos, judge every picture (needs the ENG0 proof switch; ₹1,500 hard stop)")
async def run(b: RunIn, user=Depends(owner)):
    await paid_ai.require("eng0_proof")
    if not _tasks:  # a run cut short by a server restart
        await db.eng0_runs.update_many({"state": "running"}, {"$set": {"state": "interrupted", "finished_at": now_iso()}})
    if await db.eng0_runs.find_one({"state": "running"}):
        raise AppError(409, "A proof run is already running")
    rid = uuid.uuid4().hex[:10]
    await db.eng0_runs.insert_one({"id": rid, "state": "running", "slots": b.slots, "combos": b.combos or COMBOS, "started_at": now_iso(), "by": user["name"], "made": 0, "errors": []})
    t = asyncio.create_task(run_proof(rid, b.slots, b.combos or COMBOS, b.slot_ids))
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)
    return {"id": rid, "state": "running"}


@router.post("/pictures/{pid}/judge", summary="Owner: (re)run the judge on one proof picture")
async def rejudge(pid: str, user=Depends(owner)):
    p = await db.eng0_pictures.find_one({"id": pid}, {"_id": 0})
    if not p:
        raise AppError(404, "No such proof picture")
    _, _, cs = await cells()
    c, o = slot_of(cs, p["slot_id"])
    data, _ = await asyncio.to_thread(get_object, p["path"])
    j = await run_judge(c, o, data)
    await db.eng0_pictures.update_one({"id": pid}, {"$set": {"judge": j}})
    return j
