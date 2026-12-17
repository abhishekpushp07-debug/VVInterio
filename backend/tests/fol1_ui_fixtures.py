# FOL1 UI fixtures: one opened-today, one expiring (20h), one silent (8 days) tscheck quotation. Prints JSON.
import json
import sys
from datetime import timedelta

import httpx

sys.path.insert(0, "/app/backend/tests")
from test_fol1_followups_iter73 import BASE, DB, client_for, iso, now, ok, sent  # noqa: E402

c = client_for("consultant@vvinterio.test")
_, qa = sent(c, "fol1-ui-open")
a = ok(c.post(f"/quotations/{qa['id']}/links"))
assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200
_, qb = sent(c, "fol1-ui-exp")
b = ok(c.post(f"/quotations/{qb['id']}/links"))
DB.quote_links.update_one({"id": b["id"]}, {"$set": {"expires_at": iso(now() + timedelta(hours=20))}})
_, qc = sent(c, "fol1-ui-sil")
DB.quotations.update_one({"id": qc["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=8))}})
print(json.dumps({"open": qa["number"], "exp": qb["number"], "exp_old_token": b["token"], "sil": qc["number"]}))
