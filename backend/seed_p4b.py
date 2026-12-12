"""Phase-4B test-only seed (idempotent, additive): Aranya flat types get site/areas/sizes, 60 room styles, Green Meadows, looks for every flat type × theme."""
from core import db, now_iso
from looks import RECIPES, activate_rev, ensure_draft, ensure_styles, gen_context, generate_look, reasons_of, slot_q, styles_of
from masters import tower_apply
from packages import eligible
from sites import uid
from societies import AT, create_flat_type_doc, ensure_area_types

AREA_OF = {"BR01": "master_bedroom", "BR02": "bedroom", "BR03": "parents_bedroom", "BR04": "kids_bedroom", "BR05": "guest_bedroom", "LIV": "living", "DRW": "drawing",
           "DIN": "dining", "KIT": "kitchen", "BA01": "master_washroom", "BA02": "common_washroom", "PUJ": "puja", "UTL": "utility", "BAL": "balcony", "FOY": "foyer"}
CARPET = {"2 BHK": 980, "3 BHK": 1380, "4 BHK": 1880, "5 BHK": 2550}
BIG = {"living", "master_bedroom", "drawing", "dining"}
GM_BLOCKS = [("A", "Amaltas", 18), ("B", "Bakul", 18), ("C", "Champa", 16), ("D", "Dahlia", 14), ("E", "Erica", 15), ("F", "Freesia", 17), ("G", "Gulmohar", 14), ("H", "Hibiscus", 16)]
R2 = [("Master bedroom", "master_bedroom", 13, 11), ("Bedroom 2", "bedroom", 11, 10), ("Living", "living", 15, 11), ("Dining", "dining", 9, 8), ("Kitchen", "kitchen", 9, 7),
      ("Master washroom", "master_washroom", 7, 5), ("Common washroom", "common_washroom", 7, 5), ("Balcony", "balcony", 9, 4), ("Foyer", "foyer", 6, 4)]
R3 = [("Master bedroom", "master_bedroom", 14, 12), ("Bedroom 2", "bedroom", 12, 11), ("Kids bedroom", "kids_bedroom", 11, 10), ("Living", "living", 17, 12),
      ("Dining", "dining", 10, 9), ("Kitchen", "kitchen", 10, 8), ("Utility", "utility", 6, 4), ("Master washroom", "master_washroom", 8, 5),
      ("Common washroom", "common_washroom", 7, 5), ("Puja", "puja", 5, 4), ("Balcony", "balcony", 10, 5), ("Foyer", "foyer", 7, 5)]
GM_TYPES = [
    ("2A", "2 BHK Type A", "2 BHK", 1050, R2),
    ("2B", "2 BHK Type B", "2 BHK", 1120, [r if r[1] != "living" else ("Living", "living", 16, 11) for r in R2] + [("Puja", "puja", 5, 4)]),
    ("3C", "3 BHK Type C", "3 BHK", 1450, R3),
    ("3D", "3 BHK + Study Type D", "3 BHK", 1650, R3[:3] + [("Study", "study", 10, 9)] + R3[3:]),
    ("4E", "4 BHK Type E", "4 BHK", 2100, [("Master bedroom", "master_bedroom", 15, 13), ("Bedroom 2", "bedroom", 12, 11), ("Kids bedroom", "kids_bedroom", 11, 10),
                                          ("Parents bedroom", "parents_bedroom", 12, 11), ("Living", "living", 18, 13), ("Drawing", "drawing", 13, 12), ("Dining", "dining", 11, 10),
                                          ("Kitchen", "kitchen", 11, 9), ("Utility", "utility", 7, 4), ("Master washroom", "master_washroom", 9, 6),
                                          ("Common washroom", "common_washroom", 7, 5), ("Powder room", "powder_room", 5, 4), ("Puja", "puja", 6, 4),
                                          ("Balcony", "balcony", 12, 5), ("Foyer", "foyer", 8, 5)]),
    ("PH", "Penthouse", "4 BHK", 3200, [("Master bedroom", "master_bedroom", 18, 14), ("Walk-in wardrobe", "walk_in_wardrobe", 8, 7), ("Bedroom 2", "bedroom", 13, 12),
                                       ("Kids bedroom", "kids_bedroom", 12, 11), ("Guest bedroom", "guest_bedroom", 12, 11), ("Living", "living", 22, 15),
                                       ("Drawing", "drawing", 15, 13), ("Dining", "dining", 13, 11), ("Kitchen", "kitchen", 12, 10), ("Utility", "utility", 8, 5),
                                       ("Study", "study", 11, 10), ("Master washroom", "master_washroom", 10, 7), ("Common washroom", "common_washroom", 8, 5),
                                       ("Powder room", "powder_room", 6, 4), ("Puja", "puja", 6, 5), ("Balcony", "balcony", 12, 5), ("Terrace", "terrace", 24, 14),
                                       ("Servant room", "servant_room", 9, 8), ("Foyer", "foyer", 9, 6)]),
]
STACKS_AD = {"01": "2A", "02": "3C", "03": "3D", "04": "2A"}
STACKS_EH = {"01": "2B", "02": "3C", "03": "4E", "04": "2B"}
FACING = ["East", "West", "North", "South", "North-East", "South-West"]
HOLD = ("PH", "royal-1", "terrace")


async def migrate_aranya(sid):
    i = 0
    async for lay in db.layouts.find({"site_id": None}, {"_id": 0}).sort("key", 1):
        bump = int(lay["bhk"][0]) - 3
        c = CARPET.get(lay["bhk"], 1200) + 35 * (i % 7)
        i += 1
        await db.layouts.update_one({"id": lay["id"]}, {"$set": {"site_id": sid, "code": lay["key"], "carpet_sqft": c, "super_sqft": round(c * 1.32 / 10) * 10}})
    async for lay in db.layouts.find({"site_id": sid, "facing": None}, {"_id": 0, "id": 1}).sort("key", 1):
        await db.layouts.update_one({"id": lay["id"]}, {"$set": {"facing": FACING[i % 4], "ceiling_ft": 10}})
        i += 1
        async for r in db.layout_revs.find({"layout_id": lay["id"]}, {"_id": 0, "id": 1, "rooms": 1}):
            for x in r["rooms"]:
                if not x.get("area_type"):
                    a = AREA_OF.get(x["id"], "bedroom")
                    L, W = AT[a][3]
                    x["area_type"] = a
                    x["size"] = {"L": L + (bump if a in BIG else 0), "W": W + (bump if a in BIG else 0), "unit": "ft"}
            await db.layout_revs.update_one({"id": r["id"]}, {"$set": {"rooms": r["rooms"]}})


async def approve_for_styles():
    rb = await db.rate_books.find_one({"version": 1}, {"_id": 0, "data.ceiling.designs": 1})
    lvl = {d["key"]: d["level"] for d in rb["data"]["ceiling"]["designs"]}
    fams = sorted({f for slots in RECIPES.values() for s in slots for f in s["families"]})
    for fam in fams:
        items = [i async for i in db.items.find({"family": fam, "hero_asset": {"$ne": None}}, {"_id": 0, "key": 1, "approved_themes": 1}).sort("key", 1)]
        seen = {"minimal": 0, "modern": 0, "royal": 0}
        for idx, it in enumerate(items):
            theme = lvl.get(it["key"]) if fam == "falseceiling" else ["minimal", "modern", "royal"][idx % 3]
            if not theme or seen[theme] >= 6 or it["key"] == "sofas:1":
                continue
            seen[theme] += 1
            if theme in (it.get("approved_themes") or []):
                continue
            themes = sorted(set(it.get("approved_themes") or []) | {theme})
            await db.items.update_one({"key": it["key"]}, {"$set": {"approved_themes": themes, "theme": ", ".join(themes), "status": "approved",
                                                                    f"approvals.{theme}": {"by": "seed", "at": now_iso(), "note": "Phase 4B room-style seed"}}})


async def seed_recipes():
    areas = {a["code"]: a async for a in db.area_types.find({}, {"_id": 0})}
    for sty in await styles_of():
        for ai, (area, recipe) in enumerate(RECIPES.items()):
            rid = f"{sty['id']}:{area}"
            if await db.room_styles.find_one({"id": rid}, {"_id": 1}):
                continue
            slots = []
            for si, s in enumerate(recipe):
                s = {**s, "included": None}
                ok, _ = await eligible(slot_q(s, areas[area]), sty["theme"])
                if ok:
                    s["included"] = {"item_key": ok[(sty["order"] - 1 + (0 if si == 0 else si * 2 + ai)) % len(ok)]["key"], "variant_id": None}
                slots.append(s)
            await db.room_styles.insert_one({"id": rid, "style_id": sty["id"], "theme": sty["theme"], "area_type": area, "version": 1, "slots": slots, "cover_asset": None,
                                             "updated_by": "seed", "updated_at": now_iso(), "test_only": True})


async def looks_for(sid, hold=None):
    sts = await styles_of()
    ctx = {s["id"]: await gen_context(s) for s in sts}
    async for lay in db.layouts.find({"site_id": sid, "variant_of": None}, {"_id": 0}).sort("key", 1):
        lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
        for st in sts:
            res = await generate_look(lay, lr, st, "seed", ctx[st["id"]])
            if res["result"] != "created":
                continue
            p = await db.packages.find_one({"id": res["package_id"]}, {"_id": 0})
            r = await ensure_draft(p, "seed")
            if hold and (lay.get("code"), st["id"]) == hold[:2]:
                for room in r["rooms"]:
                    if room.get("area_type") == hold[2]:
                        for s in room["slots"]:
                            if s.get("required"):
                                s.update({"included": None, "overridden": True})
                await db.package_revs.update_one({"id": r["id"], "status": "draft"}, {"$set": {"rooms": r["rooms"]}})
                continue
            if not reasons_of(r, {x["id"]: x for x in lr["rooms"]}):
                await activate_rev(r, "seed")


async def fit_sizes(sid):
    async for lay in db.layouts.find({"site_id": sid, "test_only": True, "carpet_sqft": {"$ne": None}}, {"_id": 0}):
        async for r in db.layout_revs.find({"layout_id": lay["id"]}, {"_id": 0, "id": 1, "rooms": 1}):
            tot = sum((x.get("size") or {}).get("L", 0) * (x.get("size") or {}).get("W", 0) for x in r["rooms"])
            if tot and abs(tot - lay["carpet_sqft"]) / lay["carpet_sqft"] > 0.08:
                k = (lay["carpet_sqft"] * 0.96 / tot) ** 0.5
                for x in r["rooms"]:
                    x["size"] = {**x["size"], "L": round(x["size"]["L"] * k * 2) / 2, "W": round(x["size"]["W"] * k * 2) / 2}
                await db.layout_revs.update_one({"id": r["id"]}, {"$set": {"rooms": r["rooms"]}})


async def cleanup_rev1():
    gm = await db.sites.find_one({"name": "Green Meadows"}, {"_id": 0})
    if gm and not await db.projects.find_one({"site_id": gm["id"]}, {"_id": 1}):
        lids = await db.layouts.distinct("id", {"site_id": gm["id"]})
        pids = await db.packages.distinct("id", {"layout_id": {"$in": lids}})
        await db.package_revs.delete_many({"package_id": {"$in": pids}})
        await db.packages.delete_many({"id": {"$in": pids}})
        await db.layout_revs.delete_many({"layout_id": {"$in": lids}})
        await db.layouts.delete_many({"id": {"$in": lids}})
        for c in (db.units, db.floors, db.towers):
            await c.delete_many({"site_id": gm["id"]})
        await db.sites.delete_one({"id": gm["id"]})
    await db.room_styles.delete_many({"style_id": None})
    await db.mapping_rules.delete_many({})
    pids = await db.package_revs.distinct("package_id", {"rev": 1, "generated_from": "room styles", "created_by": "seed"})
    pids = [p for p in pids if not await db.projects.find_one({"package_rev_id": {"$in": await db.package_revs.distinct("id", {"package_id": p})}}, {"_id": 1})]
    await db.package_revs.delete_many({"package_id": {"$in": pids}})
    await db.packages.delete_many({"id": {"$in": pids}})
    async for p in db.packages.find({"style_no": None}, {"_id": 0, "id": 1, "theme": 1}):
        await db.packages.update_one({"id": p["id"]}, {"$set": {"style_no": 1, "style_id": f"{p['theme']}-1"}})


async def aranya_masters(sid):
    await db.sites.update_one({"id": sid, "developer": None}, {"$set": {"developer": "Aranya Developers (test)", "address": "Baner–Balewadi Road", "pin": "411045",
                                                                       "possession": {"status": "Ready to move", "date": "2025-06"}, "status": "Active", "cover_asset": None, "brochure_asset": None}})
    codes = {x["id"]: x.get("code", x["key"]) async for x in db.layouts.find({"site_id": sid}, {"id": 1, "code": 1, "key": 1})}
    async for t in db.towers.find({"site_id": sid, "master": None}, {"_id": 0}):
        fl = {f["id"]: f["label"] async for f in db.floors.find({"tower_id": t["id"]}, {"id": 1, "label": 1})}
        votes = {}
        async for u in db.units.find({"tower_id": t["id"]}, {"_id": 0, "id": 1, "number": 1, "floor_id": 1, "layout_id": 1}):
            lab = fl.get(u["floor_id"], "")
            await db.units.update_one({"id": u["id"]}, {"$set": {"stack": u["number"][-2:], "floor": int(lab) if lab.isdigit() else None, "status": "Available"}})
            if lab.isdigit() and u.get("layout_id"):
                votes.setdefault(u["number"][-2:], {}).setdefault(codes[u["layout_id"]], 0)
                votes[u["number"][-2:]][codes[u["layout_id"]]] += 1
        stacks = {k: max(v, key=v.get) for k, v in sorted(votes.items())}
        await db.towers.update_one({"id": t["id"]}, {"$set": {"name": f"Tower {t['code']}", "master": {
            "ground": True, "floor_from": 1, "floor_to": 22, "skip": [], "special": [{"label": "UG", "after": 0}, {"label": "Ref", "after": 11}], "flats_per_floor": 7,
            "pattern": "{floor}{flat:02}", "stacks": stacks, "top_floor_type": None, "inferred": True,
            "note": "Inferred from existing flats (stack = most common flat type); G, UG and Ref carry flats in the imported data — review before regenerating"}}})


async def seed_green_meadows():
    s = await db.sites.find_one({"name": "Green Meadows"}, {"_id": 0})
    if s:
        return s["id"]
    s = {"id": uid(), "kind": "development", "name": "Green Meadows", "aliases": ["GM", "Meadows"], "city": "Pune", "developer": "Meadow Homes (test)", "address": "Wakad",
         "pin": "411057", "possession": {"status": "Under construction", "date": "2027-03"}, "status": "Active", "cover_asset": None, "brochure_asset": None,
         "test_only": True, "created_at": now_iso()}
    await db.sites.insert_one(dict(s))
    for i, (code, name, bhk, carpet, rooms) in enumerate(GM_TYPES):
        rs = [{"name": n, "area_type": a, "L": L, "W": W, "prefix": AT[a][2]} for n, a, L, W in rooms]
        await create_flat_type_doc(s, code, name, bhk, carpet, round(carpet * 1.3 / 10) * 10, rs, "seed", True, FACING[i], 10.5 if code == "PH" else 10)
    for code, name, floors in GM_BLOCKS:
        await tower_apply(s, {"code": code, "name": name, "ground": False, "floor_from": 1, "floor_to": floors, "skip": [], "special": [], "flats_per_floor": 4,
                              "pattern": "{floor}{flat:02}", "stacks": STACKS_AD if code in "ABCD" else STACKS_EH, "top_floor_type": "PH" if code in "AB" else None,
                              "confirm": True}, "seed")
    return s["id"]


async def repair_revs():
    async for p in db.packages.find({"draft_rev": {"$ne": None}}, {"_id": 0, "id": 1, "draft_rev": 1}):
        if not await db.package_revs.find_one({"package_id": p["id"], "rev": p["draft_rev"], "status": "draft"}, {"_id": 1}):
            await db.packages.update_one({"id": p["id"]}, {"$set": {"draft_rev": None}})
    try:
        await db.package_revs.create_index([("package_id", 1), ("rev", 1)], unique=True)
    except Exception:  # noqa: BLE001
        pass


async def seed_phase4b():
    await repair_revs()
    await ensure_area_types()
    await ensure_styles()
    await db.themes.update_one({"code": "royal", "label": "Royal"}, {"$set": {"label": "Luxe"}})
    if await db.seed_marks.find_one({"id": "phase4b2"}, {"_id": 1}):
        return
    aranya = await db.sites.find_one({"name": "Aranya Heights"}, {"_id": 0, "id": 1})
    if not aranya:
        return
    await cleanup_rev1()
    await migrate_aranya(aranya["id"])
    await aranya_masters(aranya["id"])
    await fit_sizes(aranya["id"])
    await approve_for_styles()
    await seed_recipes()
    await looks_for(aranya["id"])
    gid = await seed_green_meadows()
    await fit_sizes(gid)
    await looks_for(gid, HOLD)
    await db.seed_marks.insert_one({"id": "phase4b2", "at": now_iso()})
