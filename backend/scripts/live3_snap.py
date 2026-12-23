"""LIVE3 Q-2734: jewel + heart records before/after. Usage: live3_snap.py snap <file> | diff <a> <b>"""
import hashlib
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
H = lambda x: hashlib.sha1(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()  # noqa: E731


def snap(out):
    res = {"jewels": {i["id"]: H(i) for i in d.hj_items.find({"status": "approved"}, {"_id": 0})},
           "hearts": {f"{s.get('family_id')}:{s.get('key')}:{s.get('room_id')}": H(s) for s in d.card1_selections.find({}, {"_id": 0})}}
    json.dump(res, open(out, "w"))
    print({k: len(v) for k, v in res.items()})


def diff(a, b):
    a, b = json.load(open(a)), json.load(open(b))
    for k in a:
        print(k, "changed", sum(a[k][x] != b[k].get(x) for x in a[k] if x in b[k]), "gone", len(set(a[k]) - set(b[k])), "new", len(set(b[k]) - set(a[k])))


snap(sys.argv[2]) if sys.argv[1] == "snap" else diff(sys.argv[2], sys.argv[3])
