"""FM2b — minimum alternatives guarantee: progress to the minimums, auto-fill generation (Universal Key, monthly cap, exactly-once job lock),
Regenerate image, Generate missing, spend page, Render session (way A)."""
import asyncio
import io
import logging
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

import eng0_ai as AI
import eng0_fit as F
import fit as FIT
from core import AppError, db, now_iso
from routes_studio import editor, roles_only

router = APIRouter(prefix="/api/fm2b", tags=["FM2b minimum alternatives"])
pub = APIRouter(prefix="/api/fm2b", tags=["FM2b minimum alternatives"])
owner = roles_only(["Owner"], "Only the owner can change picture auto-fill, the model or the cap")
log = logging.getLogger("vv.fm2b")
MODELS = {"universal:gpt-image-2": "Universal Key · gpt-image-2", "own:gpt-image-2.6": "Own OpenAI key · gpt-image-2.6"}
JUDGE = ["claude-opus-5-5"]
IMG_INR = AI.IMG_USD["openai"] * AI.USD_INR
TRIES = 3  # first try + at most 2 retries (REQ-937)
LEASE = timedelta(minutes=15)
WORKER = uuid.uuid4().hex[:8]
WORKERS = 4  # parallel picture jobs per server (each claim is atomic)
BUDGET_MSG = "Monthly picture budget reached"
_task = {}


def env():
    u = os.environ.get("APP_URL") or ""
    return "production" if u and "preview" not in u else "preview"


async def settings():
    s = await db.fm2b_settings.find_one({"id": "main"}, {"_id": 0}) or {}
    cap = s.get(f"cap_{env()}") or (10000.0 if env() == "production" else 1500.0)
    model = s.get("model") or "universal:gpt-image-2"
    if model.startswith("own:") and not os.environ.get("OPENAI_API_KEY"):
        model = "universal:gpt-image-2"
    return {"auto_fill": bool(s.get("auto_fill")), "model": model, "models": MODELS, "own_key": bool(os.environ.get("OPENAI_API_KEY")), "env": env(), "cap_inr": float(cap),
            "budget_hit": s.get("budget_hit")}


def month_start():
    return datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


async def month_spend():
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^fm2b"}, "at": {"$gte": month_start()}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


OFF_MSG = "Auto-fill pictures is off — the Owner can switch it on on the Spend page"


async def guard(est):
    s = await settings()
    if not s["auto_fill"]:  # the Owner switch gates every paid call, also mid-job
        raise AppError(423, OFF_MSG)
    if await month_spend() + est > s["cap_inr"]:
        await db.fm2b_settings.update_one({"id": "main"}, {"$set": {"id": "main", "budget_hit": now_iso()}}, upsert=True)
        raise AppError(402, BUDGET_MSG)


# ---------- one option ----------
async def option_cell(oid):
    cells = await FIT.group_cells(FIT.group_of_option(oid))
    return FIT.find_option(cells, oid)


FURNISH = {"False ceiling": "Camera tilted slightly up so the whole ceiling design is the subject; the room is furnished as a normal {room} so it clearly reads as one",
           "Pooja": "Show the {room} furnished as usual around it so it clearly reads as a {room}; the pooja unit is the subject, sharp and well lit",
           "Study": "Show the bed and the {room} around the desk so it clearly reads as a {room}; the desk is the subject",
           "Dining": "The dining table and chairs are the subject; show the rest of the {room} so it clearly reads as one",
           "Crockery / bar": "The crockery / bar unit is the subject, with the dining table in front; show the rest of the {room} so it clearly reads as one"}


def ctx_of(c, o):
    lab = F.label(c["kind"], c["category"])
    extra = FURNISH.get(lab) or FURNISH.get(c["category"])
    return {"room": c["room"], "size": f"{F.ft(c['L'])} × {F.ft(c['W'])}", "category": lab, "level": F.LEVEL_LABEL[o["level"]],
            "spec": o["spec"] + (f" · {extra.format(room=c['room'].lower())}" if extra else ""), "view": F.view_text(c, o)}


def _own_edit(model, prompt, ref):
    import base64
    import litellm
    r = litellm.image_edit(model=f"openai/{model}", image=io.BytesIO(ref), prompt=prompt, api_key=os.environ["OPENAI_API_KEY"], size="1536x1024", quality="medium")
    return base64.b64decode(r.data[0].b64_json)


async def make_image(prompt, ref, model_key, job):
    from PIL import Image
    own = model_key.startswith("own:")
    model = model_key.split(":", 1)[1]
    await guard(IMG_INR)
    png = io.BytesIO()
    Image.open(io.BytesIO(ref)).convert("RGB").save(png, "PNG")
    t = time.time()
    try:
        out = await asyncio.to_thread(_own_edit if own else AI._openai_edit, model, prompt + " Keep the exact layout, furniture positions and proportions of the reference; make it photoreal.",
                                      png.getvalue())
    except Exception as e:
        await AI.log(f"fm2b_image:{job}", model, False, 0, int(1000 * (time.time() - t)), str(e))
        raise
    await AI.log(f"fm2b_image:{job}", model, True, 0 if own else IMG_INR, int(1000 * (time.time() - t)), "own OpenAI key (billed by OpenAI)" if own else "")
    return out, model


async def generate(j):
    """Prompt (ENG0 best method: labelled grey-box + wall-by-wall) → gpt-image-2 → Claude Opus 5.5 judge; keep passes, ≤2 retries."""
    c, o = await option_cell(j["oid"])
    ctx = ctx_of(c, o)
    s = await settings()
    kw = {"guard_fn": guard, "models": JUDGE}
    tries = []
    prompts, _ = await AI.write_prompts([ctx], kind=f"fm2b_prompt:{j['id']}", **kw)  # one prompt; each retry is a fresh render of it
    prompt = f"{prompts[0]} {ctx['view']} {LABEL_NOTE}"
    for n in range(TRIES):
        img, model = await make_image(prompt, F.greybox_png(c, o, labels=True), s["model"], j["id"])
        jpg = AI.jpeg(img, 1600, 88)
        verdict = await AI.judge(jpg, F.sketch_png(c, o), ctx, kind=f"fm2b_judge:{j['id']}", **kw)
        pid = await store(c, o, jpg, model, prompt, verdict, j, n + 1)
        tries.append({"picture_id": pid, "pass": bool(verdict.get("pass")), "mean": verdict.get("mean")})
        await db.fm2b_jobs.update_one({"id": j["id"]}, {"$set": {"tries": tries}})
        if verdict.get("pass"):
            return pid, tries
    return None, tries


LABEL_NOTE = ("The grey boxes in the reference image are placeholders labelled in red: replace each one with real furniture of that type at the same size and position, "
              "keep the same camera, walls, door and window, and remove every label.")


async def store(c, o, jpg, model, prompt, verdict, j, attempt):
    from storage import put_object
    pid = uuid.uuid4().hex[:12]
    path = f"vv-interio/eng0/ai/{pid}.jpg"
    await asyncio.to_thread(put_object, path, jpg, "image/jpeg")
    rd = c["room_def"]
    await db.eng0_pictures.insert_one({
        "id": pid, "slot_id": o["id"], "room": c["room"], "category": c["category"], "level": o["level"], "source": "ai", "model": model, "method": "c · labelled grey-box + wall-by-wall layout",
        "prompt": prompt, "path": path, "cost_inr": 0.0, "licence": "VV original (AI)", "created_at": now_iso(), "judge": verdict, "fm2b": True, "job_id": j["id"], "attempt": attempt,
        "layout_id": j.get("layout_id"), "room_kind": c["kind"], "room_area": rd["L"] * rd["W"],
        "tags": {"room": c["room"], "room_kind": c["kind"], "size": f"{F.ft(rd['L'])} × {F.ft(rd['W'])}", "category": F.label(c["kind"], c["category"]), "type": FIT.base_type(o),
                 "level": o["level"], "from": "own prompt (no local models)"}})
    return pid


async def run_job(j):
    try:
        pid, tries = await generate(j)
        if pid and j.get("reason") == "regenerate":  # REQ-947: on the option at once; the old picture stays in its history
            import fm2
            cur = await db.fit_cur.find_one({"oid": j["oid"]}, {"_id": 0, "pic": 1}) or {}
            await fm2.history(j["oid"], "picture", cur.get("pic"), {"kind": "vv", "id": pid}, {"name": j.get("by") or "Auto-fill"})
            await db.fit_cur.update_one({"oid": j["oid"]}, {"$set": {"id": f"cur-{j['oid']}", "oid": j["oid"], "group_id": FIT.group_of_option(j["oid"]), "pic": {"kind": "vv", "id": pid},
                                                                    "shared_from": None, "at": now_iso(), "by": j.get("by") or "Auto-fill"}}, upsert=True)
        state = "passed" if pid else "failed"
        msg = None if pid else f"No picture passed the judge in {len(tries)} tries — the option keeps its sketch"
    except AppError as e:
        state, msg = ("stopped", e.message) if e.status in (402, 423) else ("failed", e.message)
        if e.status in (402, 423):
            await db.fm2b_jobs.update_many({"status": "queued"}, {"$set": {"status": "stopped", "message": BUDGET_MSG, "active": False}})
    except Exception as e:  # noqa: BLE001 — a failed option never stops the queue
        state, msg = "failed", str(e)[:300]
    spent = await db.ai_calls.aggregate([{"$match": {"kind": {"$regex": f":{j['id']}$"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    await db.fm2b_jobs.update_one({"id": j["id"]}, {"$set": {"status": state, "message": msg, "active": False, "finished_at": now_iso(), "cost_inr": round(spent[0]["inr"], 2) if spent else 0.0}})


async def claim():
    now = datetime.now(timezone.utc)
    return await db.fm2b_jobs.find_one_and_update(
        {"$or": [{"status": "queued"}, {"status": "running", "lease_until": {"$lt": now.isoformat()}}]},
        {"$set": {"status": "running", "worker": WORKER, "lease_until": (now + LEASE).isoformat(), "started_at": now.isoformat()}, "$inc": {"claims": 1}},
        sort=[("prio", 1), ("created_at", 1)], projection={"_id": 0}, return_document=True)


async def worker():
    while True:
        try:
            j = (await settings())["auto_fill"] and await claim()  # switch OFF → nothing is claimed, nothing can start
            if not j:
                await asyncio.sleep(4)
                continue
            await run_job(j)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("fm2b worker")
            await asyncio.sleep(5)


async def start_worker():
    """Boot step: one queue worker per server; the atomic claim + lease makes every job run exactly once with 2 servers (REQ-940)."""
    await db.fm2b_jobs.create_index("oid", unique=True, partialFilterExpression={"active": True}, name="one_active_job_per_option")
    await db.fm2b_jobs.create_index([("status", 1), ("prio", 1), ("created_at", 1)], name="queue_order")
    for i in range(WORKERS):
        if not _task.get(i) or _task[i].done():
            _task[i] = asyncio.create_task(worker())
    return f"{WORKERS} workers started"


async def enqueue(oid, layout_id, reason, by, prio):
    from pymongo.errors import DuplicateKeyError
    try:
        jid = uuid.uuid4().hex[:12]
        await db.fm2b_jobs.insert_one({"id": jid, "oid": oid, "layout_id": layout_id, "reason": reason, "by": by, "prio": prio, "status": "queued", "active": True, "created_at": now_iso()})
        return jid
    except DuplicateKeyError:
        return None


async def empty_options(lid):
    d = await FIT.fit_of(lid)
    rooms = await FIT.fit_rooms_view(d, layout_id=lid)
    pending = {p["slot_id"] async for p in db.eng0_pictures.find({"archived": {"$exists": False}, "judge.pending": {"$exists": True}}, {"_id": 0, "slot_id": 1})}
    out = []
    for r in rooms:
        for c in r["categories"]:
            for i, o in enumerate(x for x in c["options"] if not x["picture"] and not x.get("hidden") and x["id"] not in pending):
                out.append((i, r, c, o))
    return out


async def queue_missing(lid, reason, by):
    s = await settings()
    if not s["auto_fill"]:
        raise AppError(423, OFF_MSG)
    if s["budget_hit"] and (s["budget_hit"] >= month_start()) and await month_spend() >= s["cap_inr"] - IMG_INR:
        raise AppError(402, BUDGET_MSG)
    n = 0
    for i, r, c, o in await empty_options(lid):
        n += bool(await enqueue(o["id"], lid, reason, by, 10 + i))  # one per room × category first
    return n


async def on_layout_built(layout_id):
    """REQ-936: a new / changed flat type queues its empty options (only with the Owner switch on)."""
    if (await settings())["auto_fill"]:
        try:
            await queue_missing(layout_id, "auto", "Auto-fill")
        except AppError:
            pass


# ---------- API ----------
class SettingsIn(BaseModel):
    auto_fill: Optional[bool] = None
    model: Optional[str] = None
    cap_inr: Optional[float] = None


@router.get("/settings", summary="Auto-fill switch, picture model, this server's monthly cap")
async def get_settings(user=Depends(editor)):
    return {**(await settings()), "spent_inr": await month_spend()}


@router.put("/settings", summary="Owner: Auto-fill pictures switch, model, monthly cap (production cap ≤ ₹10,000)")
async def put_settings(b: SettingsIn, user=Depends(owner)):
    upd = {}
    if b.auto_fill is not None:
        upd["auto_fill"] = b.auto_fill
    if b.model is not None:
        if b.model not in MODELS:
            raise AppError(400, "Unknown model")
        if b.model.startswith("own:") and not os.environ.get("OPENAI_API_KEY"):
            raise AppError(409, "Save your OpenAI key (OPENAI_API_KEY) first")
        upd["model"] = b.model
    if b.cap_inr is not None:
        if b.cap_inr < 0 or b.cap_inr > 10000:
            raise AppError(400, "The cap is ₹0 – ₹10,000 a month")
        upd[f"cap_{env()}"] = b.cap_inr
        upd["budget_hit"] = None
    await db.fm2b_settings.update_one({"id": "main"}, {"$set": {"id": "main", **upd}}, upsert=True)
    if upd.get("cap_inr") is not None or "budget_hit" in upd:
        await db.fm2b_jobs.update_many({"status": "stopped", "message": BUDGET_MSG}, {"$set": {"status": "expired"}})
    return {**(await settings()), "spent_inr": await month_spend()}


@router.post("/options/{oid}/regenerate", summary="Regenerate image: make → judge → place on the option (old picture stays in history)")
async def regenerate(oid: str, layout_id: Optional[str] = None, user=Depends(editor)):
    await option_cell(oid)
    s = await settings()
    if not s["auto_fill"]:
        raise AppError(423, OFF_MSG)
    if await month_spend() + IMG_INR > s["cap_inr"]:
        raise AppError(402, BUDGET_MSG)
    jid = await enqueue(oid, layout_id, "regenerate", user["name"], 0)
    if not jid:
        raise AppError(409, "A picture is already being made for this option")
    return {"job": jid, "message": "Making a new picture — it appears on the option when the judge passes it (about a minute)"}


@router.post("/layouts/{lid}/generate-missing", summary="Generate missing: queue every empty option up to the minimums, within the monthly cap")
async def generate_missing(lid: str, user=Depends(editor)):
    n = await queue_missing(lid, "missing", user["name"])
    return {"queued": n, "message": f"{n} empty option(s) queued" if n else "Nothing to queue — every option has a picture or is already queued"}


@router.get("/jobs", summary="Picture jobs (latest first)")
async def jobs(layout_id: Optional[str] = None, oid: Optional[str] = None, user=Depends(editor)):
    q = {k: v for k, v in {"layout_id": layout_id, "oid": oid}.items() if v}
    rows = [x async for x in db.fm2b_jobs.find(q, {"_id": 0}).sort("created_at", -1).limit(200)]
    by = {}
    for x in rows:
        by[x["status"]] = by.get(x["status"], 0) + 1
    return {"jobs": rows, "counts": by}


@router.get("/spend", summary="Owner spend page: this month's ₹, pictures made / passed, ₹ per passing picture, per flat type")
async def spend(user=Depends(editor)):
    s = await settings()
    jobs_ = [x async for x in db.fm2b_jobs.find({"created_at": {"$gte": month_start()}}, {"_id": 0, "layout_id": 1, "tries": 1, "status": 1, "cost_inr": 1, "oid": 1})]
    names = {x["id"]: x.get("code") or x.get("key") async for x in db.layouts.find({"id": {"$in": list({j.get("layout_id") for j in jobs_ if j.get("layout_id")})}}, {"_id": 0, "id": 1, "code": 1, "key": 1})}
    per = {}
    for j in jobs_:
        k = names.get(j.get("layout_id"), "Regenerate (single options)")
        p = per.setdefault(k, {"flat_type": k, "inr": 0.0, "made": 0, "passed": 0, "jobs": 0})
        p["inr"] += j.get("cost_inr") or 0
        p["made"] += len(j.get("tries") or [])
        p["passed"] += sum(1 for t in j.get("tries") or [] if t["pass"])
        p["jobs"] += 1
    made, passed = sum(p["made"] for p in per.values()), sum(p["passed"] for p in per.values())
    spent = await month_spend()
    for p in per.values():
        p["inr"] = round(p["inr"], 2)
        p["per_pass"] = round(p["inr"] / p["passed"], 2) if p["passed"] else None
    return {**s, "month": month_start()[:7], "spent_inr": spent, "made": made, "passed": passed, "pass_rate": round(100 * passed / made, 1) if made else None,
            "per_pass_inr": round(spent / passed, 2) if passed else None, "flat_types": sorted(per.values(), key=lambda x: -x["inr"]),
            "message": BUDGET_MSG if spent >= s["cap_inr"] - IMG_INR else None}


@router.get("/progress", summary="Progress to the minimums per flat type (library + /studio/fit)")
async def progress(layout_id: str, user=Depends(editor)):
    d = await FIT.fit_of(layout_id)
    rooms = await FIT.fit_rooms_view(d, layout_id=layout_id)
    cells = [{"room": r["name"], "category": c["label"], "count": c["count"], "minimum": c["minimum"], "pictures": c["pictures"], "why": c["why"]} for r in rooms for c in r["categories"]]
    return {"cells": cells, "below": sum(1 for c in cells if c["count"] < c["minimum"]), "explained": sum(1 for c in cells if c["why"])}


@router.get("/session/{lid}", summary="Render session (way A): the next empty option with its prompt, sketch and grey-box")
async def session(lid: str, after: Optional[str] = None, user=Depends(editor)):
    import eng0
    rows = await empty_options(lid)
    ids = [o["id"] for _, _, _, o in rows]
    if after in ids:
        rows = rows[ids.index(after) + 1:] + rows[:ids.index(after)]
    rows = [x for x in rows if x[3]["id"] != after]
    if not rows:
        return {"done": True, "left": 0}
    _, r, c, o = rows[0]
    cc, oo = await option_cell(o["id"])
    return {"done": False, "left": len(rows), "option": {"id": o["id"], "room": r["name"], "size": r["size"], "category": c["label"], "level": o["level_label"], "caption": o["caption"],
                                                          "prompt": eng0.kit_prompt({**cc, "room": r["name"], "L": cc["room_def"]["L"], "W": cc["room_def"]["W"]}, oo),
                                                          "sketch": o["sketch"], "greybox": f"/api/fm2b/greybox/{o['id']}.png"}}


@pub.get("/greybox/{oid}.png", summary="Labelled grey-box reference for one option (no prices, no family data — like the sketch)")
async def greybox(oid: str):
    c, o = await option_cell(oid)
    return Response(await asyncio.to_thread(F.greybox_png, c, o, (1024, 768), False, True), media_type="image/png")
