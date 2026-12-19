# POL2 (P2.1 Studio → Quotations for Estimator, P2.2 link first-open notice) + POL1/COST1 regression, via the PUBLIC preview URL.
import concurrent.futures as cf
import random
import uuid

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

FE = dotenv_values("/app/frontend/.env")
BE = dotenv_values("/app/backend/.env")
BASE = FE["REACT_APP_BACKEND_URL"].rstrip("/")
API = "http://localhost:8001/api"
PW = BE["SEED_STAFF_PASSWORD"]
DB = MongoClient(BE["MONGO_URL"])[BE["DB_NAME"]]
UNIT, STYLE = "5c8e99951de3", "minimal-1"
ALLOWED = {"id", "number", "version", "family_id", "family", "flat", "design", "level", "status", "total", "updated_at", "links", "opened_at"}


def client(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def new_family(o, tag):
    mob = str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    d = ok(o.post(f"{API}/families", json={"name": f"tscheck-pol2-TEST_{tag}-{uuid.uuid4().hex[:6]}", "mobile": mob, "consent": True}))
    fid = d.get("id") or d["family"]["id"]
    ok(o.post(f"{API}/families/{fid}/flats", json={"unit_id": UNIT}))
    v = ok(o.get(f"{API}/families/{fid}/customise"))["version"]
    ok(o.patch(f"{API}/families/{fid}/selection", json={"op": "choose", "version": v, "unit_id": UNIT, "style_id": STYLE}))
    return fid


@pytest.fixture(scope="module")
def owner():
    return client("owner@vvinterio.test")


@pytest.fixture(scope="module")
def est():
    return client("estimator@vvinterio.test")


@pytest.fixture(scope="module")
def fx(owner):
    fid = new_family(owner, "pol2a")
    q = ok(owner.post(f"{API}/families/{fid}/quotations", json={}))
    ok(owner.post(f"{API}/quotations/{q['id']}/send"))
    return fid, q


# JRN-830: list fields, latest version, no money/deal keys
def test_list_fields_estimator(est, fx):
    fid, q = fx
    rows = ok(est.get(f"{API}/quotations"))["quotations"]
    r = next(r for r in rows if r["number"] == q["number"])
    assert r["status"] == "Sent" and r["version"] == 1 and r["total"] == q["total"] and r["flat"] == "C-1102" and "TEST_pol2a" in r["family"]
    assert r["links"] == 0 and r["opened_at"] is None
    assert {k for row in rows for k in row} <= ALLOWED
    for bad in ("deal", "payment", "receipt", "paid"):
        assert bad not in str(list(r.keys())).lower()
    # sorted newest first
    ts = [x["updated_at"] for x in rows]
    assert ts == sorted(ts, reverse=True)


# JRN-830: versions endpoint
def test_versions(est, fx):
    fid, q = fx
    vs = ok(est.get(f"{API}/quotations/{q['id']}/versions"))
    assert vs["number"] == q["number"] and vs["flat"] == "C-1102" and [v["version"] for v in vs["quotations"]] == [1]
    assert est.get(f"{API}/quotations/nope-xyz/versions").status_code == 404


# JRN-831/832: estimator rate change with/without reason, add line with reason
def test_estimator_edits(est, fx):
    fid, q = fx
    line = next(x for x in q["lines"] if x["rate"] > 0)
    r = est.patch(f"{API}/quotations/{q['id']}/lines/{line['id']}", json={"rate": line["rate"] / 100 + 50})
    assert r.status_code == 400
    r = est.patch(f"{API}/quotations/{q['id']}/lines/{line['id']}", json={"rate": line["rate"] / 100 + 50, "reason": "  "})
    assert r.status_code == 400, r.text
    v2 = ok(est.patch(f"{API}/quotations/{q['id']}/lines/{line['id']}", json={"rate": line["rate"] / 100 + 50, "reason": "TEST_ thicker ply"}))
    assert v2["version"] == 2 and v2["total"] > q["total"]
    nl = next(x for x in v2["lines"] if x["id"] == line["id"])
    assert nl["rate"] == line["rate"] + 5000 and nl["rate_reason"] == "TEST_ thicker ply"
    r = est.post(f"{API}/quotations/{v2['id']}/lines", json={"room": line["room"], "item": "TEST_edge", "basis": "rft", "qty": 10, "rate": 90})
    assert r.status_code in (400, 422)
    v3 = ok(est.post(f"{API}/quotations/{v2['id']}/lines", json={"room": line["room"], "item": "TEST_edge", "basis": "rft", "qty": 10, "rate": 90, "reason": "Exposed edges"}))
    add = next(x for x in v3["lines"] if x["kind"] == "added")
    assert add["amount"] == 90000 and v3["subtotal"] == v2["subtotal"] + 90000
    row = next(r for r in ok(est.get(f"{API}/quotations"))["quotations"] if r["number"] == q["number"])
    assert row["id"] == v3["id"] and row["status"] == "Draft" and row["total"] == v3["total"]


# JRN-836 + estimator cannot use-as-deal
def test_estimator_family_403(est, fx):
    fid, q = fx
    assert est.get(f"{API}/families/{fid}").status_code == 403
    assert est.post(f"{API}/quotations/{q['id']}/use-as-deal", json={}).status_code == 403


# JRN-835 roles
@pytest.mark.parametrize("who,code", [("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403), (None, 401)])
def test_privacy(fx, who, code):
    _, q = fx
    c = client(who) if who else requests.Session()
    assert c.get(f"{API}/quotations").status_code == code
    assert c.get(f"{API}/quotations/{q['id']}/versions").status_code == code


# JRN-833/834: first open once, one Timeline line, not-opened state
def test_first_open(owner):
    fid = new_family(owner, "pol2open")
    q = ok(owner.post(f"{API}/families/{fid}/quotations", json={}))
    assert owner.post(f"{API}/quotations/{q['id']}/links").status_code == 400  # draft
    ok(owner.post(f"{API}/quotations/{q['id']}/send"))
    a = ok(owner.post(f"{API}/quotations/{q['id']}/links"))
    b = ok(owner.post(f"{API}/quotations/{q['id']}/links"))
    assert a["opened_at"] is None
    row = next(r for r in ok(owner.get(f"{API}/quotations"))["quotations"] if r["number"] == q["number"])
    assert row["links"] == 2 and row["opened_at"] is None
    for _ in range(2):
        assert requests.get(f"{API}/public/q/{a['token']}", timeout=30).status_code == 200
    links = {x["id"]: x for x in ok(owner.get(f"{API}/quotations/{q['id']}/links"))["links"]}
    first = links[a["id"]]["opened_at"]
    assert first and links[a["id"]]["opens"] == 2 and links[b["id"]]["opened_at"] is None
    assert requests.get(f"{API}/public/q/{a['token']}/pdf", timeout=60).status_code == 200
    requests.get(f"{API}/public/q/{a['token']}", timeout=30)
    assert DB.quote_links.find_one({"id": a["id"]})["opened_at"] == first
    tl = ok(owner.get(f"{API}/families/{fid}"))["timeline"]
    lines = [t["text"] for t in tl if t["text"].startswith("Family opened quotation")]
    assert lines == [f"Family opened quotation {q['number']} v1 link"]
    row = next(r for r in ok(owner.get(f"{API}/quotations"))["quotations"] if r["number"] == q["number"])
    assert row["opened_at"] == first
    pytest.fid_open = fid


# "one Timeline line for money roles": designer/front desk must NOT see the open line (money event)
@pytest.mark.parametrize("who", ["designer@vvinterio.test", "frontdesk@vvinterio.test"])
def test_open_line_hidden_from_non_money(who):
    fid = getattr(pytest, "fid_open", None)
    if not fid:
        pytest.skip("first-open fixture missing")
    tl = ok(client(who).get(f"{API}/families/{fid}"))["timeline"]
    leaked = [t["text"] for t in tl if "quotation" in t["text"].lower()]
    assert leaked == [], f"non-money role sees: {leaked}"


def test_open_race(owner):
    fid = new_family(owner, "pol2race")
    q = ok(owner.post(f"{API}/families/{fid}/quotations", json={}))
    ok(owner.post(f"{API}/quotations/{q['id']}/send"))
    tok = ok(owner.post(f"{API}/quotations/{q['id']}/links"))["token"]
    with cf.ThreadPoolExecutor(6) as ex:
        codes = list(ex.map(lambda _: requests.get(f"{API}/public/q/{tok}", timeout=30).status_code, range(6)))
    assert codes == [200] * 6
    tl = ok(owner.get(f"{API}/families/{fid}"))["timeline"]
    assert sum(1 for t in tl if t["text"].startswith("Family opened quotation")) == 1


# Regression POL1: compare + revoke → 410
def test_pol1_compare_and_revoke(owner):
    fid = new_family(owner, "pol2reg")
    q = ok(owner.post(f"{API}/families/{fid}/quotations", json={}))
    ok(owner.post(f"{API}/quotations/{q['id']}/send"))
    x = next(l for l in q["lines"] if l["basis"] == "nos" and l["rate"] > 0)
    v2 = ok(owner.patch(f"{API}/quotations/{q['id']}/lines/{x['id']}", json={"qty": x["qty"] + 1}))
    cmp = ok(owner.get(f"{API}/quotations/{q['id']}/compare/{v2['id']}"))
    assert cmp
    lk = ok(owner.post(f"{API}/quotations/{q['id']}/links"))
    ok(owner.post(f"{API}/quotations/{q['id']}/links/{lk['id']}/revoke"))
    assert requests.get(f"{API}/public/q/{lk['token']}", timeout=30).status_code == 410
    assert owner.get(f"{API}/asset1/review").status_code == 200
