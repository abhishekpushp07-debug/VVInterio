"""VIBE1 guard (JRN-925): hashes of all boards, their poster renders, InDesign designs, families' choices (sels), frozen selection PDFs and quotations,
plus the paid-AI ledger. python scripts/vibe1_guard.py snap NAME | diff A B → memory/product/vibe1/guard_*.json (diff must be all 0, ledger 1810 / ₹1,983.52)."""
import hashlib
import json
import os
import sys

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/memory/product/vibe1"
h = lambda x: hashlib.sha1(json_util.dumps(x, sort_keys=True).encode()).hexdigest()  # noqa: E731
NOT_TS = {"$not": {"$regex": "tscheck", "$options": "i"}}


def snap(name):
    out = {"boards": {b["code"]: h(b) for b in d.boards.find({"code": NOT_TS}, {"_id": 0})},
           "poster_renders": {r["id"]: h(r) for r in d.poster_renders.find({}, {"_id": 0})},
           "designs": {s["id"]: h(s) for s in d.indesign_styles.find({}, {"_id": 0})},
           "choices": {p["id"]: h(p.get("sels")) for p in d.projects.find({"kind": "family", "name": NOT_TS}, {"_id": 0, "id": 1, "sels": 1})},
           "selection_pdfs": {f"{p['id']}:{v.get('ref')}": v.get("pdf_hash") for p in d.projects.find({"kind": "family", "name": NOT_TS}, {"_id": 0, "id": 1, "sels": 1})
                              for s in (p.get("sels") or {}).values() for v in s.get("versions") or []},
           "ai_calls": [d.ai_calls.count_documents({}), round(sum(x.get("cost_inr") or 0 for x in d.ai_calls.find({"kind": {"$regex": "^mbr"}}, {"cost_inr": 1})), 2)]}  # ledger: calls / mbr3-5 shared spend
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(f"{OUT}/guard_{name}.json", "w"))
    print(json.dumps({k: (len(v) if isinstance(v, dict) else v) for k, v in out.items()}))


def diff(a, b):
    A, B = (json.load(open(f"{OUT}/guard_{x}.json")) for x in (a, b))
    res = {k: sum(1 for i, v in A[k].items() if B[k].get(i) != v) for k in A if k != "ai_calls"}
    res["ai_calls"] = [A["ai_calls"], B["ai_calls"]]
    json.dump(res, open(f"{OUT}/guard_diff_{a}_{b}.json", "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    snap(sys.argv[2]) if sys.argv[1] == "snap" else diff(sys.argv[2], sys.argv[3])
