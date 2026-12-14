"""Paid-AI pocket proof: snapshot of every trace a paid AI call leaves (ai_calls log, Live Helper answers, AI editorial / growth images, AI bands). Run before and after a test run."""
import json
import sys

from dotenv import dotenv_values
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
snap = {"ai_calls": db.ai_calls.count_documents({}),
        "ai_calls_ok": db.ai_calls.count_documents({"$or": [{"ok": True}, {"ok": {"$exists": False}}]}),
        "helper_answers": db.helper_messages.count_documents({"role": "assistant", "error": False}),
        "ai_images": db.assets.count_documents({"kind": {"$in": ["editorial", "concept"]}}),
        "growth_concepts": db.concepts.count_documents({}),
        "ai_bands": db.item_bands.count_documents({"source": "ai"}),
        "growth_images_by_date": {d["date"]: d.get("images", 0) for d in db.growth_usage.find({}, {"_id": 0})}}
if len(sys.argv) > 2 and sys.argv[1] == "diff":
    before = json.load(open(sys.argv[2]))
    print(json.dumps({k: (before[k], snap[k]) for k in snap if before[k] != snap[k]} or "no change", indent=1))
else:
    print(json.dumps(snap))
