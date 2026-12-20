"""Phase-4 test-only seed: Aranya Heights (528 units), 25 layouts, L05 rev 2 rooms, standalone sites, themes, L05 packages."""
import re

from core import db, now_iso
from sites import uid

THEMES = [("minimal", "Minimal", "Quiet, pale timber and linen; nothing extra."), ("modern", "Modern", "Clean lines, warm neutrals, one bold material per room."),
          ("royal", "Luxe", "Rich veneers, brass accents and layered textures.")]
BR_NAMES = ["Main bedroom", "Bedroom 02", "Parents", "Children", "Guest"]
BHK = {**{f"L{i:02d}": "2 BHK" for i in range(1, 5)}, "L05": "5 BHK", **{f"L{i:02d}": "3 BHK" for i in range(6, 13)},
       **{f"L{i:02d}": "4 BHK" for i in range(13, 20)}, **{f"L{i:02d}": "5 BHK" for i in range(20, 26)}}
FLOORS = ["G", "UG", *[str(i) for i in range(1, 12)], "Ref", *[str(i) for i in range(12, 23)]]
MAT = [("timber", r"oak|walnut|teak|wood|timber|veneer|cane|rattan|bamboo|ash|mango|sheesham"), ("stone", r"marble|quartz|granite|stone|terrazzo"),
       ("metal", r"steel|brass|iron|metal|chrome"), ("lacquer", r"lacquer|acrylic|\bpu\b|gloss|paint"), ("fabric", r"boucl|velvet|linen|fabric|leather|wool|cotton"),
       ("laminate", r"laminate|matte|melamine|board")]
WIDTHS = [1800, 1650, 2400, 1500, 1800, 2100, 1750]
HANDS = ["left", "right", "either"]
# room kind → slots: (id, name, families, required, count, unit, kind, extra)
SLOTS = {
    "bed": [("bed", "Bed", ["bframe", "beds"], True, 1, "piece", "Supplied", {}), ("side-tables", "Side tables", ["bedside"], False, 1, "pair", "Supplied", {}),
            ("wardrobe", "Wardrobe", ["wardrobes", "loftwardrobes"], True, 1, "piece", "Supplied", {"constraints": {"width_mm": 1800, "tolerance_mm": 300, "materials": ["timber", "laminate", "lacquer"]}})],
    "LIV": [("sofa", "Sofa", ["sofas"], True, 1, "set", "Supplied", {"pieces_per_set": 2}), ("coffee", "Coffee table", ["coffee"], False, 1, "piece", "Supplied", {}),
            ("tv", "TV & media wall", ["media"], True, 1, "piece", "Supplied", {})],
    "DRW": [("console", "Console", ["consoles"], False, 1, "piece", "Supplied", {}), ("chairs", "Accent chairs", ["chair"], False, 2, "piece", "Supplied", {}),
            ("display", "Display cabinet", ["display"], False, 1, "piece", "Optional", {})],
    "DIN": [("dining", "Dining set", ["dining"], True, 1, "set", "Supplied", {"pieces_per_set": 7}), ("crockery", "Crockery unit", ["crockery"], False, 1, "piece", "Supplied", {})],
    "KIT": [("kitchen", "Kitchen run", ["kitchenrun"], True, 1, "set", "Supplied", {"components": ["Under-sink cabinet", "Hob cut-out panel", "Loft shutters"]}),
            ("pantry", "Tall pantry", ["pantry"], False, 1, "piece", "Optional", {})],
    "bath": [("vanity", "Vanity", ["bathvanity"], True, 1, "piece", "Supplied", {}), ("mirror", "Mirror cabinet", ["bathmirror"], False, 1, "piece", "Supplied", {})],
    "PUJ": [("mandir", "Mandir", ["mandir"], True, 1, "piece", "Supplied", {})],
    "UTL": [("utility", "Utility cabinet", ["utilitycabinet"], False, 1, "piece", "Supplied", {})],
    "BAL": [("balcony", "Balcony seating", ["balcony"], False, 1, "set", "Supplied", {"pieces_per_set": 3})],
    "FOY": [("shoe", "Shoe cabinet", ["shoe"], True, 1, "piece", "Supplied", {}), ("bench", "Accent bench (extra)", ["benches"], False, 1, "piece", "Optional", {"empty_extra": True})],
}


def kind(rid):
    return "bed" if rid.startswith("BR") else "bath" if rid.startswith("BA") else rid


def rooms_for(bhk, fixture=None):
    if fixture:
        ids = list(fixture.items())
    else:
        n = int(bhk[0])
        ids = [(f"BR{i:02d}", BR_NAMES[i - 1]) for i in range(1, n + 1)] + [("LIV", "Living"), ("DIN", "Dining"), ("KIT", "Kitchen"), ("BA01", "Washroom 01")]
        ids += [("BA02", "Washroom 02")] if n >= 3 else []
        ids += [("DRW", "Drawing"), ("UTL", "Utility")] if n >= 4 else []
        ids += [("PUJ", "Puja"), ("BAL", "Balcony"), ("FOY", "Foyer")]
    cols = 5
    out = []
    for i, (rid, name) in enumerate(ids):
        cx, cy = i % cols, i // cols
        x0, y0, w, h = 0.02 + cx * 0.196, 0.03 + cy * 0.32, 0.18, 0.29
        out.append({"id": rid, "name": name, "display_name": name, "kind": kind(rid), "tour_order": i + 1, "in_scope_default": True,
                    "outline": [{"x": round(x0, 4), "y": round(y0, 4)}, {"x": round(x0 + w, 4), "y": round(y0, 4)}, {"x": round(x0 + w, 4), "y": round(y0 + h, 4)}, {"x": round(x0, 4), "y": round(y0 + h, 4)}],
                    "pin": {"x": round(x0 + w / 2, 4), "y": round(y0 + h / 2, 4)}})
    return out


def material(finish):
    f = (finish or "").lower()
    return next((m for m, rx in MAT if re.search(rx, f)), "laminate")


async def seed_phase4():
    import fresh1
    if await fresh1.blocked() or await db.sites.find_one({"name": "Aranya Heights"}, {"_id": 1}):  # FRESH1: demo societies never come back after a Fresh start
        return
    for i, (code, label, note) in enumerate(THEMES):
        await db.themes.update_one({"code": code}, {"$setOnInsert": {"code": code, "label": label, "note": note, "cover_asset": None, "hidden_draft": False, "order": i}}, upsert=True)
    from importers.legacy import build
    fx = build().get("fixtures", {}).get("home")
    if not fx:
        return
    lay_ids = {}
    for key, bhk in BHK.items():
        lid = uid()
        lay_ids[key] = lid
        cur = 2 if key == fx["layout"] else 1
        await db.layouts.insert_one({"id": lid, "key": key, "bhk": bhk, "name": f"Aranya {bhk} — {key}", "variant_of": None, "current_rev": cur, "test_only": True, "created_at": now_iso()})
        for rev in range(1, cur + 1):
            rooms = rooms_for(bhk, fx["rooms"] if key == fx["layout"] else None)
            walls = [{"id": "W01", "label": "Living / dining partition", "rooms": ["LIV", "DIN"], "variances": []}] if key == fx["layout"] and rev == 2 else []
            await db.layout_revs.insert_one({"id": uid(), "layout_id": lid, "rev": rev, "status": "Provisional", "rooms": rooms, "walls": walls, "measurements": [],
                                             "plan": {"source": "Generated plan (seed)", "asset_id": None, "orientation": "North up"}, "created_by": "seed", "created_at": now_iso()})
    sid = uid()
    await db.sites.insert_one({"id": sid, "kind": "development", "name": "Aranya Heights", "aliases": ["Aranya", "AH"], "city": "Pune", "test_only": True, "created_at": now_iso()})
    others = [k for k in BHK if k != fx["layout"]]
    units = []
    for ti, t in enumerate(["A", "B", "C"]):
        tid = uid()
        await db.towers.insert_one({"id": tid, "site_id": sid, "code": t, "name": f"Tower {t}"})
        for seq, fl in enumerate(FLOORS):
            fid = uid()
            await db.floors.insert_one({"id": fid, "site_id": sid, "tower_id": tid, "label": fl, "seq": seq, "kind": "refuge" if fl == "Ref" else "residential"})
            n = {"G": 8, "UG": 8, "Ref": 6}.get(fl, 7)
            for k in range(1, n + 1):
                num = f"{int(fl):02d}{k:02d}" if fl.isdigit() else f"{fl}{k:02d}"
                label = f"{t}-{int(num)}" if num.isdigit() else f"{t}-{num}"
                lk = None
                if fl.isdigit():
                    lk = fx["layout"] if (t == "B" and k == 2) else others[(k - 1 + 7 * ti + int(fl)) % len(others)]
                units.append({"id": uid(), "site_id": sid, "tower_id": tid, "floor_id": fid, "number": num, "label": label,
                              "layout_id": lay_ids.get(lk), "layout_rev": (2 if lk == fx["layout"] else 1) if lk else None,
                              "mirrored": False, "altered": False, "verified": True, "test_only": True})
    await db.units.insert_many(units)
    for kind_, name in (("house", "Sharma Residence"), ("office", "Northline Advisory")):
        s2 = uid()
        await db.sites.insert_one({"id": s2, "kind": kind_, "name": name, "aliases": [], "city": "Pune", "test_only": True, "created_at": now_iso()})
        await db.units.insert_one({"id": uid(), "site_id": s2, "tower_id": None, "floor_id": None, "number": None, "label": name, "layout_id": None,
                                   "layout_rev": None, "mirrored": False, "altered": False, "verified": True, "test_only": True})
    await seed_packages(lay_ids[fx["layout"]], fx["layout"])


async def seed_packages(lid, key):
    from packages import eligible, new_package
    from sites import get_rev
    fams = {f for slots in SLOTS.values() for s in slots for f in s[2]}
    gi = 0
    for fam in sorted(fams):
        items = [i async for i in db.items.find({"family": fam}, {"_id": 0, "key": 1, "finish": 1, "approved_themes": 1}).sort("key", 1)]
        for idx, it in enumerate(items):
            spec = {"key": it["key"], "material": material(it.get("finish")), "hand": HANDS[gi % 3] if fam in ("wardrobes", "loftwardrobes", "kitchenrun") else "either",
                    "width_mm": WIDTHS[gi % len(WIDTHS)], "source": "seed (test-only planning spec)"}
            gi += 1
            await db.design_specs.update_one({"key": it["key"]}, {"$set": spec}, upsert=True)
            theme = ["minimal", "modern", "royal"][idx % 3]
            if idx // 3 < 6 and it["key"] != "sofas:1":
                themes = sorted(set(it.get("approved_themes") or []) | {theme})
                await db.items.update_one({"key": it["key"]}, {"$set": {"approved_themes": themes, "theme": ", ".join(themes), "status": "approved",
                                                                        f"approvals.{theme}": {"by": "seed", "at": now_iso(), "note": "Phase 4 package seed"}}})
    lay, lr = await get_rev(key)
    for theme in ("minimal", "modern", "royal"):
        pid = await new_package(lay, lr, theme, "seed")
        r = await db.package_revs.find_one({"package_id": pid, "rev": 1}, {"_id": 0})
        for room in r["rooms"]:
            slots, spots = [], []
            for (sid, name, families, req, count, unit, kd, extra) in SLOTS[kind(room["room_id"])]:
                s = {"id": sid, "name": name, "families": families, "required": req, "included": None, "count": count, "unit": unit, "pieces_per_set": extra.get("pieces_per_set", 1),
                     "constraints": dict(extra.get("constraints", {})), "empty_extra": extra.get("empty_extra", False), "components": extra.get("components", []), "kind": kd}
                if sid == "wardrobe" and room["room_id"] == "BR01":
                    s["constraints"]["hand"] = "left"
                if not s["empty_extra"]:
                    ok, _ = await eligible(s, theme)
                    if not ok and s["constraints"]:
                        s["constraints"] = {"width_mm": s["constraints"].get("width_mm"), "tolerance_mm": 900}
                        ok, _ = await eligible(s, theme)
                    if ok:
                        s["included"] = {"item_key": ok[0]["key"], "variant_id": None}
                slots.append(s)
            for i, s in enumerate(slots):
                spots.append({"id": f"h{i + 1}", "x": round(0.18 + 0.64 * i / max(1, len(slots) - 1), 4) if len(slots) > 1 else 0.5, "y": 0.62, "label": s["name"], "slot_id": s["id"], "kind": s["kind"]})
            if room["room_id"] == "LIV":
                spots.append({"id": "deco", "x": 0.5, "y": 0.35, "label": "Cushions & throws (styling props)", "slot_id": None, "kind": "Decorative"})
            first = next((s["included"]["item_key"] for s in slots if s.get("included")), None)
            hero = (await db.items.find_one({"key": first}, {"hero_asset": 1}) or {}).get("hero_asset") if first else None
            room.update({"slots": slots, "hotspots": spots, "scene_asset": hero, "rationale": f"{room['name']}: {dict((c, n) for c, _, n in THEMES)[theme]}",
                         "angles": [{"asset_id": hero, "label": "Hero", "camera_match": True}] if hero else []})
        await db.package_revs.update_one({"id": r["id"]}, {"$set": {"rooms": r["rooms"], "status": "active", "activated_by": "seed", "activated_at": now_iso()}})
        await db.packages.update_one({"id": pid}, {"$set": {"active_rev": 1, "draft_rev": None}})
