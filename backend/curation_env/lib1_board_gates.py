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
          "indigo": {"blue"}, "blush": {"pink"}, "pink": {"pink"}, "rose": {"pink"}, "terracotta": {"orange", "brown", "red"}, "rust": {"orange", "brown", "red"},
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


if __name__ == "__main__":
    main()
