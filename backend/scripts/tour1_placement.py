"""TOUR1 Q-1102 Placement.Safety: every flat's resolved films + walkthroughs (the meeting's own resolvers), before vs after.
python scripts/tour1_placement.py snap NAME → memory/product/tour1/placement_NAME.json
python scripts/tour1_placement.py diff A B → flats changed (must be 0)"""
import asyncio
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import fm1  # noqa: E402
import meetings  # noqa: E402
from core import db  # noqa: E402

OUT = "/app/memory/product/tour1"
STABLE = ("id", "title", "type", "provider", "src", "rooms")  # embed / health timestamps move with the daily check, not with placement


def norm(x):
    if isinstance(x, dict):
        if "tour" in x:
            x = {**x, "tour": {k: x["tour"].get(k) for k in STABLE}}
        return {k: norm(v) for k, v in x.items() if k not in ("checked_at",)}
    if isinstance(x, list):
        return [norm(v) for v in x]
    return x


async def snap(name):
    rows = {}
    async for u in db.units.find({}, {"_id": 0, "id": 1}):
        r = {"films": norm(await meetings.films_for_unit(u["id"])), "tours": norm(await fm1.tours_for_unit(u["id"]))}
        rows[u["id"]] = {"h": hashlib.sha1(json.dumps(r, sort_keys=True, default=str).encode()).hexdigest(),
                         "films": len(r["films"]), "tours": [t["tour"]["id"] for t in r["tours"] if isinstance(t, dict) and "tour" in t]}
    out = {"flats": len(rows), "with_film": sum(1 for x in rows.values() if x["films"]), "with_walkthrough": sum(1 for x in rows.values() if x["tours"]), "rows": rows}
    json.dump(out, open(f"{OUT}/placement_{name}.json", "w"))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}))


def diff(a, b):
    A, B = (json.load(open(f"{OUT}/placement_{x}.json"))["rows"] for x in (a, b))
    from pymongo import MongoClient
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    fixture_sites = {x["id"] for x in d.sites.find({"name": {"$regex": "^(tscheck|TEST )", "$options": "i"}}, {"id": 1})}
    new_fixture = {x["id"] for x in d.units.find({"id": {"$in": list(set(B) - set(A))}, "site_id": {"$in": list(fixture_sites)}}, {"id": 1})}
    keys = {k for k in set(A) | set(B) if not k.startswith("tscheck-") and k not in new_fixture}  # flats the test suites made in their own tscheck societies are not real flats
    changed = sorted(k for k in keys if (A.get(k) or {}).get("h") != (B.get(k) or {}).get("h"))
    tour1 = sorted(k for k, v in B.items() if any(t.startswith("tour1-") for t in v["tours"]))
    res = {"before": a, "after": b, "flats_compared": len(keys), "tscheck_fixtures_ignored": len(set(A) | set(B)) - len(keys), "flats_changed": len(changed), "changed": changed[:20], "flats_with_tour1_entries": len(tour1)}
    json.dump(res, open(f"{OUT}/placement_diff_{a}_{b}.json", "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    asyncio.run(snap(sys.argv[2])) if sys.argv[1] == "snap" else diff(sys.argv[2], sys.argv[3])
