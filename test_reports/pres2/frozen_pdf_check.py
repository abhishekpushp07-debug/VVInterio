"""PRES2: every frozen Selection PDF in storage still matches the sha256 recorded when it was confirmed."""
import hashlib
import json
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
from pymongo import MongoClient  # noqa: E402
import os  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
from storage import get_object  # noqa: E402

ok, bad = 0, []
for p in db.projects.find({"sels": {"$exists": True}}, {"id": 1, "sels": 1}):
    for unit, sel in (p.get("sels") or {}).items():
        for v in sel.get("versions") or []:
            data, _ = get_object(v["pdf_path"])
            if hashlib.sha256(data).hexdigest() == v["pdf_hash"]:
                ok += 1
            else:
                bad.append(v["ref"])
print(json.dumps({"frozen_pdfs_checked": ok + len(bad), "identical": ok, "changed": bad}))
