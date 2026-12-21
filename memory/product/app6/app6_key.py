import json, sys, secrets
from datetime import datetime, timezone, timedelta
sys.path.insert(0, "/app/backend"); sys.path.insert(0, "/app/backend/e1_tests")
from uitest_card1_fixture import db
F = "/tmp/app6_key.json"
real = lambda: db.hj_items.count_documents({"source": "upload", "uitest": {"$exists": False}})
cmd = sys.argv[1]
if cmd == "start":
    assert real() == 0, "real upload rows exist — stop"
    k = secrets.token_urlsafe(24); kid = f"uitest_key:{k[:8]}"
    db.settings.replace_one({"id": kid}, {"id": kid, "key": k, "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), "by": "app6_mobile"}, upsert=True)
    st = {"k": k, "id": kid, "t0": datetime.now(timezone.utc).isoformat(), "hj4": db.settings.find_one({"id": "hj4"}, {"_id": 0}), "ai0": db.ai_calls.count_documents({})}
    json.dump(st, open(F, "w")); print(json.dumps({"key": k, "real_rows": real(), "hj4": st["hj4"]}))
elif cmd == "guard":
    print(json.dumps({"real_rows": real(), "uitest_rows": db.hj_items.count_documents({"source": "upload", "uitest": True})}))
elif cmd in ("cleanup", "off", "on"):
    st = json.load(open(F))
    if cmd == "off": db.settings.update_one({"id": "hj4"}, {"$set": {"upload": False}}); print("off"); sys.exit()
    if cmd == "on": db.settings.replace_one({"id": "hj4"}, st["hj4"]) if st["hj4"] else db.settings.delete_one({"id": "hj4"}); print("restored"); sys.exit()
    t0 = st["t0"]
    made = [i["id"] for i in db.hj_items.find({"source": "upload", "uitest": True, "uploaded_at": {"$gte": t0}}, {"id": 1})]
    jobs = [j["id"] for j in db.pdf_jobs.find({"place_kind": "hj", "uitest": True, "created_at": {"$gte": t0}}, {"id": 1})]
    assets = [a for a in db.hj_items.distinct("asset_id", {"id": {"$in": made}}) if a]
    print("media_missing removed:", db.media_missing.delete_many({"asset_id": {"$in": assets}, "first_seen": {"$gte": t0}}).deleted_count)
    db.hj_items.delete_many({"id": {"$in": made}}); db.hj_audit.delete_many({"item_ids": {"$in": made}}); db.hj_undo.delete_many({"before.id": {"$in": made}})
    db.pdf_candidates.delete_many({"job_id": {"$in": jobs}}); db.pdf2_pages.delete_many({"job_id": {"$in": jobs}}); db.pdf_jobs.delete_many({"id": {"$in": jobs}})
    db.settings.delete_one({"id": st["id"]})
    db.settings.replace_one({"id": "hj4"}, st["hj4"]) if st["hj4"] else db.settings.delete_one({"id": "hj4"})
    print(json.dumps({"items": made, "pdf_jobs": jobs, "real_rows": real(), "paid_ai_calls": db.ai_calls.count_documents({}) - st["ai0"]}))
