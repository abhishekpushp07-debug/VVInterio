"""ENG0 evidence: contact sheets. python eng0_sheets.py fills [n]  |  ai"""
import io
import json
import random
import sys
import textwrap

import requests
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from pymongo import MongoClient  # noqa: E402
import os  # noqa: E402
from storage import get_object  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
OUT = "/app/test_reports/eng0"


def img_of_picture(pid):
    p = db.pictures.find_one({"id": pid}, {"_id": 0, "display": 1, "asset_id": 1})
    a = db.assets.find_one({"id": p.get("asset_id")}, {"_id": 0, "variants": 1}) if p.get("asset_id") else None
    if a and (a.get("variants") or {}).get("card"):
        return Image.open(io.BytesIO(get_object(a["variants"]["card"]["path"])[0])).convert("RGB")
    src = (p.get("display") or {}).get("src")
    return Image.open(io.BytesIO(requests.get(src, timeout=30).content)).convert("RGB")


def grid(items, path, cols=4, w=360, h=270, cap=86):
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + cap)), (251, 248, 243))
    d = ImageDraw.Draw(sheet)
    for i, (im, text) in enumerate(items):
        x, y = (i % cols) * w, (i // cols) * (h + cap)
        if im:
            im = im.copy()
            im.thumbnail((w - 8, h - 8))
            sheet.paste(im, (x + (w - im.width) // 2, y + 4))
        d.multiline_text((x + 6, y + h + 2), "\n".join(textwrap.wrap(text, 50)[:5]), fill=(31, 42, 55), font=FONT)
    sheet.save(path, quality=72)
    return path


def fills(n=24):
    d = json.load(open("/tmp/sheet.json"))
    slots = [(c, s) for c in d["cells"] for s in c["slots"] if s["fill"]]
    random.seed(11)
    pick = random.sample(slots, min(n, len(slots)))
    items = []
    for k, (c, s) in enumerate(pick):
        try:
            im = img_of_picture(s["fill"]["picture_id"])
        except Exception:
            im = None
        items.append((im, f"#{k + 1} {c['room']} · {c['category']} · {s['level_label']} · {s['type']}  →  {s['fill']['reason'][:90]}"))
    print(grid(items, f"{OUT}/db_fill_sample.jpg"))


def ai():
    pics = list(db.eng0_pictures.find({"source": "ai", "judge.scores": {"$exists": True}, "archived": {"$exists": False}}, {"_id": 0}))
    pics.sort(key=lambda p: -p["judge"]["mean"])
    for name, sel in (("ai_best15", pics[:15]), ("ai_worst5", pics[-5:])):
        items = []
        for p in sel:
            im = Image.open(io.BytesIO(get_object(p["path"])[0])).convert("RGB")
            j = p["judge"]
            items.append((im, f"{'PASS' if j['pass'] else 'FAIL'} {j['mean']} · {p['model']} · {p['method']} · {p['room']} {p['category']} · {p['level']} · {'; '.join(j.get('reasons') or [])[:120]}"))
        print(grid(items, f"{OUT}/{name}.jpg", cols=5 if name == "ai_best15" else 5, w=400, h=300, cap=100))


if __name__ == "__main__":
    fills(int(sys.argv[2]) if len(sys.argv) > 2 else 24) if sys.argv[1] == "fills" else ai()
