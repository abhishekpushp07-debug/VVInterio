"""Contact sheet for the ID2 coherence review: one row per design (number, name, palette) + its 6-picture card set. python tests/designs_sheet.py minimal out.jpg"""
import io
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from designs_assign import db  # noqa: E402
from storage import get_object  # noqa: E402

W, H, LAB = 230, 160, 260
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")


def font(size):
    for f in os.listdir(FONT):
        if f.lower().startswith("manrope") and f.endswith(".ttf"):
            return ImageFont.truetype(os.path.join(FONT, f), size)
    return ImageFont.load_default()


def thumb(p):
    try:
        if p.get("asset_id"):
            a = db.assets.find_one({"id": p["asset_id"]}, {"variants": 1})
            data = get_object(a["variants"]["card"]["path"])[0]
        else:
            data = requests.get((p.get("display") or {}).get("thumb"), timeout=20).content
        im = Image.open(io.BytesIO(data)).convert("RGB")
        r = max(W / im.width, H / im.height)
        im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1))
        x, y = (im.width - W) // 2, (im.height - H) // 2
        return im.crop((x, y, x + W, y + H))
    except Exception:  # noqa: BLE001
        return Image.new("RGB", (W, H), "#dddddd")


def sheet(level, out):
    ds = list(db.indesign_styles.find({"theme": level, "code": {"$exists": True}}, {"_id": 0}).sort("order", 1))
    ids = [x for d in ds for x in d.get("card_set", [])]
    pics = {p["id"]: p for p in db.pictures.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "asset_id": 1, "display": 1, "room_class": 1})}
    with ThreadPoolExecutor(8) as ex:
        th = dict(zip(ids, ex.map(lambda i: thumb(pics[i]) if i in pics else Image.new("RGB", (W, H), "#dddddd"), ids)))
    img = Image.new("RGB", (LAB + 6 * (W + 4), len(ds) * (H + 6)), "white")
    dr, f1, f2 = ImageDraw.Draw(img), font(22), font(15)
    for r, d in enumerate(ds):
        y = r * (H + 6)
        dr.text((8, y + 8), f"{d['code']} {d.get('status', '')}", fill="#111", font=f1)
        dr.text((8, y + 40), d["name"], fill="#333", font=f2)
        for k, h in enumerate(d.get("palette", [])[:6]):
            dr.rectangle([8 + k * 36, y + 70, 40 + k * 36, y + 100], fill=h, outline="#999")
        dr.text((8, y + 110), f"coh {d.get('coherence')} · {d.get('kitchen_shape') or '-'}", fill="#555", font=f2)
        for c, pid in enumerate(d.get("card_set", [])):
            img.paste(th[pid], (LAB + c * (W + 4), y))
            dr.text((LAB + c * (W + 4) + 4, y + H - 20), f"{c}:{(pics.get(pid) or {}).get('room_class', '')}", fill="white", font=f2, stroke_width=2, stroke_fill="black")
    img.save(out, quality=82)
    return out


if __name__ == "__main__":
    print(sheet(sys.argv[1], sys.argv[2]))
