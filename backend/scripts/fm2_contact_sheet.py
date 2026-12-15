"""Contact sheet of FM2 curation choices: picture + option caption + room / type / level (for the Owner's review)."""
import io
import json
import sys

import requests
from dotenv import dotenv_values
from PIL import Image, ImageDraw, ImageFont

E = dotenv_values("/app/backend/.env")
API = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"] + "/api"
H = {"Authorization": "Bearer " + requests.post(f"{API}/auth/login", json={"email": "designer@vvinterio.test", "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]}
rows, out = json.load(open(sys.argv[1])), sys.argv[2]
COLS, W, PH, TH = 5, 360, 240, 92
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
asset = {}
for r in rows:
    lib = requests.get(f"{API}/fm2/library", headers=H, params={"room": r["card"]["room"], "level": r["card"]["level"], "size": r["card"]["size"], "page": 0}).json()
    pg = 0
    while r["picture_id"] not in asset:
        asset.update({c["id"]: c["picture"] for c in lib["cards"]})
        if r["picture_id"] in asset or not lib["more"]:
            break
        pg += 1
        lib = requests.get(f"{API}/fm2/library", headers=H, params={"room": r["card"]["room"], "level": r["card"]["level"], "size": r["card"]["size"], "page": pg}).json()
n = len(rows)
sheet = Image.new("RGB", (COLS * W + 20, ((n + COLS - 1) // COLS) * (PH + TH) + 70), "#f6f3ee")
d = ImageDraw.Draw(sheet)
d.text((12, 14), f"FM2 curation · OWNER-3BHK · {n} new choices (Designer, Choose from library) — picture · option caption · room / type / level", font=FB, fill="#222")
for i, r in enumerate(rows):
    x, y = 10 + (i % COLS) * W, 50 + (i // COLS) * (PH + TH)
    try:
        p = asset[r["picture_id"]]
        u = p["display"]["card"] if p.get("display") else f"{API}/media/{p['asset_id']}/card"
        im = Image.open(io.BytesIO(requests.get(u, headers=H if u.startswith(API) else None, timeout=30).content)).convert("RGB")
        from PIL import ImageOps
        im = ImageOps.fit(im, (W - 10, PH), Image.LANCZOS)
        sheet.paste(im, (x, y))
    except Exception as e:  # noqa: BLE001
        d.text((x + 10, y + 100), f"picture missing: {e}"[:50], font=F, fill="#a00")
    d.text((x, y + PH + 4), f"{i + 1}. {r['room']} · {r['category']} · {r['level']}", font=FB, fill="#222")
    cap = r["caption"]
    d.text((x, y + PH + 22), cap[:46], font=F, fill="#333")
    d.text((x, y + PH + 38), cap[46:92], font=F, fill="#333")
    d.text((x, y + PH + 56), f"option: {r['type']} · card: {r['card']['room']} {r['card']['size']} {r['card']['type']}"[:52], font=F, fill="#666")
sheet.save(out, quality=82)
print(out, sheet.size)
