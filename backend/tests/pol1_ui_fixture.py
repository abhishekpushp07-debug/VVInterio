# POL1 UI fixture: tscheck-cost1 family with v1 sent and v2 = one qty change; one tscheck picture card in the review queue.
import json
import sys
import uuid

sys.path.insert(0, "/app/backend/e1_tests")
from conftest import client_for  # noqa: E402
from cost1_helpers import new_family  # noqa: E402
from pymongo import MongoClient  # noqa: E402
from dotenv import dotenv_values  # noqa: E402

E = dotenv_values("/app/backend/.env")
DB = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
o = client_for("owner@vvinterio.test")
fid = new_family(o, "pol1ui", measure=False)
v1 = o.post(f"/families/{fid}/quotations", json={}).json()
o.post(f"/quotations/{v1['id']}/send")
line = next(x for x in v1["lines"] if x["basis"] == "nos" and x["rate"] > 0)
v2 = o.patch(f"/quotations/{v1['id']}/lines/{line['id']}", json={"qty": line["qty"] + 1}).json()
cid = f"tscheck-pol1ui-{uuid.uuid4().hex[:8]}"
DB.fit_cards.insert_one({"id": cid, "kind": "db", "room": "living", "level": "modern", "style": "modern-1", "camera_angle": "wide", "quality": 0.8,
                         "india_fit": 0.6, "materials": [], "colours": ["Greige"], "needs_review": ["materials", "colours"]})
print(json.dumps({"fid": fid, "v1": v1["id"], "v2": v2["id"], "number": v1["number"], "line": line["id"], "qty": line["qty"], "rate": line["rate"], "room": line["room"],
                  "v1_total": v1["total"], "card": cid}))
