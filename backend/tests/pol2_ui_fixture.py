# POL2 UI fixture: (A) tscheck family with v1 sent (for estimator edits + link open); (B) tscheck family with v1 sent + one unopened link.
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from test_pol2_quotations_public import API, client, new_family, ok  # noqa: E402

o = client("owner@vvinterio.test")
fa = new_family(o, "pol2ui")
qa = ok(o.post(f"{API}/families/{fa}/quotations", json={}))
ok(o.post(f"{API}/quotations/{qa['id']}/send"))
fb = new_family(o, "pol2fresh")
qb = ok(o.post(f"{API}/families/{fb}/quotations", json={}))
ok(o.post(f"{API}/quotations/{qb['id']}/send"))
lb = ok(o.post(f"{API}/quotations/{qb['id']}/links"))
line = next(x for x in qa["lines"] if x["rate"] > 0 and x["kind"] != "retained")
print(json.dumps({"fa": fa, "qa": qa["id"], "na": qa["number"], "line": line["id"], "rate": line["rate"], "room": line["room"], "total_a": qa["total"],
                  "fb": fb, "qb": qb["id"], "nb": qb["number"], "lb": lb["id"]}))
