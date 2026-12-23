"""MEAS1: snapshot every stored length (decimal ft / old metre rows) → diff after. Usage: meas1_snap.py snap <file> | diff <before> <after>"""
import asyncio
import hashlib
import json
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from core import db  # noqa: E402

COLLS = ["models", "projects", "estimates", "layout_revs", "measurements", "flat_types", "units", "layouts", "present_sessions"]
KEYS = {"size_l", "size_w", "unit", "L", "W", "width", "walls", "island_length", "tv_width", "tv_height", "crockery_width", "shoe_width", "value", "room_l_ft", "room_w_ft"}


def lengths(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in KEYS and not isinstance(v, (dict, list)) or k == "walls":
                yield f"{path}.{k}", v
            elif isinstance(v, (dict, list)):
                yield from lengths(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from lengths(v, f"{path}[{i}]")


async def snap(out):
    res = {}
    for c in COLLS:
        res[c] = {}
        async for d in db[c].find({}, {"_id": 0}):
            v = sorted((p, json.dumps(x, sort_keys=True, default=str)) for p, x in lengths(d))
            if v:
                res[c][str(d.get("id") or d.get("key") or d.get("unit_id"))] = hashlib.sha1(json.dumps(v).encode()).hexdigest()
    json.dump(res, open(out, "w"))
    print({c: len(v) for c, v in res.items()})


def diff(a, b):
    a, b = json.load(open(a)), json.load(open(b))
    for c in COLLS:
        ch = [k for k in a[c] if k in b[c] and a[c][k] != b[c][k]]
        print(c, "changed", len(ch), "gone", len(set(a[c]) - set(b[c])), "new", len(set(b[c]) - set(a[c])), ch[:5])


asyncio.run(snap(sys.argv[2])) if sys.argv[1] == "snap" else diff(sys.argv[2], sys.argv[3])
