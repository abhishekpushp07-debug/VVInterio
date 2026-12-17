# POL2 retest (iteration_72): REQ-1213 open-line visibility per role + Estimator versions without used-as-deal fields. Self-contained (xdist-safe).
import sys

import pytest
import requests

sys.path.insert(0, "/app/backend/tests")
from test_pol2_quotations_public import API, client, new_family, ok  # noqa: E402

OPEN = "Family opened quotation"


@pytest.fixture(scope="module")
def opened():
    o = client("owner@vvinterio.test")
    fid = new_family(o, "pol2r72")
    q = ok(o.post(f"{API}/families/{fid}/quotations", json={}))
    ok(o.post(f"{API}/quotations/{q['id']}/send"))
    tok = ok(o.post(f"{API}/quotations/{q['id']}/links"))["token"]
    assert requests.get(f"{API}/public/q/{tok}", timeout=30).status_code == 200
    ok(o.post(f"{API}/quotations/{q['id']}/use-as-deal", json={"confirm": True}))
    return fid, q


# Money roles see exactly one open line
@pytest.mark.parametrize("who", ["owner@vvinterio.test", "consultant@vvinterio.test", "sales.manager@vvinterio.test"])
def test_money_roles_see_open_line(opened, who):
    fid, q = opened
    r = client(who).get(f"{API}/families/{fid}")
    if r.status_code == 403:
        pytest.skip(f"{who} has no access to this family (assignment)")
    tl = ok(r)["timeline"]
    assert [t["text"] for t in tl if t["text"].startswith(OPEN)] == [f"{OPEN} {q['number']} v1 link"]


# Non-money roles: no open line, no quotation number anywhere in the timeline
@pytest.mark.parametrize("who", ["designer@vvinterio.test", "frontdesk@vvinterio.test"])
def test_non_money_roles_no_open_line(opened, who):
    fid, q = opened
    tl = ok(client(who).get(f"{API}/families/{fid}"))["timeline"]
    assert tl, "timeline should still have non-money lines"
    leaked = [t["text"] for t in tl if "quotation" in t["text"].lower() or q["number"] in t["text"]]
    assert leaked == [], leaked


# Estimator: versions without used_as_deal_*; Owner still sees them
def test_versions_estimator_no_deal_fields(opened):
    _, q = opened
    vs = ok(client("estimator@vvinterio.test").get(f"{API}/quotations/{q['id']}/versions"))["quotations"]
    assert vs and all("used_as_deal_at" not in v and "used_as_deal_by" not in v for v in vs), vs
    ov = ok(client("owner@vvinterio.test").get(f"{API}/quotations/{q['id']}/versions"))["quotations"]
    assert any(v.get("used_as_deal_at") and v.get("used_as_deal_by") for v in ov)


# Informational: other Estimator-reachable quotation endpoints
def test_estimator_other_endpoints_deal_fields(opened):
    fid, q = opened
    e = client("estimator@vvinterio.test")
    found = {}
    for path in (f"/quotations/{q['id']}", f"/families/{fid}/quotations"):
        r = e.get(f"{API}{path}")
        found[path] = (r.status_code, "used_as_deal_at" in r.text)
    print("ESTIMATOR_OTHER", found)
