"""uitest HRT1 fixture ids, read from its exact names (pure Mongo — importable from any test folder; creates / changes nothing)."""
import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
NAME = "uitest HRT1"


def ids(name=NAME):
    """The current ids of an existing fixture (read from its exact names; nothing is created or changed)."""
    def fam(n):
        f = db.projects.find_one({"kind": "family", "name": n}, {"_id": 0, "id": 1, "flats": 1})
        if not f:
            return None
        s = db.present_sessions.find_one({"family_id": f["id"], "ended_at": None}, {"_id": 0, "id": 1}, sort=[("started_at", -1)])
        return {"family": f["id"], "session": (s or {}).get("id"), "unit": (f.get("flats") or [{}])[0].get("unit_id")}
    a = fam(f"{name} VV A family")
    out = {"vv_a": a, "vv_b": fam(f"{name} VV B family"), "older": fam(f"{name} Older family")}
    if a:
        p = db.vv_items.find_one({"kind": "pattern", "space_key": "living room", "site_id": db.projects.find_one({"id": a["family"]})["project_scope"]}, {"space_id": 1})
        d = db.vv_items.find_one({"kind": "pattern", "space_key": "dining", "site_id": db.projects.find_one({"id": a["family"]})["project_scope"]}, {"space_id": 1})
        out["rooms"] = {"Living room": p["space_id"], "Dining": d["space_id"]}
    return out
