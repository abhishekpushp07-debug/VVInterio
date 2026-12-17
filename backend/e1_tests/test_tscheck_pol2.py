# POL2: Studio → Quotations (P2.1) and the link first-open notice (P2.2).
import os

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for
from cost1_helpers import new_family

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def est():
    return client_for("estimator@vvinterio.test")


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def anon():
    return httpx.Client(base_url=BASE, timeout=30)


@pytest.fixture(scope="module")
def quote(owner):
    fid = new_family(owner, "pol2", measure=False)
    q = ok(owner.post(f"/families/{fid}/quotations", json={}))
    return fid, q


def test_list_latest_version_family_flat_only(est, owner, quote):
    fid, q = quote
    ok(owner.post(f"/quotations/{q['id']}/send"))
    x = q["lines"][0]
    v2 = ok(owner.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"qty": x["qty"] + 1}))
    rows = ok(est.get("/quotations"))["quotations"]
    r = next(r for r in rows if r["number"] == q["number"])
    assert r["id"] == v2["id"] and r["version"] == 2 and r["status"] == "Draft" and r["total"] == v2["total"] and r["family"].startswith("tscheck-cost1-pol2") and r["flat"] == "C-1102"
    assert {k for row in rows for k in row} <= {"id", "number", "version", "family_id", "family", "flat", "design", "level", "status", "total", "updated_at", "links", "opened_at"}
    assert not DB.quotations.find_one({"number": q["number"], "archived": True})
    vs = ok(est.get(f"/quotations/{q['id']}/versions"))
    assert vs["family"] == r["family"] and [v["version"] for v in vs["quotations"]] == [2, 1] and vs["quotations"][1]["frozen"]


def test_estimator_edits_with_reasons(est, quote):
    fid, q = quote
    cur = next(r for r in ok(est.get("/quotations"))["quotations"] if r["number"] == q["number"])
    full = ok(est.get(f"/quotations/{cur['id']}"))
    line = next(x for x in full["lines"] if x["rate"] > 0)
    r = est.patch(f"/quotations/{cur['id']}/lines/{line['id']}", json={"rate": line["rate"] / 100 + 100})
    assert r.status_code == 400 and "reason" in r.json()["error"]["message"].lower()  # JRN-832
    d = ok(est.patch(f"/quotations/{cur['id']}/lines/{line['id']}", json={"rate": line["rate"] / 100 + 100, "reason": "Site needs thicker ply"}))
    nl = next(x for x in d["lines"] if x["id"] == line["id"])
    assert nl["rate"] == line["rate"] + 10000 and nl["rate_reason"] == "Site needs thicker ply" and d["total"] > full["total"]
    d2 = ok(est.post(f"/quotations/{cur['id']}/lines", json={"room": line["room"], "item": "tscheck edge banding", "basis": "rft", "qty": 10, "rate": 90, "reason": "Exposed edges"}))
    add = next(x for x in d2["lines"] if x["kind"] == "added")
    assert add["amount"] == 90000 and add["rate_reason"] == "Exposed edges" and d2["subtotal"] == d["subtotal"] + 90000
    assert est.get(f"/families/{fid}").status_code == 403  # JRN-836: contract unchanged
    assert est.post(f"/quotations/{cur['id']}/use-as-deal", json={}).status_code == 403


@pytest.mark.parametrize("who,code", [("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403), (None, 401)])
def test_list_privacy(quote, who, code):
    _, q = quote
    c = client_for(who) if who else anon()
    assert c.get("/quotations").status_code == code
    assert c.get(f"/quotations/{q['id']}/versions").status_code == code


# ---------- P2.2: first open recorded once ----------
def test_first_open_once_and_not_opened_yet(owner):
    fid = new_family(owner, "pol2-open", measure=False)
    q = ok(owner.post(f"/families/{fid}/quotations", json={}))
    ok(owner.post(f"/quotations/{q['id']}/send"))
    a, b = ok(owner.post(f"/quotations/{q['id']}/links")), ok(owner.post(f"/quotations/{q['id']}/links"))
    row = next(r for r in ok(owner.get("/quotations"))["quotations"] if r["number"] == q["number"])
    assert row["links"] == 2 and row["opened_at"] is None  # "Not opened yet"
    assert all(x["opened_at"] is None for x in ok(owner.get(f"/quotations/{q['id']}/links"))["links"])
    for _ in range(2):
        assert anon().get(f"/public/q/{a['token']}").status_code == 200
    assert anon().get(f"/public/q/{a['token']}/pdf").status_code == 200
    links = {x["id"]: x for x in ok(owner.get(f"/quotations/{q['id']}/links"))["links"]}
    assert links[a["id"]]["opened_at"] and links[a["id"]]["opens"] == 2 and links[b["id"]]["opened_at"] is None
    first = links[a["id"]]["opened_at"]
    anon().get(f"/public/q/{a['token']}")
    assert DB.quote_links.find_one({"id": a["id"]})["opened_at"] == first  # recorded once
    tl = [t for t in DB.projects.find_one({"id": fid})["timeline"] if t["text"].startswith("Family opened quotation")]
    assert [t["text"] for t in tl] == [f"Family opened quotation {q['number']} v1 link"]
    row = next(r for r in ok(owner.get("/quotations"))["quotations"] if r["number"] == q["number"])
    assert row["opened_at"] == first
    ok(owner.post(f"/quotations/{q['id']}/links/{a['id']}/revoke"))
    assert anon().get(f"/public/q/{a['token']}").status_code == 410


def test_open_race_one_line(owner):
    import concurrent.futures as cf
    fid = new_family(owner, "pol2-race", measure=False)
    q = ok(owner.post(f"/families/{fid}/quotations", json={}))
    ok(owner.post(f"/quotations/{q['id']}/send"))
    tok = ok(owner.post(f"/quotations/{q['id']}/links"))["token"]
    with cf.ThreadPoolExecutor(6) as ex:
        codes = list(ex.map(lambda _: httpx.get(f"{BASE}/public/q/{tok}", timeout=30).status_code, range(6)))
    assert codes == [200] * 6
    assert sum(1 for t in DB.projects.find_one({"id": fid})["timeline"] if t["text"].startswith("Family opened quotation")) == 1


def test_open_line_money_roles_only(owner):
    fid = new_family(owner, "pol2-tl", measure=False)
    q = ok(owner.post(f"/families/{fid}/quotations", json={}))
    ok(owner.post(f"/quotations/{q['id']}/send"))
    tok = ok(owner.post(f"/quotations/{q['id']}/links"))["token"]
    anon().get(f"/public/q/{tok}")
    line = f"Family opened quotation {q['number']} v1 link"
    assert any(t["text"] == line for t in ok(owner.get(f"/families/{fid}"))["timeline"])
    assert any(t["text"] == line for t in ok(client_for("consultant@vvinterio.test").get(f"/families/{fid}"))["timeline"])
    for who in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        tl = ok(client_for(who).get(f"/families/{fid}"))["timeline"]
        assert not any(q["number"] in t["text"] or "uotation" in t["text"] for t in tl), who
    vs = ok(client_for("estimator@vvinterio.test").get(f"/quotations/{q['id']}/versions"))["quotations"]
    assert all("used_as_deal_at" not in v and "used_as_deal_by" not in v for v in vs)
