"""MBR2 guard (JRN-759): hashes of the 210 approved MB23 boards (+ their credited renders) and the 163 non-library boards, plus ai_calls.
python scripts/mbr2_guard.py snap NAME | diff A B → memory/product/mbr2/guard_*.json"""
import hashlib
import json
import os
import sys

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/memory/product/mbr2"
h = lambda x: hashlib.sha1(json_util.dumps(x, sort_keys=True).encode()).hexdigest()  # noqa: E731


def snap(name):
    appr = {b["code"]: b for b in d.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0})}
    rend = {r["id"]: h(r) for r in d.poster_renders.find({"id": {"$in": [b.get("mb23_credit_render") for b in appr.values()]}}, {"_id": 0})}
    other = {b["code"]: h(b) for b in d.boards.find({"mb23": {"$ne": True}, "code": {"$not": {"$regex": "^tscheck"}}}, {"_id": 0})}
    ai = [d.ai_calls.count_documents({}), round(sum(x.get("cost_inr") or 0 for x in d.ai_calls.find({}, {"cost_inr": 1})), 2)]
    out = {"approved": {k: h(v) for k, v in appr.items()}, "approved_renders": rend, "non_library": other, "ai_calls": ai}
    json.dump(out, open(f"{OUT}/guard_{name}.json", "w"))
    print(json.dumps({"approved": len(appr), "renders": len(rend), "non_library": len(other), "ai_calls": ai}))


def diff(a, b):
    A, B = (json.load(open(f"{OUT}/guard_{x}.json")) for x in (a, b))
    res = {k: sum(1 for i, v in A[k].items() if B[k].get(i) != v) for k in ("approved", "approved_renders", "non_library")}
    res |= {"ai_calls": [A["ai_calls"], B["ai_calls"]], "approved_now": len(B["approved"])}
    json.dump(res, open(f"{OUT}/guard_diff_{a}_{b}.json", "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    snap(sys.argv[2]) if sys.argv[1] == "snap" else diff(sys.argv[2], sys.argv[3])
