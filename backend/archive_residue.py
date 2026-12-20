"""Archive (never delete) tscheck-* test residue: leads, families, visits, societies, flat types, share links and meeting notes. Idempotent; also called by e1_tests at session end."""

from bson import ObjectId
import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

RX = {"$regex": "tscheck", "$options": "i"}


FIXTURE = {"$regex": "^tscheck-book1 tester", "$options": "i"}  # BK1.12: families made by e1_tests/book1_fixture.py for an independent tester


def in_use(db):
    """TST1: fixture families a tester may be using — book1_fixture families (FIXTURE name) with a live, unexpired share link."""
    now = datetime.now(timezone.utc).isoformat()
    fams = db.projects.distinct("id", {"kind": "family", "name": FIXTURE})
    return sorted(db.share_links.distinct("family_id", {"family_id": {"$in": fams}, "revoked_at": None, "archived": {"$ne": True}, "expires_at": {"$gt": now}}))


def run(db=None, before=None, keep_fixtures=False, since=None):
    """before (ISO time): only records created before it — a mid-run call must not archive another test worker's in-flight data.
    since (ISO time): only records created at / after it — pytest's session end archives (and ends meetings of) only what THIS run made,
    never a tester's fixture made earlier with a tscheck name.
    keep_fixtures: pytest's session end leaves book1_fixture families (and their share links / meetings) live; scripts/archive_tscheck.py still archives them."""
    if db is None:
        load_dotenv("/app/backend/.env")
        db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    at = datetime.now(timezone.utc).isoformat()
    tag = {"archived": True, "archived_at": at, "archived_reason": "test residue (tscheck)"}
    # the Mongo _id carries the insert time, whatever format a collection uses for created_at
    idq = {**({"$lt": ObjectId.from_datetime(datetime.fromisoformat(before))} if before else {}), **({"$gte": ObjectId.from_datetime(datetime.fromisoformat(since))} if since else {})}
    old = {"_id": idq} if idq else {}
    keep = {"$nor": [{"name": FIXTURE}, {"family.name": FIXTURE}]} if keep_fixtures else {}
    lids = [x["id"] for x in db.enquiries.find({"name": RX, "archived": {"$ne": True}, **old}, {"id": 1})]
    out = {"leads": db.enquiries.update_many({"id": {"$in": lids}}, {"$set": tag}).modified_count,
           "families": db.projects.update_many({"$and": [{"kind": "family", "$or": [{"name": RX}, {"family.name": RX}], "archived": {"$ne": True}}, old, keep]}, {"$set": tag}).modified_count,
           "visits": db.visits.update_many({"$and": [{"$or": [{"name": RX}, {"lead_id": {"$in": lids}}, {"status": "Expired", "name": ""}], "archived": {"$ne": True}}, old]}, {"$set": tag}).modified_count}
    fresh = {"$or": [{"vv1": {"$ne": True}}, {"created_at": {"$lt": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()}}]}  # PAT1: a VV test project made in the last hour may be in use by a UI tester
    out["societies"] = db.sites.update_many({"$and": [{"name": {"$regex": "^(tscheck|TEST )", "$options": "i"}, "archived": {"$ne": True}}, old, fresh]}, {"$set": {**tag, "show_on_website": False}}).modified_count
    tsites = [x["id"] for x in db.sites.find({"name": {"$regex": "^(tscheck|TEST )", "$options": "i"}}, {"id": 1})]  # SPEC1: tscheck societies' specific pictures
    tunits = [x["id"] for x in db.units.find({"site_id": "personal-homes", "label": RX}, {"id": 1})]
    out["spec_items"] = db.spec_items.update_many({"$and": [{"$or": [{"site_id": {"$in": tsites}}, {"place_id": {"$in": tunits}}], "archived_at": None}, old]}, {"$set": tag}).modified_count
    out["tags"] = db.tags.update_many({"$and": [{"name": {"$regex": "^tscheck", "$options": "i"}, "archived_at": None}, old]}, {"$set": {"archived_at": at, "archived_reason": "test residue (tscheck)"}}).modified_count  # CAT1 test tags
    tjobs = [x["id"] for x in db.pdf_jobs.find({"$or": [{"site_id": {"$in": tsites}}, {"place_id": {"$in": tunits}}], "archived_at": None}, {"id": 1})]  # PDF1 review sets + PDFs
    out["pdf_jobs"] = db.pdf_jobs.update_many({"id": {"$in": tjobs}}, {"$set": tag}).modified_count
    out["pdf_candidates"] = db.pdf_candidates.update_many({"job_id": {"$in": tjobs}, "archived": {"$ne": True}}, {"$set": {"archived": True, "archived_reason": tag["archived_reason"]}}).modified_count
    out["flat_types"] = db.layouts.update_many({"$and": [{"name": RX, "archived": {"$ne": True}}, old]}, {"$set": tag}).modified_count
    test_fams = [x["id"] for x in db.projects.find({"$and": [{"kind": "family", "$or": [{"name": {"$regex": "^(tscheck|TEST )", "$options": "i"}}, {"family.name": RX}]}, keep]}, {"id": 1})]
    out["share_links"] = db.share_links.update_many({"$and": [{"family_id": {"$in": test_fams}, "archived": {"$ne": True}}, old]}, {"$set": tag, "$min": {"revoked_at": at}}).modified_count
    notes = 0  # tscheck meeting notes leave the Timeline but are kept in timeline_archived
    for p in db.projects.find({"timeline.text": RX}, {"id": 1, "timeline": 1}):
        moved = [e for e in p["timeline"] if "tscheck" in (e.get("text") or "").lower() and (not before or (e.get("at") or "") < before)]
        if moved:
            db.projects.update_one({"id": p["id"]}, {"$push": {"timeline_archived": {"$each": moved}}, "$pull": {"timeline": {"$or": [{"id": e["id"]} if e.get("id") else {"text": e["text"], "at": e.get("at")} for e in moved]}}})
            notes += len(moved)
    out["notes"] = notes
    # meetings left open by a tscheck family: archived and ended, so the TV link stops (kept, never deleted)
    out["meetings"] = db.present_sessions.update_many({"$and": [{"family_id": {"$in": test_fams}, "archived": {"$ne": True}}, old]},
                                                      {"$set": tag}).modified_count
    db.present_sessions.update_many({"$and": [{"family_id": {"$in": test_fams}, "archived": True, "ended_at": None}, old]}, {"$set": {"ended_at": at}})
    fams = [x["id"] for x in db.projects.find({"kind": "family", "name": RX, "archived": True}, {"id": 1})]  # COST1: tscheck families' quotations
    out["quotations"] = db.quotations.update_many({"$and": [{"family_id": {"$in": fams}, "archived": {"$ne": True}}, old]}, {"$set": tag}).modified_count
    out["followup_notes"] = db.followup_notes.update_many({"$and": [{"family_id": {"$in": fams}, "archived": {"$ne": True}}, old]}, {"$set": tag}).modified_count  # FOL2
    out["quote_links"] = db.quote_links.update_many({"$and": [{"family_id": {"$in": fams}, "archived": {"$ne": True}}, old]}, {"$set": tag, "$min": {"revoked_at": at}}).modified_count  # POL1
    out["fit_cards"] = db.fit_cards.update_many({"id": {"$regex": "^tscheck"}, "archived": {"$ne": True}}, {"$set": tag}).modified_count  # POL1 review-queue test cards
    out["card_reviews"] = db.card_reviews.update_many({"card_id": {"$regex": "^tscheck"}, "archived": {"$ne": True}}, {"$set": tag}).modified_count
    return out


if __name__ == "__main__":
    print(run())
