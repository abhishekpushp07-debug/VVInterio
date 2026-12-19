"""Re-insert the 600 bulk customers of the 'uitest VVC1' fixture into the EXISTING project (same ids / logic as uitest_vvc1_fixture.make) —
used after a pre-fix tscheck run deleted them through an id collision. Leaves Mehta / Kapoor / outside / any created customers untouched."""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_card1_fixture import db  # noqa: E402
from uitest_vvc1_fixture import NAME, STAGES, SURNAMES, brief, mobile  # noqa: E402

site = db.sites.find_one({"vv1": True, "test_only": True, "name": NAME}, {"_id": 0})
tw = {t["name"]: t["id"] for t in db.towers.find({"site_id": site["id"]}, {"_id": 0, "id": 1, "name": 1})}
plan = ["Olive", "Pearl", "Aqua", "Marine", "Aries", "Orion"]
units = {(t, u["number"]): u for t in plan for u in db.units.find({"tower_id": tw[t]}, {"_id": 0})}
free = {("Olive", "116"), ("Pearl", "202"), ("Olive", "101"), ("Olive", "102"), ("Olive", "120")}
linkable = [k for k in units if k not in free and k[0] in ("Olive", "Pearl")]
now = datetime.now(timezone.utc)
docs = []
for i in range(600):
    if db.projects.find_one({"id": f"vvc1{i:08d}"}):
        continue
    sur = SURNAMES[i % len(SURNAMES)]
    at = (now - timedelta(minutes=i + 60)).isoformat()
    st = STAGES[i % 5]
    fl = [brief(units[linkable[i]], linkable[i][0], site)] if i < 200 else []
    docs.append({"id": f"vvc1{i:08d}", "kind": "family", "ref": f"VVC1-{i:05d}", "name": f"{NAME} {sur} {i} family", "status": "New", "archived": False,
                 "family": {"name": f"{NAME} {sur} {i}", "mobile": mobile(1000 + i), "city": "Gurugram", "members": [{"name": f"{sur} {i}", "relation": "Self", "decision_maker": True,
                            "phone": mobile(1000 + i), "email": "", "primary": True}], "language": "EN", "source": "", "budget_band": "", "move_in": "", "brief": "", "consent_at": None},
                 "flats": fl, "rooms": {}, "timeline": [], "project_scope": site["id"],
                 "vv": {"stage": st, "stage_log": [{"stage": st, "from": None, "by": "fixture", "at": at}], "log": [], "files": []},
                 "created_by": "fixture", "created_at": at, "updated_at": at})
if docs:
    db.projects.insert_many(docs)
print("restored", len(docs), "into", site["id"])
