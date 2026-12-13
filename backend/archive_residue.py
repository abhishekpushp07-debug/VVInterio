"""Archive (never delete) tscheck-* test residue: leads, families and visits. Idempotent; also called by e1_tests at session end."""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

RX = {"$regex": "tscheck", "$options": "i"}


def run(db=None):
    if db is None:
        load_dotenv("/app/backend/.env")
        db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    at = datetime.now(timezone.utc).isoformat()
    tag = {"archived": True, "archived_at": at, "archived_reason": "test residue (tscheck)"}
    lids = [x["id"] for x in db.enquiries.find({"name": RX, "archived": {"$ne": True}}, {"id": 1})]
    out = {"leads": db.enquiries.update_many({"id": {"$in": lids}}, {"$set": tag}).modified_count,
           "families": db.projects.update_many({"kind": "family", "$or": [{"name": RX}, {"family.name": RX}], "archived": {"$ne": True}}, {"$set": tag}).modified_count,
           "visits": db.visits.update_many({"$or": [{"name": RX}, {"lead_id": {"$in": lids}}, {"status": "Expired", "name": ""}], "archived": {"$ne": True}}, {"$set": tag}).modified_count}
    out["societies"] = db.sites.update_many({"name": {"$regex": "^(tscheck|TEST )", "$options": "i"}, "archived": {"$ne": True}}, {"$set": {**tag, "show_on_website": False}}).modified_count
    return out


if __name__ == "__main__":
    print(run())
