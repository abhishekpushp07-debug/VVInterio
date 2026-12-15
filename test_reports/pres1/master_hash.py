"""PRES1 Q-731: hash of every Master flat / flat type / plan revision (units, layouts, layout_revs) — run before and after meeting edits; equal = Master untouched."""
import hashlib
import json
import sys

from dotenv import dotenv_values
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
out = {}
for c in ("units", "layouts", "layout_revs"):
    docs = sorted((json.dumps(d, sort_keys=True, default=str) for d in db[c].find({}, {"_id": 0})))
    out[c] = {"count": len(docs), "sha": hashlib.sha256("\n".join(docs).encode()).hexdigest()[:16]}
print(json.dumps(out))
if len(sys.argv) > 1:
    with open(sys.argv[1], "w") as fh:
        json.dump(out, fh)
