import math
import time as _time
from datetime import date, datetime, time, timedelta, timezone

from fastapi import Request
from pymongo.errors import DuplicateKeyError

from core import IST, AppError, db, now_iso
from public_site import client_ip

TYPES = {"showroom": "Showroom visit", "site": "Site visit", "video": "Video visit"}
DEFAULTS = {"durations": {"showroom": 90, "site": 60, "video": 45}, "hold_minutes": 10, "horizon_days": 21, "step_minutes": 30, "public_notice_minutes": 120}
BLOCK = 15
TAKEN = "That time was just taken — pick another"
TEST_BRANCH = "branch-test"
RL = {}


def limit(req: Request, bucket, n=20):
    ip, now = client_ip(req), _time.time()
    if len(RL) > 5000:
        for k in [k for k, v in RL.items() if not v or now - v[-1] > 60]:
            RL.pop(k, None)
    q = [t for t in RL.get((bucket, ip), []) if now - t < 60]
    if len(q) >= n:
        raise AppError(429, "Too many requests — please wait a minute and try again", code="rate_limited")
    RL[(bucket, ip)] = q + [now]


def utc(dt):
    return dt.astimezone(timezone.utc)


def bkey(dt):
    return utc(dt).strftime("%Y-%m-%dT%H:%MZ")


def hm(s):
    h, m = map(int, s.split(":"))
    return h * 60 + m


def t12(dt):
    return dt.astimezone(IST).strftime("%I:%M %p").lstrip("0")


def day_label(d):
    return d.strftime("%a %d %b")


def when_label(iso):
    d = datetime.fromisoformat(iso).astimezone(IST)
    return d.strftime("%a %d %b %Y, ") + t12(d) + " IST"


async def settings():
    return await db.visit_settings.find_one({"id": "default"}, {"_id": 0}) or {"id": "default", **DEFAULTS}


async def branch(bid=None):
    b = await db.branches.find_one({"id": bid, "active": True} if bid else {"active": True}, {"_id": 0}, sort=[("created_at", 1)])
    if not b:
        raise AppError(404, "Branch not found", fields=["branch_id"])
    return b


# ---------- slot engine ----------
async def claimed(lo, hi, ignore=None):
    now = now_iso()
    q = {"block": {"$gte": bkey(lo), "$lt": bkey(hi)}, "released": {"$ne": True}, "$or": [{"hold_until": None}, {"hold_until": {"$gte": now}}], **({"visit_id": {"$ne": ignore}} if ignore else {})}
    return {c["_id"] async for c in db.slot_claims.find(q, {"_id": 1})}


def blocks(start, minutes):
    return [bkey(start + timedelta(minutes=BLOCK * k)) for k in range(math.ceil(minutes / BLOCK))]


def on_leave(a, d):
    return any(x["from"] <= d.isoformat() <= x["to"] for x in a.get("leave", []))


async def pool(b, consultant_id=None):
    f = {"branch_id": b["id"], **({"user_id": consultant_id} if consultant_id else {})}
    avs = [a async for a in db.availability.find(f, {"_id": 0})]
    active = {u["id"]: u["name"] async for u in db.users.find({"id": {"$in": [a["user_id"] for a in avs]}, "active": True}, {"_id": 0, "id": 1, "name": 1})}
    return [{**a, "name": active[a["user_id"]]} for a in avs if a["user_id"] in active]


def works(a, b, d, m, dur):
    """Consultant a works at branch b on day d from minute m for dur minutes (branch hours, holidays, weekly window, leave)."""
    hrs, w = b["hours"][d.weekday()], a["weekly"][d.weekday()]
    if not hrs or not w or on_leave(a, d) or d.isoformat() in {h["date"] for h in b.get("holidays", [])}:
        return False
    return max(hm(hrs["open"]), hm(w["from"])) <= m and m + dur <= min(hm(hrs["close"]), hm(w["to"]))


async def engine(vtype, b, first: date, days: int, consultant_id=None, room_id=None, notice=0, all_candidates=False, ignore=None):
    st = await settings()
    dur, step = st["durations"][vtype], st["step_minutes"]
    avs = await pool(b, consultant_id)
    rooms = ([room_id] if room_id else [r["id"] for r in b["rooms"]]) if vtype == "showroom" else [None]
    lo = datetime.combine(first, time(0), IST)
    taken = await claimed(lo, lo + timedelta(days=days + 1), ignore)
    earliest = datetime.now(timezone.utc) + timedelta(minutes=notice)
    hol = {h["date"]: h.get("label") or "Holiday" for h in b.get("holidays", [])}
    out = []
    for i in range(days):
        d = first + timedelta(days=i)
        hrs = b["hours"][d.weekday()]
        day = {"date": d.isoformat(), "label": day_label(d), "closed": None, "full": False, "slots": []}
        out.append(day)
        if d.isoformat() in hol or not hrs:
            day["closed"] = hol.get(d.isoformat()) or "Closed"
            continue
        o, c = hm(hrs["open"]), hm(hrs["close"])
        if not any((w := a["weekly"][d.weekday()]) and not on_leave(a, d) and max(o, hm(w["from"])) + dur <= min(c, hm(w["to"])) for a in avs):
            day["closed"] = "No availability"
            continue
        for m in range(o, c - dur + 1, step):
            s = datetime.combine(d, time(0), IST) + timedelta(minutes=m)
            if s < earliest:
                continue
            bl = blocks(s, dur)
            cands = []
            for a in avs:
                if not works(a, b, d, m, dur) or any(f"c|{a['user_id']}|{k}" in taken for k in bl):
                    continue
                r = next((r for r in rooms if r is None or all(f"r|{r}|{k}" not in taken for k in bl)), "none")
                if r != "none":
                    cands.append({"consultant_id": a["user_id"], "consultant_name": a["name"], "room_id": r})
                    if not all_candidates:
                        break
            if cands:
                day["slots"].append({"start": utc(s).isoformat(), "label": t12(s), **({"candidates": cands} if all_candidates else cands[0])})
        day["full"] = not day["slots"] and datetime.combine(d, time(0), IST) + timedelta(minutes=c) > earliest
    return out, dur


async def candidates_at(vtype, b, start_iso, consultant_id=None, room_id=None, notice=0, ignore=None):
    try:
        s = datetime.fromisoformat(start_iso).astimezone(IST)
    except ValueError:
        raise AppError(400, "Pick a time from the list", fields=["start"])
    days, dur = await engine(vtype, b, s.date(), 1, consultant_id, room_id, notice, all_candidates=True, ignore=ignore)
    slot = next((x for x in days[0]["slots"] if x["start"] == utc(s).isoformat()), None)
    return (slot["candidates"] if slot else []), s, dur


# ---------- atomic claims (unique _id per consultant / room per 15-min block) ----------
def claim_ids(cid, room_id, start, dur):
    bl = blocks(start, dur)
    return [(f"c|{cid}|{k}", k) for k in bl] + ([(f"r|{room_id}|{k}", k) for k in bl] if room_id else [])


async def claim(vid, ids, hold_until=None):
    now = now_iso()
    mine = {c["_id"] async for c in db.slot_claims.find({"visit_id": vid}, {"_id": 1})}
    new = [(i, k) for i, k in ids if i not in mine]
    for i, k in new:
        doc = {"block": k, "visit_id": vid, "hold_until": hold_until, "at": now, "released": False}
        # reuse a released / expired claim atomically (no deletes); otherwise insert — the unique _id is the lock
        r = await db.slot_claims.update_one({"_id": i, "$or": [{"released": True}, {"hold_until": {"$ne": None, "$lt": now}}]}, {"$set": doc})
        if not r.matched_count:
            try:
                await db.slot_claims.insert_one({"_id": i, **doc})
            except DuplicateKeyError:
                await release(vid, keep=mine)
                raise AppError(409, TAKEN, code="slot_taken")


async def release(vid, keep=()):
    """Free a visit's claims without deleting: the lock document stays, marked released, and can be re-taken by claim()."""
    await db.slot_claims.update_many({"visit_id": vid, "_id": {"$nin": list(keep)}}, {"$set": {"visit_id": None, "released": True, "released_from": vid, "released_at": now_iso()}})


async def claim_first(vid, cands, start, dur, hold_until=None):
    for c in cands:
        try:
            await claim(vid, claim_ids(c["consultant_id"], c["room_id"], start, dur), hold_until)
            return c
        except AppError:
            continue
    raise AppError(409, TAKEN, code="slot_taken")

