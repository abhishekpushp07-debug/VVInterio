"""Preview-only helper: contact sheet of pictures (by query) for human review. python tests/pictures_sheet.py '<json query>' out.jpg [n] [seed]"""
import io
import json
import random
import sys

import requests
from PIL import Image, ImageDraw

sys.path.insert(0, "/app/backend")
from pictures_job import db  # noqa: E402

q = json.loads(sys.argv[1])
out = sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
docs = list(db.pictures.find(q, {"_id": 0, "id": 1, "display": 1, "preview_url": 1, "asset_id": 1, "room_class": 1, "style": 1, "reject_reasons": 1, "quality": 1, "room_conf": 1}))
random.Random(seed).shuffle(docs)
docs = docs[:n]
W, H, C = 300, 225, 5
sheet = Image.new("RGB", (W * C, (H + 30) * ((len(docs) + C - 1) // C)), "white")
dr = ImageDraw.Draw(sheet)
for i, d in enumerate(docs):
    url = (d.get("display") or {}).get("thumb") or d.get("preview_url")
    try:
        if not url and d.get("asset_id"):
            from storage import get_object
            a = db.assets.find_one({"id": d["asset_id"]})
            data, _ = get_object(a["variants"]["thumb"]["path"])
        else:
            data = requests.get(url, timeout=20).content
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((W, H))
        x, y = (i % C) * W, (i // C) * (H + 30)
        sheet.paste(im, (x + (W - im.width) // 2, y))
        q_ = d.get("quality") or {}
        dr.text((x + 4, y + H + 2), f"{i} {d.get('room_class')} {d.get('room_conf')} p{q_.get('people')}", fill="black")
        dr.text((x + 4, y + H + 15), f"{d.get('style')} {','.join(d.get('reject_reasons') or [])}"[:48], fill="black")
    except Exception as e:  # noqa: BLE001
        dr.text(((i % C) * W + 4, (i // C) * (H + 30) + 4), f"{i} err {type(e).__name__}", fill="red")
sheet.save(out, quality=70)
print(json.dumps([d["id"] for d in docs]))
