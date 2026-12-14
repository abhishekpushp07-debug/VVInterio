"""Pure price-calculator engine. Money in integer paise; rates as {"low","high"} paise per unit."""
import copy
import math
from decimal import ROUND_HALF_UP, Decimal

from core import AppError

LEVELS = ["minimal", "modern", "royal"]
LEVEL_META = {"minimal": ("Minimal", "Essentials"), "modern": ("Modern", "Premium"), "royal": ("Luxe", "Luxury")}
DISCLAIMER = "Indicative estimate — not a quotation. Final price after site measurement."


def R(lo, hi):
    return {"low": lo * 100, "high": hi * 100}


def lv(a, b, c):
    return {"minimal": R(*a), "modern": R(*b), "royal": R(*c)}


def item(key, name, unit, a, b, c):
    return {"key": key, "name": name, "unit": unit, "rates": lv(a, b, c)}


STARTER = {
    "currency": "INR", "money_unit": "paise", "gst_pct": 18, "contingency_pct_default": 0, "contingency_pct_max": 20,
    "round_to_paise": 100000, "default_city": "pune",
    "levels": [{"key": k, "theme": LEVEL_META[k][0], "word": LEVEL_META[k][1]} for k in LEVELS],
    "cities": [{"key": "pune", "name": "Pune", "factor_pct": 100}, {"key": "mumbai", "name": "Mumbai", "factor_pct": 115},
               {"key": "bengaluru", "name": "Bengaluru", "factor_pct": 108}, {"key": "delhi-ncr", "name": "Delhi NCR", "factor_pct": 110},
               {"key": "hyderabad", "name": "Hyderabad", "factor_pct": 102}, {"key": "chennai", "name": "Chennai", "factor_pct": 104},
               {"key": "ahmedabad", "name": "Ahmedabad", "factor_pct": 95}, {"key": "kolkata", "name": "Kolkata", "factor_pct": 98},
               {"key": "nashik", "name": "Nashik", "factor_pct": 92}, {"key": "other", "name": "Other city", "factor_pct": 100}],
    "kitchen": {
        "assumptions": {"base_sqft_per_rft": 2.75, "wall_unit_ratio": 0.8, "wall_sqft_per_rft": 2.25, "loft_sqft_per_rft": 1.5,
                        "tall_unit_sqft": 14, "backsplash_height_ft": 2, "island_default_ft": 6, "loft_rate_pct": 70,
                        "wall_min_ft": 3, "wall_max_ft": 30},
        "shutter": lv((1350, 1800), (2000, 2800), (2900, 3800)),
        "countertop": lv((300, 450), (500, 750), (800, 1200)),
        "countertop_names": {"minimal": "Granite", "modern": "Quartz", "royal": "Premium quartz / marble"},
        "accessories": [item("cutlery", "Cutlery organiser", "piece", (1500, 2500), (3000, 4500), (5000, 8000)),
                        item("tandem", "Tandem drawer", "piece", (3500, 5000), (6000, 9000), (10000, 15000)),
                        item("carousel", "Corner carousel", "piece", (6000, 9000), (12000, 18000), (22000, 32000)),
                        item("bottle", "Bottle pull-out", "piece", (3500, 5500), (7000, 10000), (12000, 18000)),
                        item("pantry", "Tall pantry pull-out", "piece", (15000, 22000), (28000, 40000), (45000, 65000)),
                        item("wicker", "Wicker basket", "piece", (2500, 4000), (4500, 6500), (7000, 10000))],
        "appliances": [item("chimney", "Chimney", "piece", (12000, 18000), (22000, 35000), (40000, 70000)),
                       item("hob", "Built-in hob", "piece", (8000, 14000), (18000, 30000), (35000, 60000)),
                       item("oven", "Built-in oven", "piece", (25000, 35000), (40000, 60000), (70000, 110000)),
                       item("dishwasher", "Dishwasher", "piece", (32000, 42000), (45000, 65000), (75000, 120000))],
        "services": [item("plumbing", "Plumbing point", "piece", (1500, 2500), (2000, 3000), (2500, 3500)),
                     item("electrical", "Electrical point", "piece", (800, 1200), (1000, 1500), (1400, 2000)),
                     item("backsplash", "Backsplash tiling", "sq ft", (120, 180), (200, 320), (350, 600))],
    },
    "wardrobe": {
        "assumptions": {"height_default_ft": 7, "height_ceiling_ft": 8, "loft_height_ft": 2, "sliding_pct": 112,
                        "walkin_factor": 1.6, "loft_rate_pct": 70, "width_min_ft": 2, "width_max_ft": 20},
        "shutter": lv((1000, 1400), (1800, 2400), (2500, 3200)),
        "core_factor_pct": {"mdf": 90, "hdhmr": 100, "bwp": 112},
        "finish_factor_pct": {"laminate": 100, "membrane": 105, "acrylic": 115, "pu": 130, "veneer": 135, "glass": 140},
        "defaults": {"minimal": {"core": "hdhmr", "finish": "laminate"}, "modern": {"core": "bwp", "finish": "acrylic"},
                     "royal": {"core": "bwp", "finish": "pu"}},
        "accessories": [item("drawer", "Internal drawer", "piece", (2500, 3500), (4000, 6000), (7000, 10000)),
                        item("trouser", "Trouser pull-out", "piece", (3000, 4500), (5000, 7500), (8500, 12000)),
                        item("jewellery", "Jewellery tray", "piece", (2500, 3500), (4500, 6500), (8000, 12000)),
                        item("mirror", "Mirror shutter", "piece", (5000, 7000), (8000, 12000), (14000, 20000)),
                        item("profile_light", "Profile lighting", "piece", (3000, 4500), (5500, 8000), (9000, 14000))],
        "room_items": [item("bed_queen", "Queen bed with storage", "piece", (25000, 35000), (45000, 65000), (80000, 120000)),
                       item("bed_king", "King bed with storage", "piece", (30000, 42000), (55000, 80000), (95000, 140000)),
                       item("side_tables", "Side tables (pair)", "pair", (8000, 12000), (15000, 22000), (28000, 42000)),
                       item("dresser", "Dresser", "piece", (12000, 18000), (22000, 32000), (38000, 55000)),
                       item("study_table", "Study table", "piece", (10000, 15000), (18000, 26000), (30000, 45000))],
    },
    "tv_unit": lv((900, 1200), (1300, 1600), (1600, 1900)),
    "paint": {"rates": lv((14, 22), (24, 36), (38, 58)), "wall_height_ft": 10, "openings_factor": 0.85},
    "living": {
        "tv_heights_ft": {"low": 2, "wall_panel": 7, "full_wall": 9}, "crockery_height_ft": 7, "shoe_height_ft": 3.5,
        "crockery": lv((1100, 1500), (1700, 2300), (2400, 3100)), "shoe": lv((1000, 1400), (1600, 2100), (2300, 3000)),
        "puja": {"small": lv((15000, 25000), (30000, 45000), (55000, 80000)), "medium": lv((25000, 40000), (50000, 70000), (90000, 130000)),
                 "large": lv((45000, 65000), (80000, 110000), (140000, 200000))},
        "panelling": lv((250, 450), (600, 900), (1100, 1800)),
        "lighting_point": lv((1200, 1800), (2000, 3000), (3500, 5500)),
        "loose": [item("sofa_3_2", "Sofa set 3+2", "set", (45000, 70000), (90000, 140000), (180000, 300000)),
                  item("sofa_3_1_1", "Sofa set 3+1+1", "set", (50000, 75000), (95000, 150000), (190000, 320000)),
                  item("sofa_l", "L-shaped sofa", "set", (55000, 85000), (110000, 170000), (210000, 350000)),
                  item("coffee_table", "Coffee table", "piece", (8000, 14000), (18000, 30000), (35000, 60000)),
                  item("dining_4", "Dining table 4-seater", "set", (25000, 40000), (45000, 70000), (85000, 130000)),
                  item("dining_6", "Dining table 6-seater", "set", (35000, 55000), (60000, 95000), (110000, 170000)),
                  item("dining_8", "Dining table 8-seater", "set", (50000, 75000), (85000, 130000), (150000, 230000))],
    },
    "ceiling": {"tier_level": {"Premium": "minimal", "Luxury": "modern", "Platinum": "royal"},
                "levels": lv((85, 155), (405, 525), (1383, 1918)), "designs": []},
    "vanity": lv((12000, 18000), (22000, 32000), (38000, 55000)),
    "balcony": lv((150, 250), (300, 450), (550, 800)),
    "full_home": {
        "carpet_default": {"1": 550, "2": 900, "3": 1300, "4": 1800, "5": 2500}, "carpet_min": 250, "carpet_max": 10000,
        "room_share_pct": {"living": 16, "dining": 8, "kitchen": 8, "bedroom": 12, "foyer": 3, "balcony": 4},
        "reference_area_sqft": {"living": 224, "dining": 100, "kitchen": 80, "bedroom": 144, "foyer": 48},
        "rule": "Area- and length-based quantities of each room's default design are multiplied by "
                "(carpet area × room share % ÷ reference area), rounded to 2 decimals. Per-piece items are not scaled. "
                "Balcony quantity = carpet area × balcony share %. Bathrooms = one vanity each.",
        "defaults": {
            "living": {"L": 14, "W": 16, "tv_style": "wall_panel", "tv_width": 8, "false_ceiling": True, "paint": True, "lighting_points": 6},
            "dining": {"L": 10, "W": 10, "crockery_width": 4, "false_ceiling": True, "paint": True},
            "kitchen": {"shape": "l", "walls": {"a": 10, "b": 8}, "loft": True, "tall_units": 1, "countertop": True},
            "bedroom": {"wardrobe_type": "swing", "width": 7, "height": "standard", "loft": True, "L": 12, "W": 12,
                        "false_ceiling": True, "paint": True},
            "foyer": {"shoe_width": 4, "L": 6, "W": 8, "paint": True},
            "puja": {"size": "medium"},
        },
    },
    "included": {
        "kitchen": ["Modular base and wall cabinets", "Shutters with soft-close hinges and channels", "Delivery and installation"],
        "wardrobe": ["Wardrobe carcass, shutters and hardware", "Delivery and installation"],
        "living": ["Selected units built and installed", "Delivery and installation"],
        "ceiling": ["Gypsum / POP ceiling system with framework", "Installation"],
        "full_home": ["Selected rooms as listed", "Delivery and installation"],
    },
    "not_included": ["Civil work and demolition", "Electrical and plumbing changes", "Flooring", "Light fixtures and fans",
                     "Appliances", "Loose furniture", "Painting", "False ceiling", "Accessories"],
}


def median_range(designs, level):
    xs = [d for d in designs if d["level"] == level]
    if not xs:
        return None
    lows, highs = sorted(d["low"] for d in xs), sorted(d["high"] for d in xs)
    mid = lambda a: a[len(a) // 2] if len(a) % 2 else (a[len(a) // 2 - 1] + a[len(a) // 2]) // 2
    return {"low": mid(lows), "high": mid(highs)}


def starter_with_ceiling(designs):
    data = copy.deepcopy(STARTER)
    data["ceiling"]["designs"] = designs
    for lvl in LEVELS:
        m = median_range(designs, lvl)
        if m:
            data["ceiling"]["levels"][lvl] = m
    return data


def validate_rates(data, path=""):
    bad = []
    if isinstance(data, dict):
        if {"low", "high"} <= set(data):
            if not all(isinstance(data[k], int) and data[k] >= 0 for k in ("low", "high")):
                raise AppError(400, "Rates must be whole paise of zero or more", fields=[path])
            if data["low"] > data["high"]:
                bad.append(path)
        for k, v in data.items():
            bad += validate_rates(v, f"{path}.{k}" if path else k)
    elif isinstance(data, list):
        for i, v in enumerate(data):
            bad += validate_rates(v, f"{path}[{v.get('key', i) if isinstance(v, dict) else i}]")
    return bad


# ---------- engine ----------
def q2(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def line(group, key, name, qty, unit, rate, room=None, scale=None):
    qty = q2(qty)
    out = {"group": group, "key": key, "name": name, "qty": qty, "unit": unit, "rate": dict(rate),
           "amount": {"low": round(qty * rate["low"]), "high": round(qty * rate["high"])}}
    if room:
        out["room"] = room
    if scale:
        out["scale"] = scale
    return out


def pct(rate, p):
    return {"low": rate["low"] * p // 100, "high": rate["high"] * p // 100}


def err(msg, field):
    raise AppError(400, msg, fields=[field])


def num(v, field, lo=None, hi=None, msg=None, default=None):
    if v in (None, ""):
        if default is None:
            err(msg or f"Enter {field}", field)
        return default
    try:
        x = float(v)
    except (TypeError, ValueError):
        err(msg or f"Enter a number for {field}", field)
    if not math.isfinite(x) or (lo is not None and x < lo) or (hi is not None and x > hi):
        err(msg or f"{field} is out of range", field)
    return x


def count(v, field, hi=50):
    x = num(v, field, 0, hi, f"Enter a whole number from 0 to {hi}")
    if x != int(x):
        err(f"Enter a whole number from 0 to {hi}", field)
    return int(x)


def pieces(group, catalogue, chosen, level, room=None):
    out = []
    for it in catalogue:
        n = (chosen or {}).get(it["key"])
        n = 1 if n is True else 0 if n in (None, False, "") else count(n, f"{group.lower()}.{it['key']}")
        if n > 0:
            out.append(line(group, it["key"], it["name"], n, it["unit"], it["rates"][level], room))
    return out


def paint_line(rb, L, W, level, room=None):
    p = rb["paint"]
    area = 2 * (L + W) * p["wall_height_ft"] * p["openings_factor"]
    return line("Painting", "paint", "Wall painting", area, "sq ft", p["rates"][level], room)


def ceiling_line(rb, area, level, design=None, room=None):
    if design:
        return line("False ceiling", "ceiling", f"False ceiling — {design['title']}", area, "sq ft",
                    {"low": design["low"], "high": design["high"]}, room)
    return line("False ceiling", "ceiling", "False ceiling (typical design)", area, "sq ft", rb["ceiling"]["levels"][level], room)


def find_design(rb, key):
    if not key:
        return None
    d = next((x for x in rb["ceiling"]["designs"] if x["key"] == key), None)
    if not d:
        err("Choose a ceiling design from the list", "ceiling_design")
    return d


def kitchen_geom(rb, inp):
    a = rb["kitchen"]["assumptions"]
    shape = inp.get("shape") or "l"
    names = {"straight": ["a"], "l": ["a", "b"], "u": ["a", "b", "c"], "parallel": ["a", "b"]}
    if shape not in names:
        err("Choose a kitchen shape", "shape")
    walls = inp.get("walls") or {}
    msg = f"Enter a wall length between {a['wall_min_ft']} and {a['wall_max_ft']} ft"
    lens = {w: num(walls.get(w), f"wall_{w}", a["wall_min_ft"], a["wall_max_ft"], msg) for w in names[shape]}
    corners = {"l": 1, "u": 2}.get(shape, 0)
    run = sum(lens.values()) - 2 * corners
    island = num(inp.get("island_length"), "island_length", 2, 20, "Enter an island length between 2 and 20 ft", a["island_default_ft"]) if inp.get("island") else 0
    return {"shape": shape, "walls": lens, "corners": corners, "wall_run_rft": q2(run), "island_rft": q2(island),
            "base_run_rft": q2(run + island), "wall_unit_run_rft": q2(run * a["wall_unit_ratio"])}


def kitchen_lines(rb, inp, level, room=None, scale=1):
    k = rb["kitchen"]
    a = k["assumptions"]
    g = kitchen_geom(rb, inp)
    sh = k["shutter"][level]
    s = (lambda x: x * scale)
    out = [line("Cabinetry", "base", "Base cabinets (shutter area)", s(g["base_run_rft"] * a["base_sqft_per_rft"]), "sq ft", sh, room),
           line("Cabinetry", "wall", "Wall units (shutter area)", s(g["wall_unit_run_rft"] * a["wall_sqft_per_rft"]), "sq ft", sh, room)]
    if inp.get("loft"):
        out.append(line("Cabinetry", "loft", f"Loft ({a['loft_rate_pct']}% rate)", s(g["wall_unit_run_rft"] * a["loft_sqft_per_rft"]), "sq ft",
                        pct(sh, a["loft_rate_pct"]), room))
    tall = count(inp.get("tall_units") or 0, "tall_units", 3)
    if tall:
        out.append(line("Cabinetry", "tall", "Tall units", tall * a["tall_unit_sqft"], "sq ft", sh, room))
    if inp.get("countertop", True):
        out.append(line("Countertop", "countertop", f"Countertop — {k['countertop_names'][level]}", s(g["base_run_rft"]), "rft",
                        k["countertop"][level], room))
    out += pieces("Accessories", k["accessories"], inp.get("accessories"), level, room)
    out += pieces("Appliances", k["appliances"], inp.get("appliances"), level, room)
    sv = dict(inp.get("services") or {})
    if sv.pop("backsplash", None):
        bs = next(x for x in k["services"] if x["key"] == "backsplash")
        out.append(line("Services", "backsplash", bs["name"], s(g["wall_run_rft"] * a["backsplash_height_ft"]), "sq ft", bs["rates"][level], room))
    out += pieces("Services", [x for x in k["services"] if x["key"] != "backsplash"], sv, level, room)
    return out, g


def wardrobe_lines(rb, inp, level, picked, room=None, scale=1):
    w = rb["wardrobe"]
    a = w["assumptions"]
    wtype = inp.get("wardrobe_type") or "swing"
    if wtype not in ("swing", "sliding", "walkin"):
        err("Choose Swing, Sliding or Walk-in", "wardrobe_type")
    width = num(inp.get("width"), "width", a["width_min_ft"], a["width_max_ft"],
                f"Enter a width between {a['width_min_ft']} and {a['width_max_ft']} ft")
    height = a["height_ceiling_ft"] if inp.get("height") == "ceiling" else a["height_default_ft"]
    rate = dict(w["shutter"][level])
    note = ""
    if level == picked:
        d = w["defaults"][level]
        core, fin = inp.get("core") or d["core"], inp.get("finish") or d["finish"]
        if core not in w["core_factor_pct"] or fin not in w["finish_factor_pct"]:
            err("Choose a core material and finish from the list", "finish")
        f = Decimal(w["core_factor_pct"][core] * w["finish_factor_pct"][fin]) / Decimal(w["core_factor_pct"][d["core"]] * w["finish_factor_pct"][d["finish"]])
        if f != 1:
            rate = {k: int((Decimal(v) * f).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) for k, v in rate.items()}
            note = f" ({core.upper() if core != 'bwp' else 'BWP'} + {fin})"
    s = (lambda x: x * scale)
    if wtype == "walkin":
        out = [line("Wardrobe", "walkin", f"Walk-in wardrobe{note}", s(width * height * a["walkin_factor"]), "sq ft", rate, room)]
    else:
        area = width * height * (a["sliding_pct"] / 100 if wtype == "sliding" else 1)
        out = [line("Wardrobe", "shutter", f"{'Sliding' if wtype == 'sliding' else 'Swing'} wardrobe{note}", s(area), "sq ft", rate, room)]
    if inp.get("loft"):
        out.append(line("Wardrobe", "loft", f"Wardrobe loft ({a['loft_rate_pct']}% rate)", s(width * a["loft_height_ft"]), "sq ft",
                        pct(rate, a["loft_rate_pct"]), room))
    out += pieces("Accessories", w["accessories"], inp.get("accessories"), level, room)
    bed = inp.get("bed")
    if bed in ("queen", "king"):
        out += pieces("Loose furniture", w["room_items"], {f"bed_{bed}": 1}, level, room)
    out += pieces("Loose furniture", [x for x in w["room_items"] if not x["key"].startswith("bed_")],
                  {k: inp.get(k) for k in ("side_tables", "dresser", "study_table")}, level, room)
    L = num(inp.get("L"), "L", 6, 40, "Enter a room size between 6 and 40 ft", 12)
    W = num(inp.get("W"), "W", 6, 40, "Enter a room size between 6 and 40 ft", 14)
    if inp.get("tv_unit"):
        tw = num(inp.get("tv_width"), "tv_width", 2, 20, "Enter a TV unit width between 2 and 20 ft", 6)
        th = num(inp.get("tv_height"), "tv_height", 1, 10, "Enter a TV unit height between 1 and 10 ft", 2)
        out.append(line("Units", "tv", "TV unit", tw * th, "sq ft", rb["tv_unit"][level], room))
    if inp.get("false_ceiling"):
        out.append(ceiling_line(rb, s(L * W), level, None, room))
    if inp.get("paint"):
        out.append(paint_line(rb, L, W, level, room) if scale == 1 else
                   line("Painting", "paint", "Wall painting", s(2 * (L + W) * rb["paint"]["wall_height_ft"] * rb["paint"]["openings_factor"]), "sq ft", rb["paint"]["rates"][level], room))
    return out


def living_lines(rb, inp, level, room=None, scale=1):
    lv_ = rb["living"]
    L = num(inp.get("L"), "L", 6, 60, "Enter a room size between 6 and 60 ft", 14)
    W = num(inp.get("W"), "W", 6, 60, "Enter a room size between 6 and 60 ft", 18)
    s = (lambda x: x * scale)
    out = []
    if inp.get("tv_style"):
        h = lv_["tv_heights_ft"].get(inp["tv_style"]) or err("Choose a TV unit style", "tv_style")
        tw = num(inp.get("tv_width"), "tv_width", 2, 30, "Enter a TV unit width between 2 and 30 ft")
        out.append(line("Units", "tv", f"TV / media unit — {inp['tv_style'].replace('_', ' ')}", s(tw * h), "sq ft", rb["tv_unit"][level], room))
    if inp.get("crockery_width"):
        cw = num(inp["crockery_width"], "crockery_width", 1, 20, "Enter a crockery unit width between 1 and 20 ft")
        out.append(line("Units", "crockery", "Crockery / display unit", s(cw * lv_["crockery_height_ft"]), "sq ft", lv_["crockery"][level], room))
    if inp.get("shoe_width"):
        sw = num(inp["shoe_width"], "shoe_width", 1, 12, "Enter a shoe unit width between 1 and 12 ft")
        out.append(line("Units", "shoe", "Foyer shoe unit", s(sw * lv_["shoe_height_ft"]), "sq ft", lv_["shoe"][level], room))
    if inp.get("puja") in lv_["puja"]:
        out.append(line("Units", "puja", f"Puja unit — {inp['puja']}", 1, "piece", lv_["puja"][inp["puja"]][level], room))
    if inp.get("panelling"):
        out.append(line("Units", "panelling", "Wall panelling", s(num(inp["panelling"], "panelling", 1, 2000, "Enter panelling area between 1 and 2,000 sq ft")),
                        "sq ft", lv_["panelling"][level], room))
    if inp.get("lighting_points"):
        out.append(line("Services", "lighting", "Lighting points", count(inp["lighting_points"], "lighting_points", 100), "piece",
                        lv_["lighting_point"][level], room))
    if inp.get("false_ceiling"):
        out.append(ceiling_line(rb, s(L * W), level, find_design(rb, inp.get("ceiling_design")) if level == inp.get("_design_level") else None, room))
    if inp.get("paint"):
        out.append(line("Painting", "paint", "Wall painting", s(2 * (L + W) * rb["paint"]["wall_height_ft"] * rb["paint"]["openings_factor"]),
                        "sq ft", rb["paint"]["rates"][level], room))
    out += pieces("Loose furniture", lv_["loose"], inp.get("loose"), level, room)
    return out


def ceiling_flow_lines(rb, inp, level):
    if inp.get("area"):
        area = num(inp["area"], "area", 10, 5000, "Enter a ceiling area between 10 and 5,000 sq ft")
    else:
        area = num(inp.get("L"), "L", 3, 100, "Enter a room size between 3 and 100 ft") * num(inp.get("W"), "W", 3, 100, "Enter a room size between 3 and 100 ft")
    d = find_design(rb, inp.get("ceiling_design"))
    out = [ceiling_line(rb, area, level, d if d and d["level"] == level else None)]
    if inp.get("lighting_points"):
        out.append(line("Services", "lighting", "Cove / spot lighting points", count(inp["lighting_points"], "lighting_points", 200), "piece",
                        rb["living"]["lighting_point"][level]))
    return out, {"area_sqft": q2(area)}


def full_home_rooms(rb, inp):
    fh = rb["full_home"]
    bhk = str(inp.get("bhk") or "2")
    if bhk not in fh["carpet_default"]:
        err("Choose 1, 2, 3, 4 or 5+ BHK", "bhk")
    carpet = num(inp.get("carpet"), "carpet", fh["carpet_min"], fh["carpet_max"],
                 f"Enter a carpet area between {fh['carpet_min']:,} and {fh['carpet_max']:,} sq ft", fh["carpet_default"][bhk])
    on = inp.get("rooms") or {}
    rooms = [r for r in ["living", "dining", "kitchen", *[f"bedroom_{i}" for i in range(1, int(bhk) + 1)], "puja", "foyer", "bathrooms", "balcony"]
             if on.get(r, True)]
    if not rooms:
        err("Pick at least one room", "rooms")
    return bhk, carpet, rooms


ROOM_NAMES = {"living": "Living", "dining": "Dining", "kitchen": "Kitchen", "puja": "Puja", "foyer": "Foyer", "bathrooms": "Bathrooms", "balcony": "Balcony"}


def room_name(r):
    return ROOM_NAMES.get(r) or f"Bedroom {r.split('_')[1]}"


def full_home_lines(rb, inp, level_for):
    fh = rb["full_home"]
    bhk, carpet, rooms = full_home_rooms(rb, inp)
    D = fh["defaults"]
    out = []
    for r in rooms:
        lvl, name = level_for(r), room_name(r)
        kind = "bedroom" if r.startswith("bedroom") else r
        scale = q2(carpet * fh["room_share_pct"][kind] / 100 / fh["reference_area_sqft"][kind]) if kind in fh["reference_area_sqft"] else 1
        if kind == "living":
            ls = living_lines(rb, {**D["living"], "L": D["living"]["L"], "W": D["living"]["W"]}, lvl, name, scale)
        elif kind == "dining":
            ls = living_lines(rb, D["dining"], lvl, name, scale)
        elif kind == "foyer":
            ls = living_lines(rb, D["foyer"], lvl, name, scale)
        elif kind == "kitchen":
            ls, _ = kitchen_lines(rb, D["kitchen"], lvl, name, scale)
        elif kind == "bedroom":
            ls = wardrobe_lines(rb, D["bedroom"], lvl, None, name, scale)
        elif kind == "puja":
            ls = [line("Units", "puja", f"Puja unit — {D['puja']['size']}", 1, "piece", rb["living"]["puja"][D["puja"]["size"]][lvl], name)]
        elif kind == "bathrooms":
            ls = [line("Units", "vanity", "Bathroom vanity", int(bhk), "piece", rb["vanity"][lvl], name)]
        else:
            ls = [line("Units", "balcony", "Balcony deck and planters", carpet * fh["room_share_pct"]["balcony"] / 100, "sq ft", rb["balcony"][lvl], name)]
        for x in ls:
            x["level"] = lvl
            if scale != 1 and x["unit"] in ("sq ft", "rft") and x["key"] != "tall":
                x["scale"] = scale
        out += ls
    return out, {"bhk": bhk, "carpet_sqft": carpet, "rooms": [{"key": r, "name": room_name(r), "level": level_for(r)} for r in rooms]}


def totals(rb, lines, city_pct, cont, gst):
    sub = {k: sum(x["amount"][k] for x in lines) for k in ("low", "high")}
    step = Decimal(rb["round_to_paise"])

    def fin(v):
        x = Decimal(v) * Decimal(city_pct) / 100 * (1 + Decimal(cont) / 100)
        if gst:
            x = x * (1 + Decimal(rb["gst_pct"]) / 100)
        return int((x / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step)
    return sub, {k: fin(v) for k, v in sub.items()}


def included_lists(rb, flow, lines):
    groups = {x["group"] for x in lines}
    inc = list(rb["included"][flow])
    names = {"Countertop": "Countertop", "Accessories": "Accessories", "Appliances": "Appliances", "Loose furniture": "Loose furniture",
             "Painting": "Painting", "False ceiling": "False ceiling", "Services": "Electrical and plumbing points"}
    inc += [v for g, v in names.items() if g in groups and v not in inc]
    exc = [x for x in rb["not_included"] if x not in inc and not (x == "Electrical and plumbing changes" and "Services" in groups)]
    if flow == "ceiling":
        exc = [x for x in exc if x != "False ceiling"]
    return inc, exc


def compute(rb, flow, inp):
    inp = dict(inp or {})
    picked = inp.get("level") if inp.get("level") in LEVELS else "modern"
    city = next((c for c in rb["cities"] if c["key"] == (inp.get("city") or rb["default_city"])), None) or err("Choose a city", "city")
    cont = num(inp.get("contingency"), "contingency", 0, rb["contingency_pct_max"], f"Choose a contingency between 0 and {rb['contingency_pct_max']} %",
               rb["contingency_pct_default"])
    gst = bool(inp.get("gst"))
    quantities, mix = {}, None
    if flow == "ceiling":
        d = find_design(rb, inp.get("ceiling_design"))
        if d:
            picked = d["level"]
    if flow == "living" and inp.get("ceiling_design"):
        d = find_design(rb, inp["ceiling_design"])
        inp["_design_level"] = d["level"]
    if flow not in ("kitchen", "wardrobe", "living", "ceiling", "full_home"):
        err("Choose a calculator", "flow")
    cols = []
    for lvl in LEVELS:
        if flow == "kitchen":
            ls, quantities = kitchen_lines(rb, inp, lvl)
        elif flow == "wardrobe":
            ls = wardrobe_lines(rb, inp, lvl, picked)
        elif flow == "living":
            ls = living_lines(rb, inp, lvl)
        elif flow == "ceiling":
            ls, quantities = ceiling_flow_lines(rb, inp, lvl)
        else:
            ls, quantities = full_home_lines(rb, inp, lambda r, _l=lvl: _l)
        sub, tot = totals(rb, ls, city["factor_pct"], cont, gst)
        t, w = LEVEL_META[lvl]
        cols.append({"key": lvl, "theme": t, "word": w, "label": f"{t} · {w}", "subtotal": sub, "total": tot, "lines": ls})
    if flow == "full_home" and inp.get("level_mode") != "per_room":
        quantities["rooms"] = [{**r, "level": picked} for r in quantities["rooms"]]
    if flow == "full_home" and inp.get("level_mode") == "per_room":
        rl = inp.get("room_levels") or {}
        ls, quantities = full_home_lines(rb, inp, lambda r: rl.get(r) if rl.get(r) in LEVELS else picked)
        sub, tot = totals(rb, ls, city["factor_pct"], cont, gst)
        mix = {"key": "mix", "label": "Your mix", "subtotal": sub, "total": tot, "lines": ls}
    inc, exc = included_lists(rb, flow, cols[0]["lines"])
    if flow in ("wardrobe", "living"):
        quantities = {x["key"]: x["qty"] for x in cols[0]["lines"] if x["unit"] in ("sq ft", "rft")}
    return {"flow": flow, "picked": picked, "city": city, "contingency_pct": cont, "gst": gst, "gst_pct": rb["gst_pct"],
            "levels": cols, "mix": mix, "quantities": quantities, "included": inc, "not_included": exc, "disclaimer": DISCLAIMER}


# ---------- society looks (same line / totals engine) ----------
def rate_at(rb, ref, level, item_key=None):
    if ref == "ceiling":
        d = next((x for x in rb["ceiling"]["designs"] if x["key"] == item_key), None)
        return {"low": d["low"], "high": d["high"]} if d else rb["ceiling"]["levels"][level]
    node = rb
    for part in ref.split("."):
        node = next(x for x in node if x.get("key") == part) if isinstance(node, list) else node[part]
    node = node.get("rates", node)
    return node[level]


def look_price(rb, priced, level, city_key=None):
    """priced: [{room, key, name, qty, unit, rate_ref, item_key}] → lines + subtotal + rounded total (no GST, no contingency)."""
    city = next((c for c in rb["cities"] if c["key"] == (city_key or rb["default_city"])), None) or rb["cities"][0]
    ls = [{**line("Looks", p["key"], p["name"], p["qty"], p["unit"], rate_at(rb, p["rate_ref"], level, p.get("item_key")), p["room"]), "rate_ref": p["rate_ref"],
           "item_key": p.get("item_key")} for p in priced]
    sub, tot = totals(rb, ls, city["factor_pct"], 0, False)
    return {"lines": ls, "subtotal": sub, "total": tot, "city": city["name"], "city_factor_pct": city["factor_pct"]}
