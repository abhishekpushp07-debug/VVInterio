"""MB23 cut-outs — runs ONLY in the preview curation venv (/root/vv-curation-venv; rembg is never in backend requirements).
Library product photos (VV Interio's own) → background removed locally (rembg u2net) → trimmed RGBA PNG in /tmp/mb23_cutouts + manifest.json.
Ingest afterwards with the backend: python scripts/mb23_supply.py cutouts"""
import io
import json
import os
import sys

ENV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
for line in open(ENV):
    if "=" in line and not line.startswith("#"):
        k, v = line.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"').strip("'"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from PIL import Image  # noqa: E402
from pymongo import MongoClient  # noqa: E402
from rembg import new_session, remove  # noqa: E402

from storage import get_object  # noqa: E402

FAMILIES = {"Sofas & Sectionals": 12, "Coffee Tables": 10, "Chairs": 10, "Study Chairs": 8, "Console Tables": 10, "Bedside Tables": 10, "Dining Tables": 10,
            "Benches": 8, "Pooja & Mandir Designs": 12, "Headboards": 8, "Beds": 8, "TV Consoles & Media Walls": 8, "Display Cabinets": 8, "Dressers": 8,
            "Ottomans": 2, "Dining Benches": 5, "Balcony Furniture": 12, "Bathroom Vanities": 6, "Mirror Cabinets": 4}
OUT = "/tmp/mb23_cutouts"


def main():
    os.makedirs(OUT, exist_ok=True)
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    sess = new_session("u2net")
    man = []
    for fam, n in FAMILIES.items():
        for it in db.items.find({"family_name": fam, "status": "approved", "images.0": {"$exists": True}, "key": {"$not": {"$regex": "^studio"}}},
                                {"_id": 0, "key": 1, "title": 1, "family_name": 1, "approved_themes": 1, "images": 1}).limit(n):
            img0 = next((i for i in it["images"] if i.get("role") == "Finished view"), it["images"][0])
            a = db.assets.find_one({"id": img0["asset_id"]}, {"variants": 1})
            if not a:
                continue
            v = a["variants"].get("large") or a["variants"]["original"]
            data, _ = get_object(v["path"])
            cut = remove(Image.open(io.BytesIO(data)).convert("RGB"), session=sess)
            box = cut.getchannel("A").point(lambda x: 255 if x > 24 else 0).getbbox()
            if not box:
                continue
            cut = cut.crop(box)
            alpha = cut.getchannel("A")
            fill = sum(1 for p in alpha.getdata() if p > 24) / (cut.width * cut.height)
            if fill < 0.18 or cut.width < 120 or cut.height < 120:  # nothing / a sliver left — not a usable product cut-out
                continue
            p = f"{OUT}/{it['key'].replace(':', '-')}.png"
            cut.save(p, optimize=True)
            man.append({"item_key": it["key"], "title": it["title"], "category": fam, "levels": it.get("approved_themes") or [], "png": p,
                        "w": cut.width, "h": cut.height, "fill": round(fill, 3)})
            print(len(man), it["key"], round(fill, 2), flush=True)
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=1)
    print("cutouts", len(man))


if __name__ == "__main__":
    main()
