"""LIB1 board pilot v2: FREE gates on the AI boxes already paid for (no new AI calls). Size/shape, CLIP category verify, colour-word
palette, material-word CLIP check, rooms from the taxonomy room-fit table, board-list sanity. → lib1/board_pilot_sheet_v2.png + .json
Run: /root/vv-curation-venv/bin/python curation_env/lib1_board_gates.py"""
import colorsys
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402
import taxonomy as tx  # noqa: E402
from storage import get_object  # noqa: E402

OUT = "/app/memory/product/lib1"
CATS = [k for k in tx.T if k != "other"]
COLOUR = {"sage": {"green"}, "olive": {"green"}, "emerald": {"green"}, "green": {"green"}, "teal": {"green", "blue"}, "navy": {"blue"}, "blue": {"blue"},
          "indigo": {"blue"}, "sapphire": {"blue"}, "cobalt": {"blue"}, "azure": {"blue"}, "jade": {"green"}, "forest": {"green"}, "coral": {"pink", "orange"}, "peach": {"orange", "pink"}, "wine": {"red", "purple"}, "burgundy": {"red", "purple"}, "blush": {"pink"}, "pink": {"pink"}, "rose": {"pink"}, "terracotta": {"orange", "brown", "red"}, "rust": {"orange", "brown", "red"},
          "red": {"red"}, "maroon": {"red", "brown"}, "mustard": {"yellow", "orange"}, "yellow": {"yellow"}, "ochre": {"yellow", "orange", "brown"},
          "ivory": {"white"}, "cream": {"white"}, "white": {"white"}, "pearl": {"white"}, "beige": {"white", "brown"}, "sand": {"white", "brown"},
          "charcoal": {"black", "grey"}, "black": {"black"}, "grey": {"grey"}, "gray": {"grey"}, "walnut": {"brown"}, "brown": {"brown"}, "tan": {"brown", "orange"},
          "purple": {"purple"}, "plum": {"purple"}, "lilac": {"purple"}}
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)


def family(rgb):
    r, g, b = [x / 255 for x in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if v < 0.18:
        return "black"
    if s < 0.15:
        return "white" if v > 0.8 else "grey"
    if 0.03 < h <= 0.11 and v < 0.6:
        return "brown"
    return ["red", "orange", "yellow", "green", "green", "blue", "blue", "purple", "pink", "red"][min(9, int(((h + 0.03) % 1) * 10))]


def palette(im):
    q = im.convert("RGB").resize((64, 64)).quantize(6)
    pal, counts = q.getpalette(), sorted(q.getcolors(), reverse=True)
    return {family(pal[3 * i:3 * i + 3]) for n, i in counts if n / 4096 >= 0.10}


DEEP = {"sapphire", "navy", "cobalt", "forest", "emerald", "wine", "burgundy", "charcoal"}
PALE = {"blush", "powder", "pastel", "ivory", "cream", "sage"}


def tones(im):  # dominant colours (≥10%) as (family, HLS lightness)
    import colorsys
    q = im.convert("RGB").resize((64, 64)).quantize(6)
    pal, counts = q.getpalette(), sorted(q.getcolors(), reverse=True)
    return [(family(pal[3 * i:3 * i + 3]), colorsys.rgb_to_hls(*[c / 255 for c in pal[3 * i:3 * i + 3]])[1]) for n, i in counts if n / 4096 >= 0.10]


def colour_ok(name, crop):  # hue family, plus deep words need a dark dominant colour and pale words a light one
    ws = [w_ for w_ in norm(name).split() if w_ in COLOUR or w_ in DEEP or w_ in PALE]
    if not ws:
        return True
    t = tones(crop)
    for w_ in ws:
        fam = COLOUR.get(w_)
        ok = [L for f, L in t if not fam or f in fam]
        if w_ in DEEP:
            ok = [L for L in ok if L < 0.40]
        elif w_ in PALE:
            ok = [L for L in ok if L >= 0.65]
        if ok:
            return True
    return False


def norm(t):
    return " ".join(tx.words(t))


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    TC = C._group([[f"a photo of a {p}" for p in tx.T[k][2][:3]] for k in CATS])
    docs = [d for d in db.lib1_board_ai.find({"v": 2, "pilot": True}, {"_id": 0})]
    pick = json.load(open(f"{OUT}/ai_pilot_pick.json"))["boards"]
    docs.sort(key=lambda d: pick.index(d["asset_id"]) if d["asset_id"] in pick else 99)
    out, tot_acc, tot_list, got_list, flagged = [], 0, 0, 0, 0
    for d in docs:
        a = db.assets.find_one({"id": d["asset_id"]}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        full = Image.open(io.BytesIO(get_object((v.get("large") or v.get("original"))["path"])[0])).convert("RGB")
        sx, sy = full.width / (d.get("w") or full.width), full.height / (d.get("h") or full.height)
        b = db.boards.find_one({"code": d["board"]}, {"_id": 0, "room": 1, "rooms": 1}) or {}
        broom = b.get("room") or (b.get("rooms") or [None])[0]
        listed = {norm(n): n for n in d.get("board_items") or []}
        rows = []
        for p in d.get("products") or []:
            x0, y0, x1, y1 = p["box"]
            src = (v.get("original") or {}).get("w") or d.get("w") or full.width
            k_ = src / (d.get("w") or full.width)
            w, h = (x1 - x0) * k_, (y1 - y0) * k_  # size gate at source (original) resolution
            bw, bh = (d.get("w") or full.width) * k_, (d.get("h") or full.height) * k_
            x0, x1, y0, y1 = int(x0 * sx), int(x1 * sx), int(y0 * sy), int(y1 * sy)
            item = listed.get(norm(p["name"])) or next((n for k, n in listed.items() if k and (k in norm(p["name"]) or norm(p["name"]) in k)), None)
            name = item or p["name"]
            cat = tx.of(name) or p.get("category")
            why = None
            if min(w, h) < 160 or max(w, h) > 3 * max(1, min(w, h)) or w * h < float(os.environ.get("LIB1_MIN_AREA", "0.015")) * bw * bh:
                why = "size/shape"
            crop = full.crop((x0, y0, x1, y1)) if x1 > x0 and y1 > y0 else None
            if not why and cat in CATS:
                e = C.embed([crop])[0]
                pc = C._soft(100 * TC @ e)
                o = list(np.argsort(-pc))
                k = CATS.index(cat)
                if not (o[0] == k or (o[1] == k and pc[k] - pc[o[2]] >= 0.1)):
                    why = f"CLIP says {tx.label(CATS[o[0]])}"
                mats = tx.materials_in(name)
                if not why and mats:
                    lab = tx.label(cat).lower()
                    t = C._text([f"a photo of a {' '.join(mats)} {lab}", f"a photo of a {lab}"])
                    s = t @ e
                    if s[0] <= s[1]:
                        why = f"not {'/'.join(mats)}"
            elif not why:
                why = "unknown category"
            cols = {COLOUR[w_] for w_ in norm(name).split() if w_ in COLOUR} if False else [COLOUR[w_] for w_ in norm(name).split() if w_ in COLOUR]
            if not why and cols and not any(c & palette(crop) for c in cols):
                why = "colour doesn't match"
            fit = tx.rooms(cat) if cat else []
            rooms = [broom] if broom and broom in fit else (fit[:2] or ["Whole home"])
            rows.append({"name": name, "listed": bool(item), "category": cat, "rooms": rooms, "box": [x0, y0, x1, y1], "accepted": not why, "why": why})
        acc = [r for r in rows if r["accepted"]]
        hit = {r["name"] for r in acc if r["listed"]}
        found = {r["name"] for r in rows if r["listed"]}
        flag = bool(listed) and len(found) < 0.3 * len(listed)
        if flag:
            acc, hit = [], set()  # item list doesn't match the picture → Need a look, never invented products
        flagged += flag
        tot_acc += len(acc)
        tot_list += len(listed)
        got_list += len(hit)
        out.append({"board": d["board"], "source": d["source"], "asset_id": d["asset_id"], "flag": "item list doesn't match picture" if flag else None,
                    "listed": len(listed), "listed_with_crop": len(hit), "rows": rows, "_img": full})
    W, H = 1920, 300
    sheet = Image.new("RGB", (W, H * len(out)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, o in enumerate(out):
        y = i * H
        dr.rectangle([0, y, W - 1, y + H - 1], outline=(220, 214, 204))
        t = o["_img"].copy()
        t.thumbnail((260, 260))
        sheet.paste(t, (6, y + 6))
        rej = [r for r in o["rows"] if not r["accepted"]]
        dr.text((280, y + 6), f"V{i + 1:02d} {o['board']} · {o['source']} · listed {o['listed']} · with crop {o['listed_with_crop']} · rejected {len(rej)}"
                + (f" · FLAG: {o['flag']}" if o["flag"] else ""), font=FB, fill=(180, 40, 40) if o["flag"] else (20, 20, 20))
        dr.text((280, y + 26), ("rejected: " + "; ".join(f"{r['name'][:18]} ({r['why']})" for r in rej))[:230], font=F, fill=(150, 110, 60))
        if o["flag"]:
            continue
        for j, r in enumerate([r for r in o["rows"] if r["accepted"]][:10]):
            c = o["_img"].crop(tuple(r["box"]))
            c.thumbnail((150, 150))
            sheet.paste(c, (280 + j * 162, y + 50))
            dr.text((280 + j * 162, y + 205), f"{j + 1}. {r['name'][:20]}", font=F, fill=(20, 20, 20))
            dr.text((280 + j * 162, y + 222), (tx.label(r["category"]) if r["category"] else "-")[:20], font=F, fill=(90, 80, 70))
            dr.text((280 + j * 162, y + 239), ", ".join(r["rooms"])[:22], font=F, fill=(90, 80, 70))
    sheet.save(f"{OUT}/board_pilot_sheet_v2.png")
    for o in out:
        o.pop("_img")
    json.dump({"boards": out, "accepted_crops": tot_acc, "listed_items": tot_list, "listed_with_crop": got_list, "flagged": flagged}, open(f"{OUT}/board_pilot_sheet_v2.json", "w"), indent=1)
    print(f"accepted {tot_acc} · recall {got_list}/{tot_list} = {100 * got_list / max(1, tot_list):.0f}% · flagged {flagged}", flush=True)




def gates(p, name, cat, full, sx, sy, k_, bw, bh, TC):
    """→ (why or None, crop, clip embedding)."""
    x0, y0, x1, y1 = p["box"]
    w, h = (x1 - x0) * k_, (y1 - y0) * k_
    bx = (int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))
    crop = full.crop(bx) if bx[2] > bx[0] and bx[3] > bx[1] else None
    if crop is None or min(w, h) < float(os.environ.get("LIB1_MIN_SIDE", "160")) or max(w, h) > 3 * max(1, min(w, h)) or w * h < float(os.environ.get("LIB1_MIN_AREA", "0.005")) * bw * bh:
        return "size/shape", crop, None, bx
    if cat not in CATS:
        return "unknown category", crop, None, bx
    e = C.embed([crop])[0]
    pc = C._soft(100 * TC @ e)
    o = list(np.argsort(-pc))
    k = CATS.index(cat)
    if not (o[0] == k or (o[1] == k and pc[k] - pc[o[2]] >= 0.1)):
        return f"CLIP says {tx.label(CATS[o[0]])}", crop, e, bx
    return item_gates(name, cat, crop, e), crop, e, bx


def item_gates(name, cat, crop, e):
    mats = tx.materials_in(name)
    if mats:
        lab = tx.label(cat).lower()
        s = C._text([f"a photo of a {' '.join(mats)} {lab}", f"a photo of a {lab}"]) @ e
        if s[0] <= s[1]:
            return f"not {'/'.join(mats)}"
    if not colour_ok(name, crop):
        return "colour doesn't match"
    return None


def main3():
    """v3: set-of-marks numbered items + category fill from all accepted crops of the board (v2 + v3 boxes)."""
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    TC = C._group([[f"a photo of a {p}" for p in tx.T[k][2][:3]] for k in CATS])
    pick = json.load(open(f"{OUT}/ai_pilot_pick.json"))["boards"]
    out, T = [], {"accepted": 0, "listed": 0, "with_crop": 0, "flagged": 0, "woa_unlisted": 0}
    for aid in pick:
        d = db.lib1_board_ai.find_one({"asset_id": aid}, {"_id": 0})
        v3 = d.get(KEY) or {}
        a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        full = Image.open(io.BytesIO(get_object((v.get("large") or v.get("original"))["path"])[0])).convert("RGB")
        sx, sy = full.width / (v3.get("w") or full.width), full.height / (v3.get("h") or full.height)
        k_ = ((v.get("original") or {}).get("w") or full.width) / (v3.get("w") or full.width)
        bw, bh = (v3.get("w") or full.width) * k_, (v3.get("h") or full.height) * k_
        b = db.boards.find_one({"code": d["board"]}, {"_id": 0, "room": 1, "rooms": 1}) or {}
        broom = b.get("room") or (b.get("rooms") or [None])[0]
        names = v3.get("names") or d.get("board_items") or []
        rows = []
        for p in v3.get("products") or []:
            name = p["name"]
            cat = (tx.of(name) if p.get("listed") else None) or p.get("category")
            why, crop, e, bx = gates(p, name, cat, full, sx, sy, k_, bw, bh, TC)
            rows.append({"name": name, "listed": bool(p.get("listed")), "category": cat, "box": list(bx), "accepted": not why, "why": why, "_crop": crop, "_e": e, "src": KEY,
                         "low_res": min(p["box"][2] - p["box"][0], p["box"][3] - p["box"][1]) * k_ < 200, "conf": p.get("conf")})
        for p in (d.get("products") or []) if KEY == "v3" else []:  # the v2 boxes already paid for (same image size) — candidates for the category fill
            cat = p.get("category") or tx.of(p["name"])
            why, crop, e, bx = gates(p, p["name"], cat, full, sx, sy, k_, bw, bh, TC)
            if not why:
                rows.append({"name": p["name"], "listed": False, "category": cat, "box": list(bx), "accepted": True, "why": None, "_crop": crop, "_e": e, "src": "v2"})
        found = {r["name"] for r in rows if r["listed"] and r["src"] == KEY}
        flag = bool(names) and len(found) < 0.3 * len(set(names))
        assigned = {}
        for r in rows:  # a numbered item that passed its own gates keeps its box
            if r["accepted"] and r["listed"] and r["name"] not in assigned:
                assigned[r["name"]] = r
        used = {id(r) for r in assigned.values()}
        for n in dict.fromkeys(names):  # category fill: same-category accepted crop that passes THIS item's colour/material gates
            if n in assigned or flag:
                continue
            cat = tx.of(n)
            cands = [r for r in rows if r["accepted"] and id(r) not in used and r["category"] == cat and not item_gates(n, cat, r["_crop"], r["_e"])]
            if cands:
                t = C._text([f"a photo of a {n}"])[0]
                best = max(cands, key=lambda r: float(t @ r["_e"]))
                assigned[n] = {**best, "filled_for": n}
                used.add(id(best))
        acc = [] if flag else list(assigned.items())
        woa = [] if flag else [r for r in rows if r["accepted"] and id(r) not in used and not r["listed"]]
        fit = lambda c: ([broom] if broom and broom in tx.rooms(c) else (tx.rooms(c)[:2] or ["Whole home"])) if c else ["Whole home"]  # noqa: E731
        T["accepted"] += len(acc)
        T["listed"] += len(set(names))
        T["with_crop"] += len(acc)
        T["flagged"] += flag
        T["woa_unlisted"] += len(woa)
        out.append({"board": d["board"], "source": d.get("source"), "asset_id": aid, "flag": "item list doesn't match picture" if flag else None, "listed": len(set(names)),
                    "items": [{"item": n, "category": r["category"], "rooms": fit(r["category"]), "box": r["box"], "how": "category fill" if r.get("filled_for") else "numbered", "from": r["src"], "low_res": r.get("low_res")} for n, r in acc],
                    "woa_unlisted": [{"category": r["category"], "rooms": fit(r["category"]), "box": r["box"], "conf": r.get("conf"), "low_res": r.get("low_res")} for r in woa],
                    "rejected": [{"name": r["name"], "why": r["why"]} for r in rows if not r["accepted"]], "_img": full, "_acc": acc, "_woa": woa})
    W, H = 1920, 300
    sheet = Image.new("RGB", (W, H * len(out)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, o in enumerate(out):
        y = i * H
        dr.rectangle([0, y, W - 1, y + H - 1], outline=(220, 214, 204))
        t = o["_img"].copy()
        t.thumbnail((260, 260))
        sheet.paste(t, (6, y + 6))
        dr.text((280, y + 6), f"W{i + 1:02d} {o['board']} · {o['source']} · listed {o['listed']} · with crop {len(o['items'])} · unlisted→WoA {len(o['woa_unlisted'])}"
                + (f" · FLAG: {o['flag']}" if o["flag"] else ""), font=FB, fill=(180, 40, 40) if o["flag"] else (20, 20, 20))
        dr.text((280, y + 26), ("rejected: " + "; ".join(f"{r['name'][:16]} ({r['why']})" for r in o["rejected"]))[:230], font=F, fill=(150, 110, 60))
        for j, (n, r) in enumerate((o["_acc"] + [(f"seen: {tx.label(r['category']) if r['category'] else '?'}", r) for r in o["_woa"]])[:10]):
            c = r["_crop"].copy()
            c.thumbnail((150, 150))
            sheet.paste(c, (280 + j * 162, y + 50))
            dr.text((280 + j * 162, y + 205), f"{j + 1}. {n[:20]}", font=F, fill=(20, 20, 20))
            dr.text((280 + j * 162, y + 222), f"{tx.label(r['category']) if r['category'] else '-'}"[:20], font=F, fill=(90, 80, 70))
            dr.text((280 + j * 162, y + 239), ("fill · " if r.get("filled_for") else "") + r["src"] + (" · low_res" if r.get("low_res") else ""), font=F, fill=(90, 80, 70))
    sheet.save(f"{OUT}/board_pilot_sheet_{KEY}.png")
    for o in out:
        o.pop("_img")
        o.pop("_acc")
        o.pop("_woa")
    T["recall_pct"] = round(100 * T["with_crop"] / max(1, T["listed"]), 1)
    T["inr_per_board"] = round(sum((db.lib1_board_ai.find_one({"asset_id": a_}, {f"{KEY}.inr": 1}) or {}).get(KEY, {}).get("inr", 0) for a_ in pick) / len(pick), 3)
    json.dump({"totals": T, "boards": out}, open(f"{OUT}/board_pilot_sheet_{KEY}.json", "w"), indent=1, default=str)
    print(T, flush=True)



def main_full():
    """FULL board run gates (v3 boxes, small-item variant via env): per board → db.lib1_board_results {items (listed), seen_products, flag};
    then the 60-crop review sheet (seed 60). Nothing is stored as a file or filed into WoA here. Resumable."""
    import random
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    TC = C._group([[f"a photo of a {p}" for p in tx.T[k][2][:3]] for k in CATS])
    done = set(db.lib1_board_results.distinct("asset_id"))
    for d in db.lib1_board_ai.find({"v3": {"$exists": True}, "dup_of": None}, {"_id": 0}):
        if d["asset_id"] in done:
            continue
        v3, aid = d["v3"], d["asset_id"]
        a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        try:
            full = Image.open(io.BytesIO(get_object((v.get("large") or v.get("original"))["path"])[0])).convert("RGB")
        except Exception:  # noqa: BLE001
            continue
        sx, sy = full.width / (v3.get("w") or full.width), full.height / (v3.get("h") or full.height)
        k_ = ((v.get("original") or {}).get("w") or full.width) / (v3.get("w") or full.width)
        bw, bh = (v3.get("w") or full.width) * k_, (v3.get("h") or full.height) * k_
        b = db.boards.find_one({"code": d["board"]}, {"_id": 0, "room": 1, "rooms": 1}) or {}
        broom = b.get("room") or (b.get("rooms") or [None])[0]
        names = v3.get("names") or []
        rows = []
        for p in v3.get("products") or []:
            cat = (tx.of(p["name"]) if p.get("listed") else None) or p.get("category")
            why, crop, e, bx = gates(p, p["name"], cat, full, sx, sy, k_, bw, bh, TC)
            rows.append({"name": p["name"], "listed": bool(p.get("listed")), "category": cat, "box": list(bx), "accepted": not why, "why": why, "_crop": crop, "_e": e,
                         "low_res": min(p["box"][2] - p["box"][0], p["box"][3] - p["box"][1]) * k_ < 200, "conf": p.get("conf")})
        found = {r["name"] for r in rows if r["listed"]}
        flag = bool(names) and len(found) < 0.3 * len(set(names))
        assigned, used = {}, set()
        for r in rows:
            if r["accepted"] and r["listed"] and r["name"] not in assigned and not flag:
                assigned[r["name"]] = r
                used.add(id(r))
        for n in dict.fromkeys(names):
            if n in assigned or flag:
                continue
            cat = tx.of(n)
            cands = [r for r in rows if r["accepted"] and id(r) not in used and r["category"] == cat and not item_gates(n, cat, r["_crop"], r["_e"])]
            if cands:
                t = C._text([f"a photo of a {n}"])[0]
                best = max(cands, key=lambda r: float(t @ r["_e"]))
                assigned[n] = {**best, "filled_for": n}
                used.add(id(best))
        fit = lambda c: ([broom] if broom and broom in tx.rooms(c) else (tx.rooms(c)[:2] or ["Whole home"])) if c else ["Whole home"]  # noqa: E731
        pub = lambda r: {"category": r["category"], "rooms": fit(r["category"]), "box": r["box"], "low_res": r["low_res"], "conf": r.get("conf")}  # noqa: E731
        db.lib1_board_results.update_one({"asset_id": aid}, {"$set": {
            "asset_id": aid, "board": d["board"], "source": d.get("source"), "flag": "item list doesn't match picture" if flag else None, "listed": len(set(names)),
            "items": [{"item": n, **pub(r), "how": "category fill" if r.get("filled_for") else "numbered"} for n, r in assigned.items()],
            "seen_products": [pub(r) for r in rows if r["accepted"] and id(r) not in used],  # separate from the board's item list (never edits it)
            "rejected": len([r for r in rows if not r["accepted"]])}}, upsert=True)
    res = list(db.lib1_board_results.find({}, {"_id": 0}))
    crops = [(r, "item", x) for r in res for x in r["items"]] + [(r, "seen", x) for r in res for x in r["seen_products"]]
    pick = random.Random(60).sample(crops, min(60, len(crops)))
    W, H = 640, 200
    sheet = Image.new("RGB", (3 * W, H * 20), "white")
    dr = ImageDraw.Draw(sheet)
    js = []
    for i, (r, kind, x) in enumerate(pick):
        a = db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        full = Image.open(io.BytesIO(get_object((v.get("large") or v.get("original"))["path"])[0])).convert("RGB")
        c = full.crop(tuple(x["box"]))
        c.thumbnail((180, 180))
        X, Y = (i % 3) * W, (i // 3) * H
        dr.rectangle([X, Y, X + W - 1, Y + H - 1], outline=(220, 214, 204))
        sheet.paste(c, (X + 6, Y + 6))
        lines = [f"{i + 1:02d} {x.get('item') or 'seen product'}"[:44], f"{tx.label(x['category']) if x['category'] else '-'} · {kind}{' · low_res' if x['low_res'] else ''}",
                 f"board {r['board']} · {r['source']}", "fills " + ", ".join(x["rooms"][:3])]
        for j, t in enumerate(lines):
            dr.text((X + 196, Y + 10 + 22 * j), t, font=FB if j == 0 else F, fill=(20, 20, 20) if j == 0 else (90, 80, 70))
        js.append({"n": i + 1, "board": r["board"], "source": r["source"], "asset_id": r["asset_id"], "kind": kind, **x})
    sheet.save(f"{OUT}/crop_sheet.png")
    tot = {"boards": len(res), "flagged": sum(bool(r["flag"]) for r in res), "listed": sum(r["listed"] for r in res), "items_with_crop": sum(len(r["items"]) for r in res),
           "listed_matching": sum(r["listed"] for r in res if not r["flag"]), "items_matching": sum(len(r["items"]) for r in res if not r["flag"]),
           "seen_products": sum(len(r["seen_products"]) for r in res), "low_res": sum(x["low_res"] for r in res for x in r["items"] + r["seen_products"])}
    json.dump({"totals": tot, "crops": js}, open(f"{OUT}/crop_sheet.json", "w"), indent=1, default=str)
    print(tot, flush=True)


if __name__ == "__main__":
    KEY = "v4" if "--v4" in sys.argv else "v3"
    main_full() if "--full" in sys.argv else main3() if ("--v3" in sys.argv or "--v4" in sys.argv) else main()
