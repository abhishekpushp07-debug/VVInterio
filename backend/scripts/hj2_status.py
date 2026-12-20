"""HJ2: one-line collection status (ready per category, spend, switch, last AI call). Usage: python scripts/hj2_status.py"""
import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
per = {r["_id"]: r["n"] for r in db.hj_items.aggregate([{"$match": {"status": {"$in": ["ready", "approved"]}, "uitest": {"$exists": False}}}, {"$group": {"_id": "$category", "n": {"$sum": 1}}}])}
spent = next(db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^hj"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]), {"inr": 0})["inr"]
last = db.ai_calls.find_one({"kind": {"$regex": "^hj"}}, sort=[("at", -1)]) or {}
run = db.hj_runs.find_one({}, sort=[("started_at", -1)]) or {}
print(f"total {sum(per.values())} min {min(per.values())} spent ₹{spent:.2f} hj {db.paid_ai_switch.find_one({'id': 'owner'}).get('hj')} run {run.get('state')} last_ai {str(last.get('at'))[11:19]}")
print(" ".join(f"{k}:{v}" for k, v in sorted(per.items(), key=lambda x: x[1])))
