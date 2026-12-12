import asyncio
import json
import os
import re
import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core import current_user, db, fold, now_iso

router = APIRouter(prefix="/api/helper", tags=["live helper"], dependencies=[Depends(current_user)])
MODEL = ("anthropic", "claude-sonnet-5-5")
NOT_FOUND = "I couldn't find a matching design in the catalogue"
UNAVAILABLE = "Live Helper is unavailable right now — try again"
STOP = set("a an the for of to in on with and or me my our show find suggest give want need some any please i we is are be can "
           "you what which that this it design designs idea ideas small large big room home flat our".split())
SYSTEM = (
    "You are Live Helper, the calm in-house assistant of VV Interio, an interior-design studio. "
    "You help staff choose catalogue designs. You may ONLY recommend items from the CANDIDATES list given in each message, "
    "citing each with its exact key in double square brackets, e.g. [[sofas:1]]. Never invent items, keys, prices or supplier costs; "
    "you have no cost data. If none of the candidates genuinely fits the request, reply exactly: \"" + NOT_FOUND + "\". "
    "Keep answers short (2–5 sentences), warm and practical; mention why each pick suits the room. "
    "Themes are only approved where 'approved_themes' says so; otherwise call the item unreviewed.")


def tokens(text):
    out = []
    for t in re.findall(r"[a-z0-9]+", fold(text)):
        if t in STOP or len(t) < 3:
            continue
        out.append(t[:-1] if len(t) > 4 and t.endswith("s") else t)
    return list(dict.fromkeys(out))


def word(t):
    return rf"\b{re.escape(t)}(s|es)?\b"


WEIGHTS = (("title", 3), ("family_name", 4), ("category_name", 4), ("form", 2), ("finish", 2), ("source_room", 0.5))


async def search(text, limit=8):
    toks = tokens(text)
    if not toks:
        return []
    pats = {t: re.compile(word(t)) for t in toks}
    need = max(1, -(-len(toks) // 2))
    scored = []
    async for d in db.items.find({"status": {"$ne": "draft"}, "category_retired": {"$ne": True},
                                  "$or": [{"search_text": {"$regex": word(t)}} for t in toks]},
                                 {"_id": 0, "key": 1, "title": 1, "family_name": 1, "form": 1, "finish": 1, "source_room": 1,
                                  "approved_themes": 1, "dimension_text": 1, "search_text": 1, "hero_asset": 1, "category_name": 1}):
        fields = [(fold(str(d.get(k) or "")), w) for k, w in WEIGHTS]
        hits = [t for t in toks if pats[t].search(d["search_text"])]
        core = sum(1 for t in toks if any(w >= 2 and pats[t].search(f) for f, w in fields))
        if len(hits) < need or not core:
            continue
        score = sum(max([w for f, w in fields if pats[t].search(f)] or [0.5]) for t in hits)
        last = (re.findall(r"[a-z0-9]+", fields[0][0]) or [""])[-1]
        score += 1.5 if any(pats[t].fullmatch(last) for t in toks) else 0
        scored.append((score, d))
    scored.sort(key=lambda x: (-x[0], x[1]["key"]))
    out, per = [], {}
    for _, d in scored:
        fam = d.get("family_name")
        if per.get(fam, 0) < 4:
            per[fam] = per.get(fam, 0) + 1
            out.append(d)
        if len(out) == limit:
            break
    return out


def public_card(d):
    return {k: d.get(k) for k in ("key", "title", "family_name", "form", "finish", "source_room", "hero_asset", "approved_themes")}


class AskIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    simulate_failure: bool = False


@router.get("/messages", summary="My Live Helper conversation")
async def messages(user=Depends(current_user)):
    return {"messages": [m async for m in db.helper_messages.find({"user_id": user["id"]}, {"_id": 0, "user_id": 0}).sort("at", 1).limit(200)]}


@router.delete("/messages", summary="Clear my conversation")
async def clear(user=Depends(current_user)):
    await db.helper_messages.delete_many({"user_id": user["id"]})
    return {"ok": True}


async def save(user, role, text, cards=None, error=False):
    await db.helper_messages.insert_one({"id": uuid.uuid4().hex, "user_id": user["id"], "role": role, "text": text,
                                         "cards": cards or [], "error": error, "at": now_iso()})


@router.post("/ask", summary="Ask Live Helper (SSE stream: delta / done with validated cards / error)")
async def ask(b: AskIn, user=Depends(current_user)):
    await save(user, "user", b.message)
    cands = await search(b.message)
    history = [m async for m in db.helper_messages.find({"user_id": user["id"], "error": False}, {"_id": 0, "role": 1, "text": 1}).sort("at", -1).limit(9)]
    history = [{"role": m["role"], "content": m["text"]} for m in reversed(history[1:])]

    def sse(o):
        return f"data: {json.dumps(o, ensure_ascii=False)}\n\n"

    async def events():
        if not cands:
            await save(user, "assistant", NOT_FOUND)
            yield sse({"delta": NOT_FOUND})
            yield sse({"done": True, "text": NOT_FOUND, "cards": []})
            return
        reply = []
        try:
            if b.simulate_failure:
                raise RuntimeError("simulated outage")
            from emergentintegrations.llm.chat import LlmChat, StreamDone, TextDelta, UserMessage
            chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"helper-{user['id']}", system_message=SYSTEM,
                           initial_messages=[{"role": "system", "content": SYSTEM}, *history]).with_model(*MODEL).with_params(max_tokens=600)
            prompt = f"REQUEST: {b.message}\n\nCANDIDATES (JSON):\n{json.dumps([public_card(c) | {'dimension_text': c.get('dimension_text')} for c in cands], ensure_ascii=False)}"
            stream = chat.stream_message(UserMessage(text=prompt)).__aiter__()
            while True:
                ev = await asyncio.wait_for(stream.__anext__(), timeout=45)
                if isinstance(ev, TextDelta):
                    reply.append(ev.content)
                    yield sse({"delta": ev.content})
                elif isinstance(ev, StreamDone):
                    break
        except StopAsyncIteration:
            pass
        except Exception:
            await save(user, "assistant", UNAVAILABLE, error=True)
            yield sse({"error": UNAVAILABLE})
            return
        text = "".join(reply).strip()
        valid = {c["key"]: c for c in cands}
        cited = list(dict.fromkeys(re.findall(r"\[\[([^\]]+)\]\]", text)))
        ok = [k for k in cited if k in valid and await db.items.find_one({"key": k}, {"_id": 1})]
        text = re.sub(r"\[\[([^\]]+)\]\]", lambda m: f"[[{m.group(1)}]]" if m.group(1) in ok else "", text).strip()
        if not ok and NOT_FOUND not in text:
            text = NOT_FOUND
        cards = [public_card(valid[k]) for k in ok]
        await save(user, "assistant", text, cards)
        yield sse({"done": True, "text": text, "cards": cards})

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
