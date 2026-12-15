"""PRES3 Q-771: frozen PDFs byte-identical, chosen designs / active looks untouched since PRES3 started, no AI calls since then.
Usage: python safety_check.py <since ISO time>"""
import hashlib
import json
import os
import sys

from dotenv import dotenv_values
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
for k, v in E.items():
    os.environ.setdefault(k, v)
sys.path.insert(0, "/app/backend")
from storage import get_object  # noqa: E402

db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
since = sys.argv[1]
ok, bad, chose = 0, [], []
for p in db.projects.find({"sels": {"$exists": True}}, {"id": 1, "name": 1, "sels": 1}):
    for unit, sel in (p.get("sels") or {}).items():
        for v in (sel or {}).get("versions") or []:
            data, _ = get_object(v["pdf_path"])
            ok += hashlib.sha256(data).hexdigest() == v["pdf_hash"]
            if hashlib.sha256(data).hexdigest() != v["pdf_hash"]:
                bad.append(v["ref"])
        chose += [f"{p['name']}: {h['action']} {h.get('style')}" for h in (sel or {}).get("history") or [] if h["at"] >= since]
looks = db.package_revs.count_documents({"created_at": {"$gte": since}}) + db.packages.count_documents({"updated_at": {"$gte": since}})
ai = db.ai_calls.count_documents({"at": {"$gte": since}}) + db.ai_calls.count_documents({"created_at": {"$gte": since}})
print(json.dumps({"frozen_pdfs": ok + len(bad), "identical": ok, "changed": bad, "design_choices_since": chose, "active_look_changes_since": looks, "ai_calls_since": ai,
                  "ai_calls_total": db.ai_calls.count_documents({})}, indent=1))
