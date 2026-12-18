"""REL1 REQ-1977: indexes for the hot queries + explain proof (no COLLSCAN). Idempotent; creating an index never changes data.
  python scripts/rel1_indexes.py   → {"created": [...], "plans": {query: winning stage}, "collscans": 0}"""
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import OperationFailure

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rel1 import INDEXES  # noqa: E402

PROBES = [
    ("card1_selections", {"family_id": "x", "unit_id": "y"}),
    ("pre5_versions", {"family_id": "x", "unit_id": "y", "n": 1}),
    ("vv_items", {"owner_kind": "model", "owner_id": "x", "kind": "pattern"}),
    ("vv_items", {"cat_id": "x"}),
    ("vv_items", {"link_of": {"$in": ["x"]}}),
    ("vv_items", {"only_units": "x"}),
    ("vv_categories", {"owner_kind": "model", "owner_id": "x"}),
    ("store_files", {"env": "preview", "created_at": {"$gte": "2026"}}),
    ("copy_batches", {"site_id": "x"}),
    ("units", {"model_id": "x"}),
    ("present_sessions", {"id": "x"}),
    ("tv_links", {"token": "x"}),
]


def winning(plan):
    p = plan["queryPlanner"]["winningPlan"]
    while "inputStage" in p:
        if p["stage"] in ("IXSCAN", "COLLSCAN"):
            break
        p = p["inputStage"]
    return p.get("stage")


created = []
for coll, keys in INDEXES.items():
    for k in keys:
        try:
            created.append(f"{coll}.{db[coll].create_index(k)}")
        except OperationFailure:  # an equivalent index (e.g. unique) already exists
            created.append(f"{coll}.{'_'.join(f'{a}_{b}' for a, b in k)} (exists)")
plans = {f"{c} {json.dumps(q)}": winning(db[c].find(q).explain()) for c, q in PROBES}
print(json.dumps({"created": created, "plans": plans, "collscans": sum(1 for v in plans.values() if v == "COLLSCAN")}, indent=1))
