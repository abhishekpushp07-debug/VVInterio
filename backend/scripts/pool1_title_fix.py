"""PL1.9 (root, 18 Dec): give library picture 819f4b71c619 a plain caption from its category and room; keep the junk title in name_was."""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PID = "819f4b71c619"
p = db.pictures.find_one({"id": PID}, {"_id": 0, "title": 1, "room_class": 1, "name_was": 1})
u = db.tag_usage.find_one({"ref_id": PID, "tag_id": {"$regex": "^tg-cat-"}}, {"_id": 0, "tag_id": 1})
cat = (db.tags.find_one({"id": (u or {}).get("tag_id")}, {"_id": 0, "name": 1}) or {}).get("name")
room = (db.tags.find_one({"id": f"tg-roo-{p.get('room_class')}"}, {"_id": 0, "name": 1}) or {}).get("name")
place = {"Living": "living room", "Dining": "dining room"}.get(room, (room or "").lower())
title = f"{cat} in the {place}" if cat and place else cat or "VV library picture"
if p["title"] != title:
    db.pictures.update_one({"id": PID}, {"$set": {"title": title, "name_was": p.get("name_was") or p["title"], "updated_at": datetime.now(timezone.utc).isoformat(), "title_fixed_by": "PL1.9 root 18 Dec"}})
print({"id": PID, "title": title, "name_was": p["title"][:40]})
