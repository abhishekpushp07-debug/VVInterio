"""ENG0 paid calls — every one behind the Owner switch "eng0_proof", logged to ai_calls with a ₹ estimate, hard stop at ₹1,500 (REQ-790/791)."""
import asyncio
import base64
import io
import json
import os
import re
import time
import uuid

import requests
from dotenv import load_dotenv
from PIL import Image

import paid_ai
from core import AppError, db, now_iso

load_dotenv()
CAP_INR, USD_INR = 1500.0, 88.0
GEMINI_IMG = "gemini-3.1-flash-image-preview"
JUDGES = ["claude-fable-5-2", "claude-opus-5-5"]
PRICE = {"claude-fable-5-2": (15.0, 75.0), "claude-opus-5-5": (5.0, 25.0)}  # USD per 1M tokens in / out (estimate)
IMG_USD = {"gemini": 0.07, "openai": 0.06, "flux": 0.06}
FAL = "fal-ai/flux-general"
_state = {"judge": None}


async def spent():
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^eng0"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


IMG_CAP = 100


async def guard(next_inr, image=False):
    await paid_ai.require("eng0_proof")
    if image and await db.ai_calls.count_documents({"kind": "eng0_image", "cost_inr": {"$gt": 0}}) >= IMG_CAP:
        raise AppError(402, f"ENG0 hard stop: the {IMG_CAP}-image cap is reached — no call made")
    s = await spent()
    if s + next_inr > CAP_INR:
        raise AppError(402, f"ENG0 hard stop: ₹{s:.0f} spent, next call would pass the ₹{CAP_INR:.0f} cap — no call made")


async def log(kind, model, ok, inr, ms, detail=""):
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": kind, "model": model, "ok": ok, "cost_inr": round(inr, 3), "ms": ms, "detail": detail[:300], "at": now_iso()})


def jpeg(b, side=1024, q=85):
    im = Image.open(io.BytesIO(b)).convert("RGB")
    im.thumbnail((side, side))
    o = io.BytesIO()
    im.save(o, "JPEG", quality=q)
    return o.getvalue()


def b64(b):
    return base64.b64encode(b).decode()


# ---------- text / vision (judge + prompt writer) ----------
async def claude(system, text, images=(), max_tokens=900, kind="eng0_text", guard_fn=None, models=None):
    """guard_fn / models: FM2b passes its own monthly-cap guard and Claude Opus 5.5 only."""
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    order = models or ([_state["judge"]] if _state["judge"] else JUDGES)
    last = None
    for model in order:
        pin, pout = PRICE[model]
        est = ((len(system) + len(text)) / 4 + 1200 * len(images)) * pin / 1e6 * USD_INR + max_tokens * pout / 1e6 * USD_INR
        await (guard_fn or guard)(est)
        t = time.time()
        try:
            chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message=system).with_model("anthropic", model).with_params(max_tokens=max_tokens)
            out = await chat.send_message(UserMessage(text=text, file_contents=[ImageContent(b64(jpeg(i, 1024, 80))) for i in images]))
        except Exception as e:  # model not on the key → next judge model (a failed call is logged at ₹0)
            last = e
            await log(kind, model, False, 0, int(1000 * (time.time() - t)), str(e))
            if "not" in str(e).lower() or "invalid" in str(e).lower() or "404" in str(e) or "400" in str(e):
                continue
            raise
        if not out:  # empty answer (token limit) — still billed: log the estimate and fail
            await log(kind, model, False, est, int(1000 * (time.time() - t)), "empty answer")
            raise AppError(502, f"{model} returned an empty answer")
        inr = ((len(system) + len(text)) / 4 + 1200 * len(images)) * pin / 1e6 * USD_INR + (len(out) / 4) * pout / 1e6 * USD_INR
        await log(kind, model, True, inr, int(1000 * (time.time() - t)))
        if not models:
            _state["judge"] = model
        return out, model
    raise AppError(502, f"No judge model available: {last}")


def parse_json(s):
    m = re.search(r"[\[{].*[\]}]", s, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


RUBRIC = ["right_room", "furniture_matches", "right_size", "level_match", "india_fit", "no_ai_flaws"]
JUDGE_SYS = ("You are a strict senior interior designer judging a room picture for an Indian apartment interior studio. "
             "Score 0-10 each: right_room (it is the stated room), furniture_matches (furniture, type and placement match the fit spec and the top-view sketch), "
             "right_size (the room looks the stated size, not bigger), level_match (Minimal / Modern / Luxe finish level), india_fit (plausible in an Indian city apartment), "
             "no_ai_flaws (10 = no warped lines, melted objects, impossible geometry, extra legs, gibberish text). Reply JSON only: "
             '{"scores":{...6 keys...},"reasons":["short reason", ...]}')


async def judge(pic, sketch, ctx, **kw):
    txt = f"Room: {ctx['room']} {ctx['size']}. Category: {ctx['category']}. Level: {ctx['level']}. Fit spec: {ctx['spec']}. Image 1 = the picture to judge; image 2 = the top-view sketch to scale."
    if ctx.get("view"):  # FM2b: how the sketch's walls map to the camera at the doorway, so placement is checked on the right walls
        txt += f" Camera at the doorway; {ctx['view']}. Judge the subject category; other furniture only needs to be plausible and not contradict the sketch."
    out, model = await claude(JUDGE_SYS, txt, [pic, sketch], 1200, kw.pop("kind", "eng0_judge"), **kw)
    j = parse_json(out)
    if not isinstance(j, dict) or not j.get("scores"):  # loose read: inch marks inside the reasons often break strict JSON
        sc = {k: int(m.group(1)) for k in RUBRIC for m in [re.search(rf'"{k}"\s*:\s*(\d+)', out)] if m}
        rs = re.search(r'"reasons"\s*:\s*\[(.*?)\]\s*}', out, re.S)
        j = {"scores": sc, "reasons": [x.strip(' "\n') for x in re.split(r'",\s*"', rs.group(1))] if rs else []} if len(sc) == len(RUBRIC) else None
    if not isinstance(j, dict) or not j.get("scores"):
        return {"model": model, "error": "The judge's reply could not be read (no score)", "raw": out[:300], "at": now_iso()}
    sc = {k: int((j.get("scores") or {}).get(k, 0)) for k in RUBRIC}
    ok = min(sc.values()) >= 6 and sum(sc.values()) / len(sc) >= 7
    return {"model": model, "scores": sc, "mean": round(sum(sc.values()) / len(sc), 1), "pass": ok, "reasons": (j.get("reasons") or [])[:4], "at": now_iso()}


PROMPT_SYS = ("You write image-generation prompts for photoreal interior renders of Indian apartments. Each prompt: 70-110 words, eye-level camera from the door corner, "
              "states the exact room size in feet, the furniture with sizes and placement from the fit spec, the level (Minimal / Modern / Luxe) materials, daylight from the window "
              "from the window named in the layout, keep every piece of furniture on exactly the wall named in 'Seen from the doorway', realistic Indian apartment details (plain plastered walls, vitrified floor, switchboards), no people, no text. Reply JSON list of strings only, same order.")


async def write_prompts(slots, **kw):
    lines = "\n".join(f"{i + 1}. {s['room']} {s['size']} · {s['category']} · {s['level']} · {s['spec']}" + (f" · {s['view']}" if s.get("view") else "") for i, s in enumerate(slots))
    out, model = await claude(PROMPT_SYS, lines, (), max(2500, 450 * len(slots)), kw.pop("kind", "eng0_prompts"), **kw)
    arr = parse_json(out)
    if isinstance(arr, dict):  # {"prompts": [...]} or similar
        arr = next((v for v in arr.values() if isinstance(v, list)), None)
    if isinstance(arr, list):
        arr = [x if isinstance(x, str) else (x.get("prompt") or json.dumps(x)) for x in arr]
    if not isinstance(arr, list) or len(arr) != len(slots):  # fall back to the long quoted strings in the reply
        arr = [json.loads(f'"{m}"') for m in re.findall(r'"((?:[^"\\]|\\.){120,})"', out)]
    if len(arr) != len(slots):
        raise AppError(502, f"Prompt writer returned an unexpected shape: {out[:160]}")
    return arr, model


# ---------- image models ----------
async def gen_gemini(prompt, ref):
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    inr = IMG_USD["gemini"] * USD_INR
    await guard(inr, True)
    t = time.time()
    try:
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You render photoreal interior pictures.").with_model("gemini", GEMINI_IMG).with_params(modalities=["image", "text"])
        _, imgs = await chat.send_message_multimodal_response(UserMessage(text=prompt + " Follow the layout and proportions of the attached reference image exactly; make it photoreal.",
                                                                          file_contents=[ImageContent(b64(jpeg(ref, 1024, 85)))]))
        if not imgs:
            raise RuntimeError("no image returned")
        await log("eng0_image", GEMINI_IMG, True, inr, int(1000 * (time.time() - t)))
        return base64.b64decode(imgs[0]["data"]), GEMINI_IMG
    except Exception as e:
        await log("eng0_image", GEMINI_IMG, False, inr, int(1000 * (time.time() - t)), str(e))
        raise


def _openai_edit(model, prompt, ref):
    import litellm
    from emergentintegrations.llm.utils import get_integration_proxy_url
    r = litellm.image_edit(model=f"openai/{model}", image=io.BytesIO(ref), prompt=prompt, api_key=os.environ["EMERGENT_LLM_KEY"],
                           api_base=get_integration_proxy_url() + "/llm", size="1536x1024", quality="medium")
    d = r.data[0]
    return base64.b64decode(d.b64_json) if getattr(d, "b64_json", None) else requests.get(d.url, timeout=60).content


def _openai_text(model, prompt):
    import litellm
    from emergentintegrations.llm.utils import get_integration_proxy_url
    r = litellm.image_generation(model=f"openai/{model}", prompt=prompt, api_key=os.environ["EMERGENT_LLM_KEY"], api_base=get_integration_proxy_url() + "/llm",
                                 size="1536x1024", quality="medium")
    d = r.data[0]
    return base64.b64decode(d.b64_json) if getattr(d, "b64_json", None) else requests.get(d.url, timeout=60).content


OPENAI_MODELS = ["gpt-image-2.6", "gpt-image-2", "gpt-image-1.5", "gpt-image-1"]


async def gen_openai(prompt, ref):
    """GPT Image with the reference picture (image edit). Tries the newest model name first; the first that answers is kept."""
    inr = IMG_USD["openai"] * USD_INR
    models = [_state["openai"]] if _state.get("openai") else OPENAI_MODELS
    last = None
    for m in models:
        await guard(inr, True)
        t = time.time()
        try:
            png = io.BytesIO()
            Image.open(io.BytesIO(ref)).convert("RGB").save(png, "PNG")
            out = await asyncio.to_thread(_openai_edit, m, prompt + " Keep the exact layout, furniture positions and proportions of the reference; make it photoreal.", png.getvalue())
            await log("eng0_image", m, True, inr, int(1000 * (time.time() - t)))
            _state["openai"] = m
            return out, m
        except Exception as e:
            last = e
            await log("eng0_image", m, False, 0, int(1000 * (time.time() - t)), str(e))
    raise RuntimeError(f"GPT Image unavailable: {str(last)[:200]}")


def _fal(payload):
    base = os.environ.get("INTEGRATION_PROXY_URL", "https://integrations.emergentagent.com").rstrip("/") + "/api/v1/fal"  # Fal queue inference via Emergent proxy only
    h = {"Authorization": f"Bearer {os.environ['EMERGENT_LLM_KEY']}", "Content-Type": "application/json"}
    r = requests.post(f"{base}/proxy", headers={**h, "X-Fal-Target-Url": f"https://queue.fal.run/{FAL}"}, json=payload, timeout=60)
    if r.status_code == 402:
        raise AppError(402, "Insufficient Universal Key credits")
    r.raise_for_status()
    sub = r.json()
    for u in (sub["status_url"], sub["response_url"]):
        if not u.startswith(base + "/queue/"):
            raise RuntimeError("untrusted queue url")
    end = time.monotonic() + 600
    while time.monotonic() < end:
        st = requests.get(sub["status_url"], headers=h, timeout=30).json()
        s = (st.get("status") or "").upper()
        if s in ("COMPLETED", "OK"):
            res = requests.get(sub["response_url"], headers=h, timeout=60).json()
            return requests.get(res["images"][0]["url"], timeout=60).content
        if s in ("FAILED", "ERROR", "CANCELLED", "CANCELED"):
            raise RuntimeError(f"fal {s}")
        time.sleep(2)
    raise RuntimeError("fal timeout")


async def gen_flux(prompt, depth_png):
    inr = IMG_USD["flux"] * USD_INR
    await guard(inr, True)
    t = time.time()
    payload = {"prompt": prompt, "image_size": {"width": 1024, "height": 768}, "num_inference_steps": 28, "guidance_scale": 3.5, "num_images": 1, "output_format": "jpeg",
               "controlnet_unions": [{"path": "InstantX/FLUX.1-dev-Controlnet-Union", "controls": [{"control_image_url": "data:image/png;base64," + b64(depth_png), "control_mode": "depth", "conditioning_scale": 0.6}]}]}
    try:
        out = await asyncio.to_thread(_fal, payload)
        await log("eng0_image", FAL + " depth", True, inr, int(1000 * (time.time() - t)))
        return out, FAL + " + depth ControlNet"
    except Exception as e:
        await log("eng0_image", FAL + " depth", False, inr, int(1000 * (time.time() - t)), str(e))
        raise
