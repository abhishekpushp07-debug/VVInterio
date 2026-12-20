"""LIB1-W: palette for board crops (free, from the stored card WebP) so WoA colour search works on crops. Resumable; N per run."""
import io
import os
import sys

from PIL import Image
from pymongo import MongoClient, UpdateOne

sys.path.insert(0, "/app/backend")
from pictures_quality import palette  # noqa: E402
from storage import get_object  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
ops = []
for r in db.lib1_inventory.find({"sources": "Board crop v2", "low_res": False, "palette": []}, {"_id": 0, "id": 1, "path": 1}).limit(n):
    try:
        ops.append(UpdateOne({"id": r["id"]}, {"$set": {"palette": (p := palette(Image.open(io.BytesIO(get_object(r["path"])[0])).convert("RGB"))), "clip.palette": p}}))
    except Exception as e:  # noqa: BLE001
        print("skip", r["id"][:12], e)
if ops:
    db.lib1_inventory.bulk_write(ops)
print("palettes", len(ops), "left", db.lib1_inventory.count_documents({"sources": "Board crop v2", "low_res": False, "palette": []}))
