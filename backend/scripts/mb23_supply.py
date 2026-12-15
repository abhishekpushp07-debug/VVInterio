"""MB23 supply (preview curation, add-only, no paid AI):
  materials — CC0 texture swatches from Poly Haven (diffuse 1k JPG) → assets (source mb23-material) + board_materials, credited
  cutouts   — ingest the rembg cut-outs made in the curation venv (curation_env/mb23_cutouts.py) → assets (source mb23-cutout) + board_cutouts
python scripts/mb23_supply.py materials|cutouts"""
import io
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from pymongo import MongoClient  # noqa: E402

from media import make_asset  # noqa: E402

DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
KEEP = ["veneer", "oak", "walnut", "teak", "plank", "parquet", "herringbone", "marble", "terrazzo", "plaster", "linen", "fabric", "velvet", "leather", "rattan",
        "wicker", "cane", "tile", "brick wall", "stone wall", "travertine", "limestone", "sandstone", "granite", "bamboo", "cotton", "wool", "jute", "wood floor",
        "painted", "brass", "copper", "beige", "cream", "white", "lime", "clay", "terracotta", "rug", "carpet", "laminate"]
DROP = ["asphalt", "asbestos", "corrugated", "container", "factory", "dirty", "bark", "rust", "aerial", "pavement", "crosswalk", "damaged", "rock", "ground", "forest",
        "anti", "garage", "road", "moss", "mud", "sand", "grass", "snow", "gravel", "cliff", "broken", "worn", "old", "scratched", "stained", "sheet", "metal plate"]
CATS = {"wood": 22, "fabric": 16, "marble": 12, "stone": 10, "plaster-concrete": 12, "tiles": 14, "metal": 4, "brick": 6, "floor": 14, "wall": 10}
UA = {"User-Agent": "VV-Interio-board-supply/1.0"}


def tone(img):
    s = img.convert("RGB").resize((32, 32))
    px = list(s.getdata())
    r, g, b = (sum(p[i] for p in px) / len(px) for i in range(3))
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return {"hex": "#%02X%02X%02X" % (round(r), round(g), round(b)), "lum": round(lum), "tone": "light" if lum > 170 else "dark" if lum < 90 else "mid",
            "warm": r > b + 8}


def materials():
    seen = set(DB.board_materials.distinct("source_id"))
    added = 0
    for cat, n in CATS.items():
        ids = [(k, v) for k, v in requests.get(f"https://api.polyhaven.com/assets?t=textures&c={cat}", headers=UA, timeout=60).json().items()
               if any(w in (v.get("name") or k).lower() for w in KEEP) and not any(w in (v.get("name") or k).lower() for w in DROP)]
        ids = sorted(ids, key=lambda kv: -kv[1].get("download_count", 0))[:n]
        for pid, meta in ids:
            if pid in seen:
                continue
            url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{pid}/{pid}_diff_1k.jpg"
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code != 200 or len(r.content) < 5000:
                continue
            img = Image.open(io.BytesIO(r.content))
            a = make_asset("mb23-material", f"polyhaven/{pid}", r.content, "image/jpeg", {"mb23": {"kind": "material", "category": cat}})
            a.update({"status": "stored", "audience": "Private", "rights": "CC0 — Poly Haven", "classification": "material"})
            DB.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
            DB.board_materials.update_one({"id": f"ph-{pid}"}, {"$setOnInsert": {
                "id": f"ph-{pid}", "source": "polyhaven", "source_id": pid, "name": meta.get("name") or pid, "category": cat, "tags": meta.get("tags", [])[:8],
                "asset_id": a["id"], "licence": "CC0", "credit": "Materials: Poly Haven (CC0)", "url": f"https://polyhaven.com/a/{pid}",
                **tone(img), "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}}, upsert=True)
            added += 1
    print("materials added", added, "total", DB.board_materials.count_documents({}))


def cutouts():
    man = json.load(open("/tmp/mb23_cutouts/manifest.json"))
    added = 0
    for m in man:
        cid = f"co-{m['item_key'].replace(':', '-')}"
        if DB.board_cutouts.find_one({"id": cid}):
            continue
        data = open(m["png"], "rb").read()
        a = make_asset("mb23-cutout", f"cutout/{m['item_key']}", data, "image/png", {"mb23": {"kind": "cutout", "item": m["item_key"]}})
        a.update({"status": "stored", "audience": "Private", "rights": "VV Interio library photo (background removed)", "classification": "cutout"})
        DB.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
        DB.board_cutouts.insert_one({"id": cid, "item_key": m["item_key"], "title": m["title"], "category": m["category"], "levels": m["levels"],
                                     "asset_id": a["id"], "w": m["w"], "h": m["h"], "fill": m["fill"], "credit": "VV Interio library — background removed locally (rembg)",
                                     "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")})
        added += 1
    print("cutouts added", added, "total", DB.board_cutouts.count_documents({}))


if __name__ == "__main__":
    {"materials": materials, "cutouts": cutouts}[sys.argv[1]]()
