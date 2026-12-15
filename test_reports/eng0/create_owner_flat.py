"""Create the demo-flagged project 'VV Proof — Owner plan Dec 14' → flat type OWNER-3BHK (Owner's plan) → one tower → one flat. Idempotent."""
import sys
sys.path.insert(0, "/app/test_reports/lg")
sys.path.insert(0, "/app/backend")
from lg_shots import PW, db, api  # noqa: E402


def call(m, p, b=None, tok=None):
    return api(m, p, b, tok)
from eng0_owner_plan import ROOMS  # noqa: E402

tok = call("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
site = db.sites.find_one({"name": "VV Proof — Owner plan Dec 14"}) or call("POST", "/masters/projects", {"name": "VV Proof — Owner plan Dec 14", "city": "Pune"}, tok)
sid = site["id"]
db.sites.update_one({"id": sid}, {"$set": {"demo": True}})
lay = db.layouts.find_one({"site_id": sid, "code": "OWNER-3BHK"})
if not lay:
    rooms = [{"name": r["name"], "area_type": r["area_type"], "L": r["L"], "W": r["W"]} for r in ROOMS] + [
        {"name": "Balcony 1", "area_type": "balcony", "L": 3.92, "W": 11.0}, {"name": "Com Toilet", "area_type": "common_washroom", "L": 9.25, "W": 4.0},
        {"name": "Toilet", "area_type": "master_washroom", "L": 8.58, "W": 4.0}]
    r = call("POST", f"/societies/{sid}/flat-types", {"code": "OWNER-3BHK", "name": "Owner 3BHK (plan Dec 14)", "bhk": "3BHK", "carpet_sqft": 716, "rooms": rooms}, tok)
    print("flat type", r.get("id") or r)
    lay = db.layouts.find_one({"site_id": sid, "code": "OWNER-3BHK"})
if not db.units.find_one({"site_id": sid}):
    print("tower", call("POST", f"/masters/projects/{sid}/towers", {"code": "P", "name": "Proof Tower", "floor_from": 1, "floor_to": 1, "flats_per_floor": 1, "stacks": {"01": "OWNER-3BHK"}, "confirm": True}, tok))
print({"site": sid, "layout": lay["id"], "key": lay["key"], "units": [u["label"] for u in db.units.find({"site_id": sid})],
       "rooms": [(x["name"], x["area_type"], x["size"]) for x in db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]})["rooms"]]})
