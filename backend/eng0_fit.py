"""ENG0 fit engine — pure geometry, no AI. A room is an L (x, left→right) × W (y, bottom→top) rectangle in feet, with voids (notches, shafts) and the real
openings from the Owner's plan: {wall: N/S/E/W, at (ft along the wall from its left / bottom end), width, kind: door|window|opening, swing: in|out}."""
import io
import math

from PIL import Image, ImageDraw, ImageFont

SIDE, FOOT, FRONT = 2.0, 2.5, 2.5  # REQ-777 walkways (ft)
LEVELS = ("minimal", "modern", "royal")
LEVEL_LABEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}
CEIL_H = 10.0
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
PERP = {"N": ("W", "E"), "S": ("W", "E"), "E": ("S", "N"), "W": ("S", "N")}
BEDS = {"king": (6.0, 6.5), "queen": (5.0, 6.25), "4-foot": (4.0, 6.0), "single": (3.0, 6.0)}  # Indian mattress sizes (72″ / 75″ / 78″ lengths)
BED_STEP = ["king", "queen", "4-foot", "single"]
BED_TYPES = {"upholstered": (0.5, 0.5, ("modern", "royal")), "panelled": (0.4, 0.4, ("royal", "modern")), "platform": (0.33, 0.33, ("minimal", "modern")),
             "storage": (0.33, 0.33, ("minimal", "modern", "royal")), "four-poster": (0.67, 0.67, ("royal",)), "floating": (0.25, 0.25, ("minimal",)),
             "wingback": (0.6, 0.5, ("royal", "modern")), "trestle": (0.3, 0.3, ("minimal",))}
WARDROBES = [("3-door sliding", 8.0), ("2-door sliding", 6.0), ("4-door hinged", 6.0), ("3-door hinged", 4.5), ("2-door sliding", 4.0), ("2-door hinged", 3.0)]
CEILINGS = [("peripheral cove", LEVELS, 0, None), ("central raft with cove", ("modern", "royal", "minimal"), 10, "peripheral cove"),
            ("coffered grid", ("royal", "modern"), 12, "central raft with cove"), ("wooden slat strip", ("minimal", "modern"), 9, "peripheral cove"),
            ("double-layer stepped", ("royal",), 12, "central raft with cove"), ("floating panel + profile light", ("minimal", "modern"), 10, "peripheral cove"),
            ("tray with crown moulding", ("royal",), 11, "peripheral cove"), ("plain with track lights", ("minimal",), 0, None)]
SOFAS = [("L-shaped sectional", 8.5, 5.5), ("3-seater + chaise", 8.7, 5.2), ("3-seater + 2 armchairs", 7.0, 3.0), ("3-seater", 7.0, 3.0),
         ("2-seater + 2 armchairs", 5.5, 3.0), ("2-seater", 5.5, 3.0)]
SOFA_STYLES = {"minimal": ["low linen", "armless modular", "slim-arm"], "modern": ["channel-tufted", "boucle curved", "track-arm"], "royal": ["velvet camelback", "rolled-arm chesterfield", "button-tufted"]}
FINISH = {"minimal": ["white oak", "ash and linen", "lime-washed oak", "rattan and ash"], "modern": ["walnut and fluted glass", "terracotta and ribbed oak", "sage lacquer", "smoked oak"],
          "royal": ["velvet and brass", "teak and gold leaf", "smoky mirror and dark oak", "marble and brass"]}


def ft(x):
    f, n = divmod(int(round(x * 12)), 12)
    return f"{f}′" + (f"{n}″" if n else "")


def box(name, x, y, w, d, h, kind, needs=None):
    return {"name": name, "x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "d": round(d, 3), "h": h, "kind": kind, "needs": needs or {}}


def hit(a, b):
    return a["x"] < b["x"] + b["w"] - 1e-6 and b["x"] < a["x"] + a["w"] - 1e-6 and a["y"] < b["y"] + b["d"] - 1e-6 and b["y"] < a["y"] + a["d"] - 1e-6


def zones(room):
    """Fixed boxes: voids (walls / shafts / notches) and clear zones (inward door swings, openings and passages keep 2′6″ of floor free)."""
    L, W = room["L"], room["W"]
    out = [box("void", *v, CEIL_H, "void") for v in room.get("voids", [])]
    for o in room.get("openings", []):
        if o["kind"] == "window":
            continue
        dep = o["width"] if o["kind"] == "door" and o.get("swing") != "out" else FRONT  # inward swing square; outward doors / openings keep 2′6″ of access
        a, w = o["at"], o["width"]
        r = {"S": (a, o.get("y0", 0), w, dep), "N": (a, o.get("y0", W) - dep, w, dep), "W": (o.get("x0", 0), a, dep, w), "E": (o.get("x0", L) - dep, a, dep, w)}[o["wall"]]
        out.append(box(f"{o.get('name', o['kind'])} clear", *r, 0, "clear"))
    return out


def walkways(room, boxes):
    """Independent check (Q-742): clear distance from every side that needs a walkway to the next wall / void / furniture; overlaps; windows behind tall units."""
    L, W = room["L"], room["W"]
    solid = [b for b in boxes if b["kind"] not in ("clear", "view", "ceiling", "loft")]
    bad, mins = [], []
    for b in boxes:
        touch = lambda o: o["x"] <= b["x"] + b["w"] + 0.01 and b["x"] <= o["x"] + o["w"] + 0.01 and o["y"] <= b["y"] + b["d"] + 0.01 and b["y"] <= o["y"] + o["d"] + 0.01  # noqa: E731
        others = [o for o in solid if o is not b and not (o["kind"] == b["kind"] == "counter" and touch(o))]  # only counters joined at a corner count as one run
        for side, need in b["needs"].items():
            if side in "SN":
                lo, hi = b["x"], b["x"] + b["w"]
                ov = [o for o in others if o["x"] < hi - 1e-6 and o["x"] + o["w"] > lo + 1e-6]
                gap = b["y"] - max([o["y"] + o["d"] for o in ov if o["y"] + o["d"] <= b["y"] + 1e-6] or [0]) if side == "S" else \
                    min([o["y"] for o in ov if o["y"] >= b["y"] + b["d"] - 1e-6] or [W]) - (b["y"] + b["d"])
            else:
                lo, hi = b["y"], b["y"] + b["d"]
                ov = [o for o in others if o["y"] < hi - 1e-6 and o["y"] + o["d"] > lo + 1e-6]
                gap = b["x"] - max([o["x"] + o["w"] for o in ov if o["x"] + o["w"] <= b["x"] + 1e-6] or [0]) if side == "W" else \
                    min([o["x"] for o in ov if o["x"] >= b["x"] + b["w"] - 1e-6] or [L]) - (b["x"] + b["w"])
            mins.append({"box": b["name"], "side": side, "gap": round(gap, 2), "need": need})
            if gap + 1e-6 < need:
                bad.append(f"{b['name']} {side}: {ft(gap)} < {ft(need)}")
    furn = [b for b in boxes if b["kind"] not in ("void", "clear", "view", "ceiling", "loft")]
    for i, a in enumerate(furn):
        if a["x"] < -1e-6 or a["y"] < -1e-6 or a["x"] + a["w"] > L + 1e-6 or a["y"] + a["d"] > W + 1e-6:
            bad.append(f"{a['name']} outside the room")
        for c in [b for b in boxes if b["kind"] in ("void", "clear") or (b["kind"] == "view" and "dining" in a["name"])] + furn[i + 1:]:
            if hit(a, c):
                bad.append(f"{a['name']} overlaps {c['name']}")
        if a["h"] > 3.2:
            for o in room.get("openings", []):
                if o["kind"] == "window":
                    s = {"N": a["y"] + a["d"] >= W - 0.1, "S": a["y"] <= 0.1, "W": a["x"] <= 0.1, "E": a["x"] + a["w"] >= L - 0.1}[o["wall"]]
                    lo, hi = (a["x"], a["x"] + a["w"]) if o["wall"] in "NS" else (a["y"], a["y"] + a["d"])
                    if s and lo < o["at"] + o["width"] and o["at"] < hi:
                        bad.append(f"{a['name']} blocks the window")
    return bad, mins


def against(room, wall, along, deep, pos, name, h, kind, needs):
    L, W = room["L"], room["W"]
    return {"N": box(name, pos, W - deep, along, deep, h, kind, needs), "S": box(name, pos, 0, along, deep, h, kind, needs),
            "W": box(name, 0, pos, deep, along, h, kind, needs), "E": box(name, L - deep, pos, deep, along, h, kind, needs)}[wall]


def wall_len(room, wall):
    return room["L"] if wall in "NS" else room["W"]


def positions(room, wall, along, step=0.25):
    n = int((wall_len(room, wall) - along) / step)
    mid = (wall_len(room, wall) - along) / 2
    return sorted([i * step for i in range(n + 1)], key=lambda p: abs(p - mid))


def search(room, parts, base=()):
    """parts: [(name, along, deep, h, kind, needs_fn(wall))]; tries every wall × position for each part in turn; first full fit, centred first."""
    z = zones(room) + list(base)

    def rec(i, placed):
        if i == len(parts):
            return placed
        name, along, deep, h, kind, needs = parts[i][:6]
        for wall in (parts[i][6] if len(parts[i]) > 6 else ("N", "W", "E", "S")):
            for pos in positions(room, wall, along):
                b = against(room, wall, along, deep, pos, name, h, kind, needs(wall))
                trial = z + placed + [b]
                if not walkways(room, trial)[0]:
                    r = rec(i + 1, placed + [b])
                    if r:
                        return r
        return None
    got = rec(0, [])
    return (got, z) if got else (None, z)


def bed_needs(relaxed=False):
    def f(wall):
        a, b = PERP[wall]
        n = {a: SIDE, b: SIDE, OPP[wall]: FOOT}
        if relaxed:
            n.pop(a)
        return n
    return f


def front(wall):
    return {OPP[wall]: FRONT}


def bed_fit(room, size, btype, wardrobe=None, relaxed=False):
    bw, bl = BEDS[size]
    fw, fl, _ = BED_TYPES[btype]
    parts = [(f"{size} bed", bw + fw, bl + fl, 1.5, "bed", bed_needs(relaxed))]
    if wardrobe:
        parts.append((f"{wardrobe[0]} wardrobe {ft(wardrobe[1])}", wardrobe[1], 2.0, 7.5, "wardrobe", front))
    got, z = search(room, parts)
    return (got + z) if got else None


def finish_opt(room, o, boxes):
    bad, mins = walkways(room, boxes)
    o.update(boxes=boxes, mins=[m for m in mins], walkway_violations=bad)
    return o


def beds_options(room):
    out = []
    plan = [("upholstered", "modern"), ("panelled", "royal"), ("platform", "minimal"), ("storage", "minimal"), ("four-poster", "royal"), ("floating", "minimal"),
            ("wingback", "royal"), ("trestle", "minimal"), ("upholstered", "royal"), ("storage", "modern"), ("panelled", "modern"), ("platform", "modern")]
    for i, (bt, lvl) in enumerate(plan):
        got, used, relaxed = None, None, False
        for rel in (False, True):
            for s, wr in [(s, w) for s in BED_STEP for w in WARDROBES if "sliding" in w[0]] + [(s, None) for s in BED_STEP]:  # biggest bed that still takes a wardrobe, else bed alone
                if True:
                    got = bed_fit(room, s, bt, wr, rel)
                    if got:
                        used, relaxed = (s, wr), rel
                        break
                if got:
                    break
            if got:
                break
        if not got:
            continue
        s, wr = used
        bed = next(b for b in got if b["kind"] == "bed")
        fin = FINISH[lvl][i % 4]
        spec = (f"{s} {bt} bed {ft(BEDS[s][0])}×{ft(BEDS[s][1])} ({ft(min(bed['w'], bed['d']))}×{ft(max(bed['w'], bed['d']))} with frame) · "
                f"{wr[0] + ' wardrobe ' + ft(wr[1]) if wr else 'no floor wardrobe fits — loft storage only'} · {fin}"
                + (" · rule relaxed: one long side of the bed against the wall (only one 2′ walkway)" if relaxed else ""))
        out.append(finish_opt(room, {"type": f"{bt} bed", "level": lvl, "size": s, "stepped_from": "king" if s != "king" else None, "finish": fin, "spec": spec,
                                     "relaxed": relaxed, "hero": bed["name"]}, got))
    return out


def storage_options(room):
    out, floor_ok = [], None
    plan = [("sliding wardrobe", "minimal"), ("sliding wardrobe", "modern"), ("mirror-front wardrobe", "royal"), ("hinged wardrobe", "royal"), ("hinged wardrobe", "modern"),
            ("wardrobe + loft", "minimal"), ("bed-bridge loft", "minimal"), ("open + closed wardrobe", "minimal"), ("mirror-front wardrobe", "modern"), ("sliding wardrobe", "royal"),
            ("wardrobe + loft", "modern"), ("loft over the door", "royal")]
    for i, (st, lvl) in enumerate(plan):
        got, used = None, None
        if "loft" not in st or st == "wardrobe + loft":
            for w in [w for w in WARDROBES if ("hinged" in w[0]) == ("hinged" in st)] or WARDROBES:
                for rel in (False, True):
                    for s, bt in [(s, bt) for s in ("queen", "4-foot", "single") for bt in ("platform", "floating")]:
                        got = bed_fit(room, s, bt, w, rel)
                        if got:
                            used = (w, s, rel)
                            break
                    if got:
                        break
                if got:
                    break
        if not got and floor_ok is None:
            floor_ok = any(bed_fit(room, s, "platform", w, rel) for w in WARDROBES[-2:] for s in ("4-foot", "single") for rel in (False, True))
        if not got:  # no floor wardrobe fits (or a loft type was asked for): loft storage, no floor space
            for rel in (False, True):
                for s, bt in [(s, bt) for s in ("queen", "4-foot", "single") for bt in ("platform", "floating")]:
                    got = bed_fit(room, s, bt, None, rel)
                    if got:
                        used = (None, s, rel)
                        break
                if got:
                    break
            if not got:
                continue
            bed = next(b for b in got if b["kind"] == "bed")
            got = got + [box("Loft storage 2′ deep at 7′", bed["x"], bed["y"], bed["w"], bed["d"], 0, "loft")]
            st_used = "loft storage" if st != "loft over the door" else st
        else:
            st_used = st
        w, s, rel = used
        fin = FINISH[lvl][(i + 1) % 4]
        spec = (f"{st_used} ({w[0]}, {ft(w[1])} × 2′ deep) · {ft(FRONT)} clear in front · {s} bed stays" if w else
                (f"{st_used}: loft cabinets 2′ deep at 7′ above the bed / door — extra storage, no floor space used · {s} bed stays" if floor_ok else
                 f"{st_used}: no floor wardrobe fits with the walkways — loft cabinets 2′ deep at 7′ above the bed / door · {s} bed stays")) + f" · {fin}" + (" · bed side against the wall" if rel else "")
        out.append(finish_opt(room, {"type": st_used, "level": lvl, "size": w[0] if w else "loft", "stepped_from": None if w and st_used == st else st, "finish": fin, "spec": spec,
                                     "relaxed": rel, "hero": (f"{w[0]} wardrobe {ft(w[1])}" if w else "Loft storage 2′ deep at 7′")}, got))
    return out


def ceiling_options(room):
    L, W = room["L"], room["W"]
    m = min(L, W)
    out = []
    for i, (ct, lv, need, step) in enumerate(CEILINGS * 2):
        lvl = lv[(i // len(CEILINGS)) % len(lv)]
        used, stepped = ct, None
        while need and m < need and step:
            stepped, used = ct, step
            need, step = next((c[2], c[3]) for c in CEILINGS if c[0] == used)
        drop = {"peripheral cove": 1.0, "central raft with cove": 0.75, "coffered grid": 0.75, "double-layer stepped": 1.25}.get(used, 0.5)
        band = 1.25 if m < 9 else 1.5
        rx, ry = L - 2 * band, W - 2 * band
        b = [box(used, band, band, max(rx, 1), max(ry, 1), CEIL_H - drop, "ceiling")]
        fin = FINISH[lvl][i % 4]
        spec = f"{used} · {ft(band)} band, field {ft(rx)}×{ft(ry)} · drop {ft(drop)} keeps {ft(CEIL_H - drop)} clear height · {fin} accents"
        out.append(finish_opt(room, {"type": used, "level": lvl, "size": used, "stepped_from": stepped, "finish": fin, "spec": spec, "relaxed": False, "hero": used}, b + zones(room)))
    return out


def living_fit(room, sofa, dining=True):
    name, sw, sd = sofa
    best = None
    cands = []
    for tw in ("N", "E", "S", "W"):  # sofa against the facing wall, or floating 8–10′ from the TV with 2′6″ behind it; then the biggest dining set that fits
        got, z = search(room, [("TV unit 6′", 6.0, 1.5, 1.6, "tv", lambda w: {OPP[w]: 7.0}, (tw,)), (name, sw, sd, 2.8, "sofa", lambda w: {}, (OPP[tw],))])
        if got:
            cands.append((tw, got, z))
        tvs, z = search(room, [("TV unit 6′", 6.0, 1.5, 1.6, "tv", lambda w: {}, (tw,))])
        for D in ((8.0, 9.0, 10.0) if tvs else ()):
            tv = tvs[0]
            if tw in "EW":
                sx = tv["x"] + tv["w"] + D if tw == "W" else tv["x"] - D - sd
                so = box(name, sx, tv["y"] + tv["d"] / 2 - sw / 2, sd, sw, 2.8, "sofa", {"E" if tw == "W" else "W": FRONT})
            else:
                sy = tv["y"] + tv["d"] + D if tw == "S" else tv["y"] - D - sd
                so = box(name, tv["x"] + tv["w"] / 2 - sw / 2, sy, sw, sd, 2.8, "sofa", {"N" if tw == "S" else "S": FRONT})
            if not walkways(room, z + [tv, so])[0]:
                cands.append((tw, [tv, so], z))
    for tw, got, z in cands:
        tv, so = got
        tv = dict(tv, needs={})  # 7′ viewing distance was checked against the sofa; the coffee table may sit inside it
        got = [tv, so]
        if tw in "EW":
            y0, y1 = max(tv["y"], so["y"]), min(tv["y"] + tv["d"], so["y"] + so["d"])
            x0, x1 = min(tv["x"] + tv["w"], so["x"] + so["w"]), max(tv["x"], so["x"])
            view = box("TV viewing zone", x0, y0, x1 - x0, max(y1 - y0, 0), 0, "view")
            coffee = box("Coffee table 4′×2′", so["x"] - 1.5 - 2 if tw == "W" else so["x"] + so["w"] + 1.5, (y0 + y1) / 2 - 2, 2, 4, 1.4, "table")
        else:
            x0, x1 = max(tv["x"], so["x"]), min(tv["x"] + tv["w"], so["x"] + so["w"])
            y0, y1 = min(tv["y"] + tv["d"], so["y"] + so["d"]), max(tv["y"], so["y"])
            view = box("TV viewing zone", x0, y0, max(x1 - x0, 0), y1 - y0, 0, "view")
            coffee = box("Coffee table 4′×2′", (x0 + x1) / 2 - 2, so["y"] - 1.5 - 2 if tw == "S" else so["y"] + so["d"] + 1.5, 4, 2, 1.4, "table")
        base = z + got + [view, coffee]  # the dining set may never sit between the sofa and the TV
        if not dining:
            return (base, 0)
        for n, a, b in [(6, 6.0, 3.0), (4, 4.0, 3.0), (2, 2.5, 2.5)]:
            if best and best[1] >= n:
                break
            done = None
            for tw2, td2 in ((a, b), (b, a)):
                long_x = tw2 >= td2
                needs = {"W": FRONT, "E": FRONT, "S": FRONT, "N": FRONT} if n == 6 else ({"S": FRONT, "N": FRONT} if long_x else {"W": FRONT, "E": FRONT})
                for x in [i * 0.25 for i in range(int((room["L"] - tw2) / 0.25) + 1)]:
                    for y in [j * 0.25 for j in range(int((room["W"] - td2) / 0.25) + 1)]:
                        t = box(f"{n}-seater dining {ft(tw2)}×{ft(td2)}", x, y, tw2, td2, 2.5, "table", needs)
                        if not walkways(room, base + [t])[0]:
                            done = base + [t]
                            break
                    if done:
                        break
                if done:
                    break
            if done:
                best = (done, n)
                break
    return best


def sofa_options(room):
    out, i = [], 0
    for base in [s[0] for s in SOFAS] * 2:
        if len(out) >= 12:
            break
        lvl = LEVELS[i % 3]
        idx = [s[0] for s in SOFAS].index(base)
        got = None
        for s in SOFAS[idx:]:
            got = living_fit(room, s, not room.get("dining_room"))
            if got:
                break
        i += 1
        if not got:
            continue
        boxes, n = got
        style = SOFA_STYLES[lvl][i % 3]
        sofa = next(b for b in boxes if b["kind"] == "sofa")
        spec = (f"{style} {s[0]} {ft(s[1])}×{ft(s[2])} facing a 6′ TV unit (7′ viewing distance) · " + (f"{n}-seater dining set with 2′6″ chair pull-out · " if n else "") +
                f"doors and openings kept clear · {FINISH[lvl][i % 4]}")
        out.append(finish_opt(room, {"type": s[0], "level": lvl, "size": s[0], "stepped_from": base if base != s[0] else None, "finish": FINISH[lvl][i % 4], "style": style,
                                     "spec": spec, "relaxed": False, "hero": sofa["name"]}, boxes))
    return out


def living_storage_options(room):
    kinds = [("TV wall unit with closed storage", 8.0, 1.5), ("floor-to-ceiling TV wall", 9.0, 1.25), ("floating TV console + wall shelves", 7.0, 1.25),
             ("crockery unit", 5.0, 1.5), ("display showcase", 4.0, 1.5), ("shoe + console by the door", 4.0, 1.25), ("low credenza + panel", 6.0, 1.5)]
    out = []
    for i in range(14):
        name, w, d = kinds[i % len(kinds)]
        lvl = LEVELS[i % 3]
        got = None
        for ww in (w, w - 1, w - 2):
            parts = [(f"{name} {ft(ww)}", ww, d, 7.0 if "ceiling" in name or "showcase" in name else 2.5, "storage", front), ("3-seater", 7.0, 3.0, 2.8, "sofa", lambda x: {})]
            got, z = search(room, parts)
            if got:
                break
        if not got:
            continue
        fin = FINISH[lvl][(i + 2) % 4]
        out.append(finish_opt(room, {"type": name, "level": lvl, "size": ft(ww), "stepped_from": f"{ft(w)} wide" if ww != w else None, "finish": fin,
                                     "spec": f"{name} {ft(ww)} × {ft(d)} deep · {ft(FRONT)} clear in front · sofa and openings kept clear · {fin}", "relaxed": False, "hero": got[0]["name"]}, got + z))
    return out


def kitchen_fit(room, shape):
    c = lambda n, a: (n, a, 2.0, 3.0, "counter", front)  # noqa: E731
    L, W = room["L"], room["W"]
    parts = {"straight": [c("Counter run", max(L, W) - 0.5)], "L-shaped": [c("Counter run", L), c("Return counter", W - 2.0)],
             "parallel": [c("Counter run A", L), c("Counter run B", L)], "U-shaped": [c("Counter run", L), c("Return counter 1", W - 2.0), c("Return counter 2", W - 2.0)]}[shape]
    combos = {"straight": [("N",), ("S",), ("W",), ("E",)], "parallel": [("N", "S"), ("W", "E")], "L-shaped": [("N", "W"), ("N", "E"), ("S", "W"), ("S", "E"), ("W", "N"), ("E", "N")],
              "U-shaped": [("N", "W", "E"), ("S", "W", "E"), ("W", "N", "S"), ("E", "N", "S")]}[shape]
    for trim in (0, 1, 2, 3):
        for walls in combos:  # parallel = opposite walls, L = two adjacent walls, U = three walls
            p = []
            for (n, a, d, h, k, nf), w in zip(parts, walls):
                along = (L if w in "NS" else W) if n.startswith("Counter run") or shape == "parallel" else (W - 2.0 if w in "EW" else L - 2.0)
                p.append((n, max(min(a, along) - trim, 3.0), d, h, k, nf, (w,)))
            got, z = search(room, p)
            runs = [max(g["w"], g["d"]) for g in got or []]
            useful = got and sum(runs) >= {"straight": 7.5, "L-shaped": 9.0, "parallel": 10.0, "U-shaped": 11.0}[shape] and (shape != "parallel" or min(runs) >= 4.5)
            if useful:  # a working kitchen needs real counter length (hob + sink + prep), not just any boxes that fit
                return got + z, trim
    return None


def kitchen_options(room):
    out = []
    seq = ["U-shaped", "parallel", "L-shaped", "straight"] * 3
    for i, base in enumerate(seq):
        lvl = LEVELS[i % 3]
        order = ["U-shaped", "L-shaped", "straight"] if base == "U-shaped" else ["parallel", "L-shaped", "straight"] if base == "parallel" else [base, "straight"]
        got = None
        for sh in order:
            got = kitchen_fit(room, sh)
            if got:
                break
        if not got:
            continue
        boxes, trim = got
        fin = FINISH[lvl][(i + 3) % 4]
        runs = [b for b in boxes if b["kind"] == "counter"]
        aisle = min([m["gap"] for m in walkways(room, boxes)[1]] or [0])
        out.append(finish_opt(room, {"type": sh, "level": lvl, "size": sh, "stepped_from": base if sh != base else None, "finish": fin, "relaxed": False, "hero": runs[0]["name"],
                                     "spec": f"{sh} kitchen, 2′ deep counters {' + '.join(ft(max(b['w'], b['d'])) for b in runs)} · {ft(aisle)} working aisle · opening to living and window kept clear · {fin} shutters"}, boxes))
    return out


def dining_table(room, base):
    for n, a, b in [(6, 6.0, 3.0), (4, 4.0, 3.0), (2, 2.5, 2.5)]:
        for tw, td in ((a, b), (b, a)):
            needs = {"W": FRONT, "E": FRONT, "S": FRONT, "N": FRONT} if n == 6 else ({"S": FRONT, "N": FRONT} if tw >= td else {"W": FRONT, "E": FRONT})
            xs = sorted([i * 0.25 for i in range(int((room["L"] - tw) / 0.25) + 1)], key=lambda x: abs(x - (room["L"] - tw) / 2))
            ys = sorted([j * 0.25 for j in range(int((room["W"] - td) / 0.25) + 1)], key=lambda y: abs(y - (room["W"] - td) / 2))
            for x in xs:
                for y in ys:
                    t = box(f"{n}-seater dining {ft(tw)}×{ft(td)}", x, y, tw, td, 2.5, "table", needs)
                    if not walkways(room, base + [t])[0]:
                        return t, n
    return None, 0


def dining_storage_options(room):
    kinds = [("crockery unit", 5.0, 1.5, 7.0), ("sideboard", 6.0, 1.5, 2.8), ("display showcase", 4.0, 1.5, 7.0), ("wall-hung crockery + sideboard", 6.0, 1.25, 2.8), ("bar + crockery unit", 5.0, 1.5, 7.0)]
    out = []
    for i in range(12):
        name, w, d, h = kinds[i % len(kinds)]
        lvl = LEVELS[i % 3]
        got = None
        for ww in (w, w - 1, w - 2):
            got, z = search(room, [(f"{name} {ft(ww)}", ww, d, h, "storage", front)])
            if got:
                t, n = dining_table(room, z + got)
                if t:
                    break
                got = None
        if not got:
            continue
        fin = FINISH[lvl][(i + 1) % 4]
        out.append(finish_opt(room, {"type": name, "level": lvl, "size": ft(ww), "stepped_from": f"{ft(w)} wide" if ww != w else None, "finish": fin, "relaxed": False, "hero": got[0]["name"],
                                     "spec": f"{name} {ft(ww)} × {ft(d)} deep · {n}-seater dining table with 2′6″ chair pull-out · {ft(FRONT)} clear in front · {fin}"}, got + [t] + z))
    return out


def place_table(room, name, tw, td, needs, base=()):
    """Centred-first position for a free-standing table with chair pull-out on the needed sides, walkways kept."""
    z = zones(room) + list(base)
    xs = sorted([i * 0.25 for i in range(int((room["L"] - tw) / 0.25) + 1)], key=lambda x: abs(x - (room["L"] - tw) / 2))
    ys = sorted([j * 0.25 for j in range(int((room["W"] - td) / 0.25) + 1)], key=lambda y: abs(y - (room["W"] - td) / 2))
    for x in xs:
        for y in ys:
            t = box(name, x, y, tw, td, 2.5, "table", needs)
            if not walkways(room, z + [t])[0]:
                return t, z
    return None, z


DINING = [("rectangular dining table", 6.0, 3.0), ("round dining table", 4.0, 4.0), ("bench + chairs dining", 6.0, 3.0), ("extendable dining table", 5.0, 3.0),
          ("oval dining table", 6.0, 3.5), ("square dining table", 3.5, 3.5), ("marble-top dining table", 6.0, 3.25), ("glass-top dining table", 4.5, 3.0),
          ("banquette corner dining", 5.0, 3.0), ("drop-leaf dining table", 4.0, 2.5), ("wall-side dining table", 4.0, 2.5), ("compact 2-seater table", 2.5, 2.5)]


def dining_options(room):
    out = []
    for i in range(15):
        name, w, d = DINING[i % len(DINING)]
        lvl = LEVELS[i % 3]
        t = None
        for k in (0, 1, 2):
            tw, td = max(w - k, 2.5), max(d - (0.5 * k if d > 3 else 0), 2.5)
            needs = {"S": FRONT, "N": FRONT} if "wall-side" not in name and "banquette" not in name else {"S": FRONT}
            if "round" in name or "square" in name:
                needs = {"W": FRONT, "E": FRONT, "S": FRONT, "N": FRONT} if tw >= 3.5 else {"S": FRONT, "N": FRONT}
            seats = 6 if tw >= 6 else 4 if tw >= 3.5 else 2
            t, z = place_table(room, f"{seats}-seater {name} {ft(tw)}×{ft(td)}", tw, td, needs)
            if t:
                break
        if not t:
            continue
        fin = FINISH[lvl][(i + 3) % 4]
        out.append(finish_opt(room, {"type": name, "level": lvl, "size": f"{seats}-seater", "stepped_from": f"{ft(w)} wide" if tw != w else None, "finish": fin, "relaxed": False,
                                     "hero": t["name"], "spec": f"{seats}-seater {name} {ft(tw)} × {ft(td)} · {ft(FRONT)} chair pull-out and walkway kept · {fin}"}, [t] + z))
    return out


STUDY = [("wall desk + open shelves", 4.0, 2.0), ("floating desk", 3.5, 1.75), ("desk + bookshelf", 5.0, 2.0), ("corner L-desk", 4.0, 2.0), ("window desk", 4.0, 2.0),
         ("fold-down wall desk", 3.0, 1.5), ("desk + overhead cabinets", 4.0, 2.0), ("study nook with pinboard", 3.5, 2.0)]


def study_options(room):
    """Bedroom study: a desk on a free wall with 2′6″ chair space while a bed and all walkways still fit (REQ-930: only when a desk fits)."""
    out = []
    for i in range(12):
        name, w, d = STUDY[i % len(STUDY)]
        lvl = LEVELS[i % 3]
        got = None
        for size in ("queen", "4-foot", "single"):
            for ww in (w, w - 0.5, 3.0):
                got, z = search(room, [(f"{size} bed", BEDS[size][0] + 0.33, BEDS[size][1] + 0.33, 1.5, "bed", bed_needs(True)), (f"{name} {ft(ww)}", ww, d, 2.5, "storage", front)])
                if got:
                    break
            if got:
                break
        if not got:
            continue
        fin = FINISH[lvl][(i + 1) % 4]
        out.append(finish_opt(room, {"type": name, "level": lvl, "size": ft(ww), "stepped_from": f"{ft(w)} wide" if ww != w else None, "finish": fin, "relaxed": True, "hero": got[1]["name"],
                                     "spec": f"{name} {ft(ww)} × {ft(d)} deep · {ft(FRONT)} chair space · {size} bed stays · {fin}"}, got + z))
    return out


POOJA = [("wall-mounted pooja unit", 2.5, 1.25, 4.0), ("pooja niche with jaali doors", 3.0, 1.5, 7.0), ("floor mandir with bells", 3.0, 1.5, 6.0), ("corner pooja unit", 2.5, 2.5, 6.0),
         ("floating ledge + backlit panel", 3.0, 1.0, 3.0), ("pooja cabinet with drawers", 3.0, 1.5, 6.5), ("carved wood mandir", 3.0, 1.75, 6.5), ("marble pooja shelf", 2.5, 1.0, 3.0)]


def pooja_options(room):
    out = []
    for i in range(12):
        name, w, d, h = POOJA[i % len(POOJA)]
        lvl = LEVELS[i % 3]
        got = None
        for ww in (w, w - 0.5):
            got, z = search(room, [(f"{name} {ft(ww)}", ww, d, h, "storage", front)])
            if got:
                break
        if not got:
            continue
        fin = FINISH[lvl][(i + 2) % 4]
        out.append(finish_opt(room, {"type": name, "level": lvl, "size": ft(ww), "stepped_from": None, "finish": fin, "relaxed": False, "hero": got[0]["name"],
                                     "spec": f"{name} {ft(ww)} × {ft(d)} deep on a free wall · {ft(FRONT)} clear in front to sit · {fin}"}, got + z))
    return out


CATS = {"bedroom": [("Beds", beds_options), ("Storage", storage_options), ("False ceiling", ceiling_options), ("Study", study_options)],
        "living": [("Sofa", sofa_options), ("Storage", living_storage_options), ("False ceiling", ceiling_options), ("Pooja", pooja_options), ("Dining", dining_options),
                   ("Crockery / bar", dining_storage_options)], "kitchen": [("Kitchen", kitchen_options)],
        "dining": [("Storage", dining_storage_options), ("False ceiling", ceiling_options), ("Dining", dining_options)], "pooja": [("Pooja", pooja_options)]}
LIVING_DINING_ONLY = {"Dining", "Crockery / bar"}  # a living room without dining gets no table
FIT1_CATS = {"Beds", "Storage", "False ceiling", "Sofa", "Kitchen"}  # FM2b keeps their first 10 options exactly as FIT1 built them
LABEL = {("bedroom", "Storage"): "Wardrobes", ("living", "Storage"): "TV unit", ("dining", "Storage"): "Crockery / bar"}
MINS = {"Beds": 15, "Sofa": 15, "Kitchen": 15, ("bedroom", "Storage"): 15}  # Owner, Dec 15: 15 · 15 · 10 · 10


def label(kind, cat):
    return LABEL.get((kind, cat), cat)


def minimum(kind, cat):
    return MINS.get(cat) or MINS.get((kind, cat)) or 10


def room_kind(area_type):
    return "bedroom" if "bedroom" in (area_type or "") else "living" if area_type in ("living", "living_dining") else area_type if area_type in CATS else None  # dining = its own room


def pick10(opts, n=10):
    seen, uniq = set(), []
    for o in opts:
        k = (o["type"], o["level"], o["size"], o["finish"])
        if k not in seen:
            seen.add(k)
            uniq.append(o)
    out, by = [], {lv: [o for o in uniq if o["level"] == lv] for lv in LEVELS}
    while len(out) < n and any(by.values()):
        for lv in LEVELS:
            if by[lv] and len(out) < n:
                types = {o["type"] for o in out}
                nxt = next((o for o in by[lv] if o["type"] not in types), by[lv][0])
                by[lv].remove(nxt)
                out.append(nxt)
    return out


def fill10(opts, n=10):
    """Small rooms: when fewer than 10 different layouts fit, add finish / headboard variants on the SAME proven footprint (marked as variants)."""
    heads = ["cane headboard panel", "fluted wall panel", "fabric wall panel", "painted arch niche", "wallpaper accent wall", "slatted wood panel"]
    base, i = list(opts), 0
    while base and len(opts) < n and i < 40 + 4 * n:
        b = base[i % len(base)]
        lvl = LEVELS[(len(opts)) % 3]
        v = {**b, "level": lvl, "finish": FINISH[lvl][i % 4], "type": f"{b['type']} · {heads[i % len(heads)]}", "variant_of": b["type"],
             "spec": b["spec"].rsplit(" · ", 1)[0] + f" · {heads[i % len(heads)]} · {FINISH[lvl][i % 4]} (same footprint as the fitted option)"}
        opts.append(v)
        i += 1
    return opts


def plan(rooms):
    cells = []
    for r in rooms:
        k = room_kind(r["area_type"])
        if not k:
            continue
        for cat, fn in CATS[k]:
            if cat in LIVING_DINING_ONLY and r["area_type"] != "living_dining" and "dining" not in (r.get("name") or "").lower():
                continue
            opts = pick10(fill10(fn(r)))
            need = minimum(k, cat)
            if need > 10 and opts:  # FM2b: 11..15 continue after the unchanged FIT1 first ten
                key = lambda o: (o["type"], o["level"], o["size"], o["finish"])  # noqa: E731
                have = {key(o) for o in opts}
                opts += [o for o in pick10(fill10(fn(r), need + 10), need + 10) if key(o) not in have][:need - len(opts)]
            if not opts:
                continue
            for i, o in enumerate(opts):
                o["n"], o["id"] = i + 1, f"{r['id']}-{''.join(ch for ch in cat.lower() if ch.isalpha())}-{i + 1}"
            cells.append({"room_id": r["id"], "room": r["name"], "area_type": r["area_type"], "kind": k, "L": r["L"], "W": r["W"], "room_def": r, "category": cat, "options": opts})
    return cells


# ---------- drawings ----------
def _font(n):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
    except OSError:
        return ImageFont.load_default()


COL = {"bed": (198, 168, 120), "wardrobe": (150, 170, 196), "sofa": (190, 160, 130), "table": (220, 200, 170), "tv": (160, 160, 170), "storage": (150, 170, 196),
       "counter": (170, 180, 196), "void": (120, 120, 126)}


FURN_OUT = ("void", "clear", "view", "ceiling", "loft")
STATUS_COLOUR = {"Comfortable": "blue", "Tight": "amber", "Not workable": "red"}
BASIS = {"bed": "nos", "sofa": "nos", "table": "nos", "tv": "rft", "storage": "rft", "counter": "rft", "wardrobe": "sqft", "ceiling": "sqft", "loft": "rft"}  # SPACE1: trade basis per kind


def mm(x):
    return int(round(x * 304.8))


def space(room, opt):
    """SPACE1: sizes, status and room summary straight from the engine boxes (no prices). Tight = fitted only under the engine's relaxed rule."""
    furn = [b for b in opt["boxes"] if b["kind"] not in FURN_OUT]
    built = room["L"] * room["W"] - sum(b["w"] * b["d"] for b in opt["boxes"] if b["kind"] == "void")
    free = built - sum(b["w"] * b["d"] for b in furn)
    g = min(opt["mins"], key=lambda m: m["gap"]) if opt["mins"] else None
    status = "Not workable" if opt.get("walkway_violations") else "Tight" if opt.get("relaxed") else "Comfortable"
    return {"status": status, "colour": STATUS_COLOUR[status],
            "built_sqft": round(built, 1), "free_sqft": round(free, 1), "free_pct": round(100 * free / built) if built else None,
            "narrowest": g and {"box": g["box"], "side": g["side"], "gap": ft(g["gap"]), "gap_mm": mm(g["gap"]), "need": ft(g["need"]), "need_mm": mm(g["need"])},
            "items": [{"name": b["name"], "kind": b["kind"], "size": f"{ft(b['w'])} × {ft(b['d'])} × {ft(b['h'])}", "size_mm": f"{mm(b['w'])} × {mm(b['d'])} × {mm(b['h'])} mm"} for b in furn]}


def quantities(opt):
    """SPACE1 private quantity basis per item (rft / sqft / nos) — staff only, never priced, never on the meeting / TV / PDF."""
    out = []
    for b in [x for x in opt["boxes"] if x["kind"] not in ("void", "clear", "view")]:
        basis = BASIS.get(b["kind"], "nos")
        q = {"nos": 1, "rft": round(max(b["w"], b["d"]), 2), "sqft": round(b["w"] * b["d"], 1) if b["kind"] == "ceiling" else round(max(b["w"], b["d"]) * b["h"], 1)}[basis]
        out.append({"itemId": b["name"], "optionType": b["kind"], "basis": basis, "quantity": q, "spec": f"{ft(b['w'])} × {ft(b['d'])} × {ft(b['h'])}"})
    return out


def sketch_png(cell, opt, px=40, sizes=None, spacing=None):
    """sizes / spacing None = the classic sketch (designer page, TV). Present passes both: sizes → W×D×H labels; spacing → zones + gaps, narrowest in bold."""
    r = cell["room_def"]
    classic = sizes is None and spacing is None
    zones_on = classic or spacing
    L, W, m = r["L"], r["W"], 90
    im = Image.new("RGB", (int(L * px) + 2 * m + 60, int(W * px) + 2 * m + 80), (251, 248, 243))
    d = ImageDraw.Draw(im, "RGBA")
    X = lambda x: m + x * px  # noqa: E731
    Y = lambda y: m + (W - y) * px  # noqa: E731
    f, fb, fs = _font(13), _font(15), _font(11)
    rect = lambda b: [X(b["x"]), Y(b["y"] + b["d"]), X(b["x"] + b["w"]), Y(b["y"])]  # noqa: E731
    for b in opt["boxes"] if zones_on else []:
        if b["kind"] == "clear":
            d.rectangle(rect(b), fill=(232, 196, 120, 70))
        for side, need in b["needs"].items():
            z = {"S": (b["x"], b["y"] - need, b["w"], need), "N": (b["x"], b["y"] + b["d"], b["w"], need), "W": (b["x"] - need, b["y"], need, b["d"]), "E": (b["x"] + b["w"], b["y"], need, b["d"])}[side]
            d.rectangle(rect({"x": max(z[0], 0), "y": max(z[1], 0), "w": min(z[2], L), "d": min(z[3], W)}), fill=(120, 170, 220, 60))
    d.rectangle([X(0), Y(W), X(L), Y(0)], outline=(31, 42, 55), width=5)
    for b in opt["boxes"]:
        if b["kind"] == "ceiling":
            d.rectangle(rect(b), outline=(176, 140, 80), width=2)
        elif b["kind"] == "loft":
            d.rectangle(rect(b), outline=(90, 110, 160), width=2)
            d.text((X(b["x"] + 0.2), Y(b["y"] + 0.4)), "loft above", fill=(90, 110, 160), font=fs)
        elif b["kind"] != "clear":
            d.rectangle(rect(b), fill=COL.get(b["kind"], (200, 200, 200)) + (235,), outline=(60, 60, 70), width=2)
            if b["kind"] != "void":
                lab = b["name"] if b["w"] * px > 7 * len(b["name"]) else "\n".join(b["name"].split(" ", 2))
                if sizes:
                    lab += f"\n{ft(b['w'])} × {ft(b['d'])} × {ft(b['h'])}\n{mm(b['w'])} × {mm(b['d'])} × {mm(b['h'])} mm"
                d.multiline_text((X(b["x"] + b["w"] / 2), Y(b["y"] + b["d"] / 2)), lab, fill=(30, 34, 44), font=fs, anchor="mm", align="center")
    for o in r.get("openings", []):
        a, w = o["at"], o["width"]
        seg = {"S": (X(a), Y(o.get("y0", 0)), X(a + w), Y(o.get("y0", 0))), "N": (X(a), Y(o.get("y0", W)), X(a + w), Y(o.get("y0", W))),
               "W": (X(o.get("x0", 0)), Y(a), X(o.get("x0", 0)), Y(a + w)), "E": (X(o.get("x0", L)), Y(a), X(o.get("x0", L)), Y(a + w))}[o["wall"]]
        d.line(seg, fill=(120, 170, 220) if o["kind"] == "window" else (251, 248, 243), width=9)
        lx, ly = (seg[0] + seg[2]) / 2, (seg[1] + seg[3]) / 2
        d.text((lx + (14 if o["wall"] == "E" else -14 if o["wall"] == "W" else 0), ly + (14 if o["wall"] == "S" else -14 if o["wall"] == "N" else 0)),
               o.get("name", o["kind"]), fill=(80, 100, 130), font=fs, anchor={"E": "lm", "W": "rm", "S": "mt", "N": "mb"}[o["wall"]])
    low = min(opt["mins"], key=lambda g: g["gap"]) if opt["mins"] else None
    for g in opt["mins"] if zones_on else []:
        b = next((x for x in opt["boxes"] if x["name"] == g["box"]), None)
        if b:
            cx, cy = {"S": (b["x"] + b["w"] / 2, b["y"] - g["gap"] / 2), "N": (b["x"] + b["w"] / 2, b["y"] + b["d"] + g["gap"] / 2),
                      "W": (b["x"] - g["gap"] / 2, b["y"] + b["d"] / 2), "E": (b["x"] + b["w"] + g["gap"] / 2, b["y"] + b["d"] / 2)}[g["side"]]
            if spacing and g is low:
                d.multiline_text((X(cx), Y(cy)), f"{ft(g['gap'])}\n{mm(g['gap'])} mm\nnarrowest", fill=(20, 60, 130), font=fb, anchor="mm", align="center")
            else:
                d.text((X(cx), Y(cy)), ft(g["gap"]), fill=(20, 80, 150), font=f, anchor="mm")
    d.text((X(L / 2), m - 50), f"{cell['room']} {ft(L)} × {ft(W)} · {cell['category']} option {opt['n']}", fill=(31, 42, 55), font=fb, anchor="mm")
    d.text((X(L / 2), m - 30), f"{LEVEL_LABEL[opt['level']]} · {opt['type']}", fill=(90, 90, 100), font=f, anchor="mm")
    d.text((10, im.height - 66), (r.get("source_note") or "Doors / windows from the Owner's plan. ") + (r.get("unclear") or ""), fill=(120, 90, 40), font=fs)
    if zones_on:
        d.text((10, im.height - 48), "Blue = walkway (2′ beside bed, 2′6″ at its foot and in front of wardrobes / counters) · amber = door swing / opening kept clear · grey = wall / shaft", fill=(20, 80, 150), font=fs)
    d.text((10, im.height - 30), f"Scale 1 ft = {px} px", fill=(90, 90, 100), font=fs)
    bio = io.BytesIO()
    im.save(bio, "PNG")
    return bio.getvalue()


REL = {"S": {"N": "back", "W": "left", "E": "right"}, "N": {"S": "back", "E": "left", "W": "right"}, "W": {"E": "back", "N": "left", "S": "right"}, "E": {"W": "back", "S": "left", "N": "right"}}


def entry(r):
    return next((o for o in r.get("openings", []) if o["kind"] in ("door", "opening") and o.get("swing") != "out"), {"wall": "S", "at": 0.5, "width": 3})


def view_text(cell, opt):
    """What the camera at the room's door sees, wall by wall — from the fitted geometry (no AI)."""
    r = cell["room_def"]
    L, W = r["L"], r["W"]
    rel = REL[entry(r)["wall"]]
    seen = {}
    for b in opt["boxes"]:
        if b["kind"] in ("clear", "view", "void", "ceiling"):
            continue
        walls = [w for w, ok in (("W", b["x"] <= 0.1), ("E", b["x"] + b["w"] >= L - 0.1), ("S", b["y"] <= 0.1), ("N", b["y"] + b["d"] >= W - 0.1)) if ok]
        where = next((rel[w] + " wall" for w in walls if w in rel), "middle of the room" if not walls else "wall behind the camera")
        seen.setdefault(where, []).append(f"{b['name']} ({ft(b['w'])}×{ft(b['d'])})")
    for o in r.get("openings", []):
        if o["kind"] == "window" and o["wall"] in rel:
            seen.setdefault(rel[o["wall"]] + " wall", []).append(f"window {ft(o['width'])} wide")
    order = ["back wall", "left wall", "right wall", "middle of the room", "wall behind the camera"]
    return "Seen from the doorway: " + "; ".join(f"{k}: {', '.join(seen[k])}" for k in order if k in seen) + "."


def greybox_png(cell, opt, size=(1024, 768), depth=False, labels=False):
    """Grey-box perspective render: camera standing at the room's door, eye height 5′, looking into the room; real windows; furniture as true-scale boxes."""
    r = cell["room_def"]
    L, W, H = r["L"], r["W"], CEIL_H
    door = entry(r)
    tags = []
    c = door["at"] + door["width"] / 2
    wy, wx = door.get("y0", W), door.get("x0", L)  # doors on a notch edge sit inside the room outline
    cam = {"S": (c, door.get("y0", 0) + 0.4, 5.2), "N": (c, wy - 0.4, 5.2), "W": (door.get("x0", 0) + 0.4, c, 5.2), "E": (wx - 0.4, c, 5.2)}[door["wall"]]
    tgt = {"S": (L / 2, W, 2.6), "N": (L / 2, 0, 2.6), "W": (L, W / 2, 2.6), "E": (0, W / 2, 2.6)}[door["wall"]]
    fwd = [t - q for t, q in zip(tgt, cam)]
    n = math.sqrt(sum(v * v for v in fwd))
    fwd = [v / n for v in fwd]
    right = [fwd[1], -fwd[0], 0]
    rn = math.sqrt(sum(v * v for v in right)) or 1
    right = [v / rn for v in right]
    up = [right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2], right[0] * fwd[1] - right[1] * fwd[0]]
    fw, fh = size
    foc = fw / (2 * math.tan(math.radians(40)))

    def C(p):
        v = [a - b for a, b in zip(p, cam)]
        return (sum(a * b for a, b in zip(v, right)), sum(a * b for a, b in zip(v, up)), sum(a * b for a, b in zip(v, fwd)))

    quads, NEAR = [], 0.3

    def quad(pts, shade, kind="solid", layer=3):
        cs, out = [C(p) for p in pts], []
        for i, a in enumerate(cs):  # clip the polygon to z >= NEAR (Sutherland–Hodgman)
            b = cs[(i + 1) % len(cs)]
            if a[2] >= NEAR:
                out.append(a)
            if (a[2] >= NEAR) != (b[2] >= NEAR):
                t = (NEAR - a[2]) / (b[2] - a[2])
                out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(3)))
        if len(out) < 3:
            return
        xy = [(fw / 2 + foc * x / z, fh / 2 - foc * y / z) for x, y, z in out]
        quads.append((sum(z for _, _, z in out) / len(out), xy, shade, kind, layer))

    quad([(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)], 200, layer=0)
    quad([(0, 0, H), (L, 0, H), (L, W, H), (0, W, H)], 244, layer=0)
    walls = {"N": [(0, W), (L, W)], "S": [(L, 0), (0, 0)], "W": [(0, 0), (0, W)], "E": [(L, W), (L, 0)]}
    for wname, ((x0, y0), (x1, y1)) in walls.items():
        if wname == door["wall"]:
            continue
        quad([(x0, y0, 0), (x1, y1, 0), (x1, y1, H), (x0, y0, H)], {"N": 228, "S": 222, "W": 216, "E": 210}[wname], layer=1)
    for o in r.get("openings", []):
        if o["wall"] == door["wall"] or o["kind"] == "window" and False:
            continue
        a, w = o["at"], o["width"]
        z0, z1 = (3.0, 7.5) if o["kind"] == "window" else (0.02, 7.0)
        pts = {"N": [(a, W - 0.01, z0), (a + w, W - 0.01, z0), (a + w, W - 0.01, z1), (a, W - 0.01, z1)], "S": [(a, 0.01, z0), (a + w, 0.01, z0), (a + w, 0.01, z1), (a, 0.01, z1)],
               "W": [(0.01, a, z0), (0.01, a + w, z0), (0.01, a + w, z1), (0.01, a, z1)], "E": [(L - 0.01, a, z0), (L - 0.01, a + w, z0), (L - 0.01, a + w, z1), (L - 0.01, a, z1)]}[o["wall"]]
        quad(pts, 252 if o["kind"] == "window" else 150, "window" if o["kind"] == "window" else "door", layer=2)
        cz = C(tuple(sum(p[k] for p in pts) / 4 for k in range(3)))
        if labels and cz[2] > NEAR:
            tags.append(((fw / 2 + foc * cz[0] / cz[2], fh / 2 - foc * cz[1] / cz[2]), "WINDOW" if o["kind"] == "window" else "DOOR"))
    for b in opt["boxes"]:
        if b["kind"] in ("clear",):
            continue
        if b["kind"] == "ceiling":
            quad([(b["x"], b["y"], b["h"]), (b["x"] + b["w"], b["y"], b["h"]), (b["x"] + b["w"], b["y"] + b["d"], b["h"]), (b["x"], b["y"] + b["d"], b["h"])], 250, layer=1)
            continue
        x0, y0, x1, y1 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["d"]
        z0, z1 = (7.0, 9.5) if b["kind"] == "loft" else (0, max(b["h"], 0.3))
        g = {"bed": 150, "wardrobe": 120, "sofa": 140, "counter": 125, "table": 155, "storage": 125, "tv": 100, "void": 205, "loft": 130}.get(b["kind"], 140)
        quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], g + 40)
        cz = C(((x0 + x1) / 2, (y0 + y1) / 2, z1 + 0.2))
        if labels and cz[2] > NEAR and b["kind"] != "void":
            tags.append(((fw / 2 + foc * cz[0] / cz[2], fh / 2 - foc * cz[1] / cz[2]), b["name"].split(" ")[0].upper() if b["kind"] != "bed" else "BED"))
        quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], g)
        quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], g - 5)
        quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], g - 15)
        quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], g - 25)
    im = Image.new("RGB", size, (236, 236, 236))
    d = ImageDraw.Draw(im)
    zmax = max(q[0] for q in quads)
    for zd, pts, s, kind, _ in sorted(quads, key=lambda q: (q[4], -q[0])):  # floor/ceiling, walls, openings, then furniture far → near
        if depth:
            g = int(250 - 220 * min(zd / zmax, 1))
            d.polygon(pts, fill=(g, g, g))
        else:
            d.polygon(pts, fill=(s, s, s), outline=(90, 90, 90))
    for (x, y), t in tags:
        if 0 < x < fw and 0 < y < fh:
            d.text((x, y), t, fill=(200, 40, 40), font=_font(22), anchor="mm")
    bio = io.BytesIO()
    im.save(bio, "PNG")
    return bio.getvalue()
