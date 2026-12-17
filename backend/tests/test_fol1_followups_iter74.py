# FOL1 retest (iteration 74): one card per Q-number, revoked-v2 fallback + Resend to v2, used-as-deal via real API, latest open.
from datetime import timedelta

import httpx
import pytest

from test_fol1_followups_iter73 import BASE, DB, client_for, iso, items, now, ok, sent

pytestmark = pytest.mark.xdist_group("fol1")


@pytest.fixture(scope="module")
def cons():
    return client_for("consultant@vvinterio.test")


def two_versions(c, tag, hours=10):
    _, q = sent(c, tag)
    a = ok(c.post(f"/quotations/{q['id']}/links"))
    v2 = ok(c.patch(f"/quotations/{q['id']}", json={"discount": 1}))
    ok(c.post(f"/quotations/{v2['id']}/send"))
    b = ok(c.post(f"/quotations/{v2['id']}/links"))
    DB.quote_links.update_many({"id": {"$in": [a["id"], b["id"]]}}, {"$set": {"expires_at": iso(now() + timedelta(hours=hours))}})
    return q, v2, a, b


def test_revoked_v2_link_card_v2_and_resend_targets_v2(cons):
    q, v2, a, b = two_versions(cons, "fol1-i74-rev")
    x = items(cons, "expiring", q["number"])
    assert len(x) == 1 and x[0]["version"] == 2 and x[0]["link_version"] == 2 and x[0]["link_id"] == b["id"]
    ok(cons.post(f"/quotations/{v2['id']}/links/{b['id']}/revoke"))  # real API revoke
    x = items(cons, "expiring", q["number"])
    assert len(x) == 1 and x[0]["quotation_id"] == v2["id"] and x[0]["version"] == 2 and x[0]["link_version"] == 1 and x[0]["link_id"] == a["id"]
    n = ok(cons.post(f"/quotations/{x[0]['quotation_id']}/links"))  # what fu-resend-expiring does
    link = DB.quote_links.find_one({"id": n["id"]}, {"_id": 0, "quotation_id": 1})
    assert link["quotation_id"] == v2["id"]
    assert not items(cons, "expiring", q["number"])
    assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200  # old v1 link untouched


def test_used_as_deal_via_api_not_expiring(cons):
    _, q = sent(cons, "fol1-i74-deal")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(now() + timedelta(hours=12))}})
    assert len(items(cons, "expiring", q["number"])) == 1
    r = cons.post(f"/quotations/{q['id']}/use-as-deal", json={"confirm": True})
    assert r.status_code == 200, r.text
    assert not items(cons, "expiring", q["number"]) and not items(cons, "silent", q["number"])


def test_v1_used_as_deal_while_v2_sent(cons):
    """Edge: v1 used as the deal after v2 was sent — does the number still nag in Expiring?"""
    q, v2, a, b = two_versions(cons, "fol1-i74-v1deal")
    r = cons.post(f"/quotations/{q['id']}/use-as-deal", json={"confirm": True})
    assert r.status_code == 200, r.text
    x = items(cons, "expiring", q["number"])
    print("expiring after v1 used as deal (v2 sent):", [(i["version"], i["link_version"]) for i in x])
    assert not x, "number already used as deal (v1) still listed in Expiring via v2"


def test_opened_today_latest_open_and_no_dupes(cons):
    _, q = sent(cons, "fol1-i74-open")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    b = ok(cons.post(f"/quotations/{q['id']}/links"))
    for t in (a, b):
        assert httpx.get(f"{BASE}/public/q/{t['token']}", timeout=30).status_code == 200
    DB.quote_links.update_one({"id": b["id"]}, {"$set": {"opened_at": iso(now() - timedelta(minutes=30))}})  # a is the latest open now
    x = items(cons, "opened_today", q["number"])
    assert len(x) == 1 and x[0]["link_id"] == a["id"]
    a_open = DB.quote_links.find_one({"id": a["id"]})["opened_at"]
    assert x[0]["opened_at"] == a_open


def test_no_duplicate_numbers_in_any_group(cons):
    d = ok(cons.get("/quotations/follow-ups"))
    for g in d["groups"]:
        nums = [x["number"] for x in g["items"]]
        assert len(nums) == len(set(nums)), f"{g['id']} has duplicate numbers"
    allnums = [x["number"] for g in d["groups"][1:] for x in g["items"]]
    assert len(allnums) == len(set(allnums)), "a number in both expiring and silent"
