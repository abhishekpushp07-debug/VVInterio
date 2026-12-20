"""LIB1 WoA sample sheet: 8 taxonomy aisles × 8 cards, mixing old library pictures and new board crops (top of each aisle by quality).
→ /app/memory/product/lib1/woa_sheet.png + .json. Read only."""
import io
import json
import os
import random
import sys

sys.path.insert(0, "/app/backend")
from PIL import Image, ImageDraw  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import taxonomy as tx  # noqa: E402
from scripts.lib1_sheets import F, FB, OUT  # noqa: E402
from storage import get_object  # noqa: E402


WANT = [x for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else []) if x]
NAME = sys.argv[2] if len(sys.argv) > 2 else "woa_sheet"


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    aisles = list(db.lib1_aisles.find({}, {"_id": 0}))
    have = {a["key"] for a in aisles}
    for k in [k for k in WANT if k not in have]:  # below the 6-card aisle minimum: show its candidates, labelled
        ids = db.lib1_inventory.distinct("id", {"category": k, "kind": "product", "low_res": {"$ne": True}, "dup_of": {"$exists": False}, "gate_rejected": {"$ne": True}})
        aisles.append({"key": k, "label": f"{tx.label(k)} (not an aisle yet: {len(ids)} cards < 6)", "members": ids, "n": len(ids), "dupes": 0, "hidden": 0})
    mixed = []
    for a in aisles:
        rows = {r["id"]: r for r in db.lib1_inventory.find({"id": {"$in": a["members"]}}, {"_id": 0, "id": 1, "sources": 1, "path": 1, "title": 1})}
        crops = [rows[i] for i in a["members"] if i in rows and "Board crop v2" in (rows[i].get("sources") or [])]
        lib = [rows[i] for i in a["members"] if i in rows and "Board crop v2" not in (rows[i].get("sources") or [])]
        if (crops and lib) or a["key"] in WANT:
            mixed.append((a, crops, lib))
    pick = [m for k in WANT for m in mixed if m[0]["key"] == k] if WANT else random.Random(8).sample(mixed, min(8, len(mixed)))
    W, H = 240, 290
    sheet = Image.new("RGB", (8 * W, len(pick) * (H + 30)), "white")
    d = ImageDraw.Draw(sheet)
    js = []
    for i, (a, crops, lib) in enumerate(pick):
        cards = (crops[:4] + lib[:8])[:8] if len(crops) >= 4 else (crops + lib)[:8]
        y = i * (H + 30)
        d.text((6, y + 4), f"{a['label']} · {a['n']} cards · {len(crops)} board crops · {a.get('dupes', 0)} dupes collapsed · {a.get('hidden', 0)} hidden (tiny/blurry)", font=FB, fill=(20, 20, 20))
        for j, r in enumerate(cards):
            try:
                im = Image.open(io.BytesIO(get_object(r["path"])[0])).convert("RGB")
                im.thumbnail((W - 12, 220))
                sheet.paste(im, (j * W + 6, y + 30))
            except Exception:  # noqa: BLE001
                pass
            crop = "Board crop v2" in (r.get("sources") or [])
            d.text((j * W + 6, y + 256), ("CROP · " if crop else "LIB · ") + (r.get("title") or "")[:24], font=F, fill=(160, 60, 30) if crop else (60, 60, 60))
        js.append({"aisle": a["key"], "label": a["label"], "n": a["n"], "crops_in_aisle": len(crops), "cards": [c["id"] for c in cards]})
    sheet.save(f"{OUT}/{NAME}.png")
    json.dump(js, open(f"{OUT}/{NAME}.json", "w"), indent=1)
    print("woa sheet", len(pick), "aisles of", len(aisles), "mixed", len(mixed))


if __name__ == "__main__":
    main()
