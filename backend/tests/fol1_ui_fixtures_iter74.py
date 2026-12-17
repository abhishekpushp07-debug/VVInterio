# FOL1 iteration-74 UI fixtures: base fixtures + a v1/v2 number with both links expiring soon + a number with two links opened today.
import json
import subprocess
import sys

import httpx

sys.path.insert(0, "/app/backend/tests")
from test_fol1_followups_iter73 import BASE, client_for, ok, sent  # noqa: E402
from test_fol1_followups_iter74 import two_versions  # noqa: E402

base = json.loads(subprocess.check_output([sys.executable, "/app/backend/tests/fol1_ui_fixtures.py"]).decode().strip().splitlines()[-1])
c = client_for("consultant@vvinterio.test")
q, v2, a, b = two_versions(c, "fol1-ui74-v2")
_, qd = sent(c, "fol1-ui74-dup")
for _ in range(2):
    t = ok(c.post(f"/quotations/{qd['id']}/links"))
    assert httpx.get(f"{BASE}/public/q/{t['token']}", timeout=30).status_code == 200
print(json.dumps({**base, "two": q["number"], "two_v2_id": v2["id"], "dup": qd["number"]}))
