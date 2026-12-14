"""Cycle 10.5 · DEMO dataset (F-77): idempotent seeder through the real APIs, demo:true on every record, archive / restore, Include-demo switch."""
import asyncio
import time
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import AppError, create_session, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["demo data"])
OWNER = roles_only(["Owner"], "Only the Owner can manage demo data")
STAFF = roles_only(["Owner", "Consultant", "Front desk", "Designer", "Estimator", "Publisher", "Finance maker", "Finance checker"], "Staff only")
IST = timezone(timedelta(hours=5, minutes=30))
GM = "dcd379aacebe"
COLS = ["sites", "towers", "units", "layouts", "layout_revs", "packages", "package_revs", "projects", "enquiries", "visits", "offers", "testimonials", "referrals", "outbox"]
ARCHIVABLE = ["sites", "projects", "enquiries", "visits", "offers", "testimonials", "referrals"]
JOB = {"state": "idle", "step": "", "errors": []}

SOCIETIES = [
    {"name": "Lotus Crest", "city": "Pune", "developer": "Lotus Realty (DEMO)", "address": "Baner", "pin": "411045", "types": ["2A", "3C", "3D"], "towers": ["A", "B"]},
    {"name": "Skyline Residency", "city": "Pune", "developer": "Skyline Builders (DEMO)", "address": "Kharadi", "pin": "411014", "types": ["2B", "3C"], "towers": ["A", "B"]},
    {"name": "Palm Grove", "city": "Mumbai", "developer": "Palm Developers (DEMO)", "address": "Powai", "pin": "400076", "types": ["2A", "3D", "4E"], "towers": ["C", "D"]},
    {"name": "Sea Breeze Towers", "city": "Mumbai", "developer": "Coastline Homes (DEMO)", "address": "Andheri West", "pin": "400053", "types": ["2B", "3C", "3D", "4E"], "towers": ["A", "C"]},
]
FAMILIES = [("Aarav Deshmukh", "New"), ("Ishita Kulkarni", "New"), ("Kabir Malhotra", "In meeting"), ("Ananya Iyer", "In meeting"), ("Vihaan Joshi", "In meeting"),
            ("Diya Bhatt", "Selected"), ("Reyansh Kapadia", "Selected"), ("Saanvi Menon", "Selected"),
            ("Arjun Rao", "Confirmed"), ("Myra Sinha", "Confirmed"), ("Advait Patil", "Confirmed"), ("Kiara Fernandes", "Confirmed")]
BRIEFS = ["Warm wood, calm linen, lots of storage", "Light and airy, easy to clean with two kids", "Bold colours, a reading corner, hosting friends", "Quiet, plants, a small home office",
          "Rich textures for the parents' room", "Minimal, white oak, hidden storage"]
LEADS = [("Rohit Agarwal", "New", "website", None), ("Neha Chawla", "Contacted", "phone", None), ("Kavita Sood", "Quoted", "phone", None),
         ("Yash Banerjee", "Won", "website", None), ("Gaurav Mehra", "Lost", "phone", None),
         ("Karan Gill", "Visit booked", "website", "future"), ("Meghna Pillai", "Visit booked", "phone", "future"), ("Nikhil Verma", "Visit booked", "calculator", "future"),
         ("Riya Saxena", "Visit booked", "walk-in", "future"), ("Harsh Thakur", "Visit booked", "website", "future"), ("Sneha Kamat", "Visit booked", "phone", "future"),
         ("Siddharth Jain", "Visit booked", "walk-in", "noshow"), ("Varun Hegde", "Visited", "walk-in", "done"), ("Manish Rawat", "Selected", "calculator", "done")]


def phone(i):
    return f"98000{i:05d}"


async def settings():
    return await db.demo_meta.find_one({"id": "demo"}, {"_id": 0}) or {"id": "demo", "include_demo": False, "state": "none"}


async def real_filter():
    """Mongo filter that hides demo records from Owner reports unless 'Include demo' is on."""
    return {} if (await settings()).get("include_demo") else {"demo": {"$ne": True}}


async def is_demo(coll, id_):
    return bool(await db[coll].find_one({"id": id_, "demo": True}, {"_id": 1}))


async def counts():
    live = {c: await db[c].count_documents({"demo": True, **({"archived": {"$ne": True}} if c in ARCHIVABLE else {})}) for c in COLS}
    arch = {c: await db[c].count_documents({"demo": True, "archived": True}) for c in ARCHIVABLE}
    return {"live": live, "archived": arch}


class Seeder:
    def __init__(self, tokens):
        from server import app
        self.c = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://demo", timeout=120)
        self.t = tokens
        self.errors = []

    async def call(self, method, path, body=None, who="owner", ok=(200,)):
        r = await self.c.request(method, f"/api{path}", json=body, headers={"Authorization": f"Bearer {self.t[who]}"})
        if r.status_code not in ok:
            raise AppError(500, f"{method} {path} → {r.status_code}: {r.text[:200]}")
        return r.json()

    async def soft(self, label, coro):
        try:
            return await coro
        except Exception as e:  # demo seeding keeps going; every miss is reported
            self.errors.append(f"{label}: {str(e)[:200]}")
            return None


async def tokens():
    out = {}
    for k, email in (("owner", "owner@vvinterio.test"), ("consultant", "consultant@vvinterio.test")):
        u = await db.users.find_one({"email": email}, {"_id": 0})
        if not u:
            raise AppError(400, f"Seed account {email} is missing")
        out[k] = await create_session(u)
    return out


async def templates():
    out = {}
    async for lay in db.layouts.find({"site_id": GM, "variant_of": None}, {"_id": 0}):
        r = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0, "rooms": 1})
        out[lay["code"]] = {"code": lay["code"], "name": f"{lay['bhk']} Type {lay['code'][-1]}", "bhk": lay["bhk"], "carpet_sqft": lay["carpet_sqft"], "super_sqft": lay.get("super_sqft"),
                            "rooms": [{"area_type": x["area_type"], "name": x["name"], "L": x["size"]["L"], "W": x["size"]["W"]} for x in sorted(r["rooms"], key=lambda x: x["tour_order"])]}
    return out


async def seed_societies(s: Seeder):
    tpl = await templates()
    sites = []
    for spec in SOCIETIES:
        JOB["step"] = f"Society {spec['name']}"
        p = await s.call("POST", "/masters/projects", {k: spec[k] for k in ("name", "city", "developer", "address", "pin")} | {"possession": {"status": "Under construction", "date": "2027-06"}})
        sid = p["id"]
        await db.sites.update_one({"id": sid}, {"$set": {"demo": True}})
        for code in spec["types"]:
            await s.soft(f"flat type {code}", s.call("POST", f"/societies/{sid}/flat-types", tpl[code]))
        stacks = {f"{i + 1:02d}": spec["types"][i % len(spec["types"])] for i in range(4)}
        for t in spec["towers"]:
            await s.soft(f"tower {t}", s.call("POST", f"/masters/projects/{sid}/towers", {"code": t, "name": f"Tower {t}", "floor_from": 1, "floor_to": 12, "flats_per_floor": 4,
                                                                                      "pattern": "{floor}{flat:02}", "stacks": stacks, "confirm": True}))
        JOB["step"] = f"Looks for {spec['name']}"
        await s.soft("looks", s.call("POST", f"/societies/{sid}/looks"))
        await s.soft("activate", s.call("POST", f"/societies/{sid}/looks/activate"))
        await s.soft("website", s.call("PATCH", f"/site/projects/{sid}", {"show_on_website": True}))
        sites.append(sid)
    lids = await db.layouts.distinct("id", {"site_id": {"$in": sites}})
    pids = await db.packages.distinct("id", {"layout_id": {"$in": lids}})
    for coll, q in (("towers", {"site_id": {"$in": sites}}), ("units", {"site_id": {"$in": sites}}), ("layouts", {"id": {"$in": lids}}), ("layout_revs", {"layout_id": {"$in": lids}}),
                    ("packages", {"id": {"$in": pids}}), ("package_revs", {"package_id": {"$in": pids}})):
        await db[coll].update_many(q, {"$set": {"demo": True}})
    await s.soft("GM website", s.call("PATCH", f"/site/projects/{GM}", {"show_on_website": True}))
    return sites


async def op(s, fid, body):
    v = (await s.call("GET", f"/families/{fid}/customise", who="consultant"))["version"]
    return await s.call("PATCH", f"/families/{fid}/selection", {"version": v, **body}, who="consultant")


async def active_styles(unit_id):
    u = await db.units.find_one({"id": unit_id}, {"_id": 0, "layout_id": 1})
    st = {x["theme"] + str(x["order"]): x["id"] async for x in db.indesign_styles.find({}, {"_id": 0})}
    return [st.get(p["theme"] + str(p["style_no"])) async for p in db.packages.find({"layout_id": (u or {}).get("layout_id"), "active_rev": {"$ne": None}}, {"_id": 0, "theme": 1, "style_no": 1})]


async def seed_family(s, i, name, status, unit_id):
    f = await s.call("POST", "/families", {"name": name, "mobile": phone(100 + i), "unit_id": unit_id, "brief": BRIEFS[i % len(BRIEFS)], "source": "Walk-in", "consent": True,
                                           "budget_band": ["Comfort", "Premium", "Signature"][i % 3], "move_in": "2027-0" + str(3 + i % 6),
                                           "members": [{"name": name.split()[0], "relation": "Self", "decision_maker": True}, {"name": "Family member", "relation": ["Spouse", "Parent", "Sibling"][i % 3]}]},
                     who="consultant")
    fid = f["id"]
    await db.projects.update_one({"id": fid}, {"$set": {"demo": True}})
    if status == "New":
        return fid
    rooms = f["flats"][0]["rooms"]
    liv = next((r for r in rooms if r["area_type"] == "living"), None)
    if liv:
        await s.soft("retained", s.call("PATCH", f"/families/{fid}/rooms", {"unit_id": unit_id, "room_id": liv["room_id"], "retained": "Sofa"}, who="consultant"))
    styles = [x for x in await active_styles(unit_id) if x]
    for k, sid_ in enumerate(styles[:4]):
        await s.soft("react", op(s, fid, {"op": "react", "style_id": sid_, "value": ["love", "maybe", "love", "no"][k]}))
    if styles:
        await s.soft("choose", op(s, fid, {"op": "choose", "style_id": styles[i % len(styles)]}))
        cz = await s.soft("customise", s.call("GET", f"/families/{fid}/customise", who="consultant"))
        swaps = 0
        for r in (cz or {}).get("rooms", [])[:3]:
            for line in r.get("lines", [])[:1]:
                if line.get("retained"):
                    continue
                al = await s.soft("alts", s.call("GET", f"/families/{fid}/customise/alternatives?room_id={r['room_id']}&slot_id={line['slot_id']}", who="consultant"))
                alt = next((x for x in (al or {}).get("items", []) if x["key"] != line["item"]["key"]), None)
                if alt and swaps < 2:
                    await s.soft("swap", op(s, fid, {"op": "swap", "room_id": r["room_id"], "slot_id": line["slot_id"], "item_key": alt["key"]}))
                    swaps += 1
                await s.soft("fav", op(s, fid, {"op": "fav_add", "item_key": line["item"]["key"], "room_id": r["room_id"], "slot_id": line["slot_id"]}))
    g = (await s.soft("boards", s.call("GET", "/moodboards", who="consultant")) or {}).get("boards", [])
    fb = await s.soft("fam boards", s.call("GET", f"/families/{fid}/moodboards", who="consultant"))
    if g and fb and fb.get("rooms"):
        await s.soft("board_flat", op(s, fid, {"op": "board_flat", "value": g[(i * 5) % len(g)]["code"]}))
        rid = fb["rooms"][min(1, len(fb["rooms"]) - 1)]["room_id"]
        await s.soft("board_room", op(s, fid, {"op": "board_room", "room_id": rid, "value": g[(i * 7 + 3) % len(g)]["code"]}))
        await s.soft("mood_words", op(s, fid, {"op": "mood_words", "room_id": rid, "note": ["calm, linen, morning light", "warm, walnut, evening", "fresh, green, airy"][i % 3]}))
    await s.soft("remarks", op(s, fid, {"op": "remarks", "note": "DEMO remark: deliver kitchen first; parents visit in March."}))
    await s.soft("price", s.call("GET", f"/families/{fid}/price", who="consultant"))
    if status == "Confirmed":
        await s.soft("confirm", s.call("POST", f"/families/{fid}/confirm", who="consultant"))
        await s.soft("referral", s.call("POST", f"/families/{fid}/referral", who="consultant"))
    elif status in ("In meeting", "Selected"):
        await s.soft("status", s.call("PATCH", f"/families/{fid}", {"status": status}, who="consultant"))
    return fid


async def seed_families(s, sites):
    units = []
    for sid in sites:
        async for u in db.units.find({"site_id": sid, "layout_id": {"$ne": None}}, {"_id": 0, "id": 1}).sort("label", 1).limit(3):
            units.append(u["id"])
    fids = []
    for i, (name, status) in enumerate(FAMILIES):
        JOB["step"] = f"Family {i + 1}/12"
        fid = await s.soft(f"family {name}", seed_family(s, i, name, status, units[i % len(units)]))
        if fid:
            fids.append(fid)
    return fids


async def seed_leads(s, sites):
    names = [x["name"] async for x in db.sites.find({"id": {"$in": sites}}, {"_id": 0, "name": 1})]
    ids = []
    for i, (name, stage, source, visit) in enumerate(LEADS):
        JOB["step"] = f"Lead {i + 1}/{len(LEADS)}"
        r = await s.soft(f"lead {name}", s.call("POST", "/leads", {"name": name, "phone": phone(200 + i), "source": "walk-in" if source in ("walk-in", "website", "calculator") else "phone",
                                                                   "society": names[i % len(names)], "flat": f"A-{(i % 12) + 1}0{(i % 4) + 1}", "note": "DEMO lead"}))
        if not r:
            continue
        lid = r.get("id") or r.get("lead", {}).get("id")
        await db.enquiries.update_one({"id": lid}, {"$set": {"demo": True, "lead_source": source}})
        if not visit and stage != "New":
            body = {"stage": stage, **({"lost_reason": (await lost_reason(s))} if stage == "Lost" else {})}
            await s.soft(f"stage {name}", s.call("PATCH", f"/leads/{lid}", body))
        if i % 3 == 0:
            await s.soft("follow-up", s.call("PATCH", f"/leads/{lid}", {"follow_up": (datetime.now(IST).date() + timedelta(days=i % 4)).isoformat()}))
        ids.append((lid, stage, visit))
    return ids


async def lost_reason(s):
    return (await s.call("GET", "/leads"))["lost_reasons"][0]


async def free_slots(s, typ):
    d = await s.call("GET", f"/visits/slots?type={typ}&days=14")
    return [x for day in d["days"] for x in day["slots"]]


async def seed_visits(s, leads_, fids):
    # evening slots only (17:00+ IST), so demo visits never collide with the visit suites (10:00–16:30)
    slots = [x for x in await free_slots(s, "showroom") if datetime.fromisoformat(x["start"]).astimezone(IST).hour >= 17]
    used, vids = set(), []

    async def book(body):
        for x in slots:
            if x["start"] in used:
                continue
            used.add(x["start"])
            try:
                r = await s.call("POST", "/visits", {"type": "showroom", "start": x["start"], "consultant_id": x["consultant_id"], "room_id": x["room_id"], **body})
            except AppError:
                continue
            if r:
                v = r.get("visit") or r
                await db.visits.update_one({"id": v["id"]}, {"$set": {"demo": True}})
                return v["id"]
        return None
    for lid, stage, visit in [x for x in leads_ if x[2]]:
        JOB["step"] = f"Visit {len(vids) + 1}/15"
        vid = await book({"lead_id": lid})
        vids.append(("lead", vid))
        if vid and visit == "noshow":
            await shift(vid, past_slot(1, 11))
            await s.soft("no-show", s.call("POST", f"/visits/{vid}/no-show"))
        elif vid and visit == "done":
            await shift(vid, past_slot(2, 11 + len(vids) % 5))
            await db.visits.update_one({"id": vid}, {"$set": {"status": "Completed"}})
            await s.soft("stage", s.call("PATCH", f"/leads/{lid}", {"stage": stage}))
    for n, fid in enumerate([fids[i] for i in (2, 3, 4, 0, 1, 5) if i < len(fids)]):
        vid = await book({"family_id": fid})
        vids.append(("family", vid))
        if vid and n < 3:
            await shift(vid, past_slot(1 + n, 13, 30))
            await s.soft("check-in", s.call("POST", f"/visits/{vid}/check-in"))
    return [v for _, v in vids]


def past_slot(days_ago, hour, minute=0):
    """A past IST time inside branch hours (10:00–19:00), skipping Sundays."""
    d = datetime.now(IST).date() - timedelta(days=days_ago)
    while d.weekday() == 6:
        d -= timedelta(days=1)
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=IST).astimezone(timezone.utc)


async def shift(vid, start):
    v = await db.visits.find_one({"id": vid}, {"_id": 0, "start": 1, "end": 1})
    dur = datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])
    from slots import release
    await release(vid)
    await db.visits.update_one({"id": vid}, {"$set": {"start": start.isoformat(), "end": (start + dur).isoformat()}})


async def seed_extras(s, sites, fids):
    now = datetime.now(timezone.utc)
    for t, days, soc in (("DEMO Festive upgrade — free study unit", 10, []), ("DEMO Lotus Crest launch — 5% off Modern looks", 21, sites[:1])):
        r = await s.soft("offer", s.call("POST", "/offers", {"title": t, "terms": "DEMO offer — for walkthroughs only.", "start": (now - timedelta(days=1)).isoformat(),
                                                             "end": (now + timedelta(days=days)).isoformat(), "societies": soc, "levels": ["modern"] if soc else [], "active": True}))
        for o in (r or {}).get("offers", []):
            if o["title"] == t:
                await db.offers.update_one({"id": o["id"]}, {"$set": {"demo": True}})
    socs = [x["name"] async for x in db.sites.find({"id": {"$in": sites}}, {"_id": 0, "name": 1})]
    for i, (n, txt) in enumerate((("Arjun Rao (DEMO)", "The 3D looks made choosing so easy — we picked our living room in one visit."),
                                  ("Myra Sinha (DEMO)", "Clear prices, no surprises, and the team handled the society paperwork."),
                                  ("Advait Patil (DEMO)", "We loved seeing our own flat on the big TV. The kids chose their room!"),
                                  ("Kiara Fernandes (DEMO)", "Handover was on time and the finish is beautiful."))):
        r = await s.soft("testimonial", s.call("POST", "/testimonials", {"name": n, "society": socs[i % len(socs)], "text": txt, "consent": True, "published": True}))
        for x in (r or {}).get("testimonials", []):
            if x["name"] == n:
                await db.testimonials.update_one({"id": x["id"]}, {"$set": {"demo": True}})
    import proof
    codes = [f["referral_code"] async for f in db.projects.find({"id": {"$in": fids}, "referral_code": {"$exists": True}}, {"_id": 0, "referral_code": 1})]
    lids = [x["id"] async for x in db.enquiries.find({"demo": True, "stage": {"$in": ["New", "Contacted"]}}, {"_id": 0, "id": 1}).limit(3)]
    for code, lid in zip(codes, lids):
        r = await proof.link_referral(lid, code)
        if r:
            await db.referrals.update_one({"id": r["id"]}, {"$set": {"demo": True}})


async def seed():
    t0 = now_iso()
    s = Seeder(await tokens())
    try:
        sites = await seed_societies(s)
        fids = await seed_families(s, sites)
        leads_ = await seed_leads(s, sites)
        await seed_visits(s, leads_, fids)
        JOB["step"] = "Offers, testimonials, referrals"
        await seed_extras(s, sites, fids)
        phones = [phone(i) for i in range(400)]
        await db.enquiries.update_many({"phone": {"$in": phones}}, {"$set": {"demo": True}})
        await db.projects.update_many({"kind": "family", "family.mobile": {"$in": phones}}, {"$set": {"demo": True}})
        await db.visits.update_many({"$or": [{"phone": {"$in": phones}}, {"lead_id": {"$in": await db.enquiries.distinct("id", {"demo": True})}},
                                             {"family_id": {"$in": await db.projects.distinct("id", {"demo": True})}}]}, {"$set": {"demo": True}})
        await db.outbox.update_many({"created_at": {"$gte": t0}, "demo": {"$ne": True}}, [{"$set": {"demo": True, "subject": {"$concat": ["[DEMO] ", {"$ifNull": ["$subject", ""]}]}}}])
    finally:
        await s.c.aclose()
    return s.errors


async def run_load():
    t = time.perf_counter()
    JOB.update(state="running", step="Starting", errors=[], started_at=now_iso())
    try:
        if await db.sites.count_documents({"demo": True}):
            JOB["step"] = "Restoring archived demo records"
            for c in ARCHIVABLE:
                await db[c].update_many({"demo": True, "archived": True, "archived_reason": "demo removed"}, {"$set": {"archived": False}, "$unset": {"archived_at": "", "archived_reason": ""}})
            await db.sites.update_many({"demo": True}, {"$set": {"show_on_website": True}})
            errors = []
        else:
            errors = await seed()
        await db.demo_meta.update_one({"id": "demo"}, {"$set": {"state": "loaded", "loaded_at": now_iso()}}, upsert=True)
        JOB.update(state="done", step="Loaded", errors=errors, seconds=round(time.perf_counter() - t, 1))
    except Exception as e:
        JOB.update(state="failed", step=f"Failed: {str(e)[:200]}")


@router.get("/demo", summary="Owner: demo data state, live / archived counts per collection, Include-demo switch, load job progress")
async def state(user=Depends(OWNER)):
    return {**(await settings()), "counts": await counts(), "job": {k: v for k, v in JOB.items() if k != "task"}}


@router.post("/demo/load", summary="Owner: load the DEMO dataset (seeds through the real APIs the first time; later restores archived demo records — never duplicates)")
async def load(user=Depends(OWNER)):
    if JOB["state"] == "running":
        raise AppError(409, "Demo data is already loading")
    JOB["task"] = asyncio.create_task(run_load())
    JOB["state"] = "running"
    return {"queued": True}


class RemoveIn(BaseModel):
    confirm_count: int


@router.post("/demo/remove", summary="Owner: archive every demo record (never deletes); confirm_count must equal the live demo count shown")
async def remove(b: RemoveIn, user=Depends(OWNER)):
    c = (await counts())["live"]
    total = sum(c[x] for x in ARCHIVABLE)
    if b.confirm_count != total:
        raise AppError(400, f"Confirm the count shown ({total}) to archive demo data")
    tag = {"archived": True, "archived_at": now_iso(), "archived_reason": "demo removed"}
    out = {x: (await db[x].update_many({"demo": True, "archived": {"$ne": True}}, {"$set": tag})).modified_count for x in ARCHIVABLE}
    await db.sites.update_many({"demo": True}, {"$set": {"show_on_website": False}})
    await db.demo_meta.update_one({"id": "demo"}, {"$set": {"state": "archived", "archived_at": now_iso()}}, upsert=True)
    return {"archived": out, "counts": await counts()}


class IncludeIn(BaseModel):
    include_demo: bool


@router.patch("/demo/settings", summary="Owner: include demo records in Owner reports and counts (default off)")
async def set_include(b: IncludeIn, user=Depends(OWNER)):
    await db.demo_meta.update_one({"id": "demo"}, {"$set": {"include_demo": b.include_demo}}, upsert=True)
    return await settings()


@router.get("/demo/tour", summary="Guided demo tour: 10 steps (society → flat → family → Present → InDesign → Customise → Mood boards → Review → PDF → booking) on DEMO data")
async def tour(user=Depends(STAFF)):
    f = await db.projects.find_one({"kind": "family", "demo": True, "status": "Confirmed", "archived": {"$ne": True}}, {"_id": 0}, sort=[("created_at", 1)])
    if not f or not f.get("flats"):
        return {"available": False, "message": "Load demo data first (Studio setup → Demo data)", "steps": []}
    u = await db.units.find_one({"id": f["flats"][0]["unit_id"]}, {"_id": 0, "label": 1, "site_id": 1})
    site = await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "name": 1})
    ver = next(iter((f.get("sels") or {}).values()), {}).get("versions") or []
    ref = ver[-1]["ref"] if ver else None
    fam, sid = f["id"], u["site_id"]
    steps = [("Society", f"{site['name']} — towers, flats, flat types and the action bar.", f"/masters/{sid}", None),
             ("Flat", f"Flat {u['label']}: its flat type, rooms and InDesign looks.", f"/societies/{sid}/flats/{u['label']}", None),
             ("Family", f"{f['name']} — brief, members, timeline and pitch tools.", f"/families/{fam}", None),
             ("Present", "Start Present mode for the family (Your flat chapter).", None, "flat"),
             ("InDesign", "Compare the active looks for this flat type.", None, "indesign"),
             ("Customise", "Swap products room by room; favourites and extras.", None, "customise"),
             ("Mood boards", "Flat and room boards with mood words.", None, "moodboards"),
             ("Review", "Everything chosen, with remarks and the price analysis.", None, "review"),
             ("Selection PDF", "The confirmed v2 Selection PDF — frozen, byte-identical on every reopen.", f"/families/{fam}", None),
             ("Booking", "Book the next visit for this family.", f"/visits/book?family={fam}", None)]
    return {"available": True, "family_id": fam, "steps": [{"n": i + 1, "title": t, "text": x, "to": to, "chapter": ch,
                                                            "pdf": f"/api/families/{fam}/selections/{ref}/pdf" if t == "Selection PDF" and ref else None} for i, (t, x, to, ch) in enumerate(steps)]}
