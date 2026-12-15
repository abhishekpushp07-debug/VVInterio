"""FM2b-R regression proof: hash of frozen PDFs (receipts, agreements, presentation PDFs) and chosen designs. python scripts/fm2br_frozen.py OUT.json"""
import hashlib
import json
import os
import sys

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def h(docs):
    return hashlib.sha256(json_util.dumps(sorted(docs, key=lambda x: str(x.get("id"))), sort_keys=True).encode()).hexdigest()


out = {}
for c in db.list_collection_names():
    if c.startswith("system."):
        continue
    pdf = list(db[c].find({"pdf_path": {"$exists": True}}, {"_id": 0, "id": 1, "pdf_path": 1, "pdf_hash": 1}))
    if pdf:
        out[f"{c}.pdf"] = {"n": len(pdf), "sha": h(pdf), "each": {str(x.get("id")): h([x]) for x in pdf}}
    ch = list(db[c].find({"sel.chosen": {"$exists": True}}, {"_id": 0, "id": 1, "sel.chosen": 1}))
    if ch:
        out[f"{c}.chosen"] = {"n": len(ch), "sha": h(ch)}
fam = list(db.projects.find({"sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}))
out["projects.sels(selections + chosen designs)"] = {"n": len(fam), "sha": h(fam), "each": {x["id"]: h([x]) for x in fam}}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print({k: v['n'] for k, v in out.items()})
