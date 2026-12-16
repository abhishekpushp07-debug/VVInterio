# POL1: quotation compare (P1.1), private quotation links (P1.2), picture-card review queue (P1.3).
import pytest

from conftest import client_for
from cost1_helpers import new_family


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return client_for("consultant@vvinterio.test")


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def sent_v1_v2(owner):
    """v1 sent; v2 = one quantity change + one added line (JRN-810)."""
    fid = new_family(owner, "pol1", measure=False)
    v1 = ok(owner.post(f"/families/{fid}/quotations", json={}))
    ok(owner.post(f"/quotations/{v1['id']}/send"))
    line = next(x for x in v1["lines"] if x["basis"] == "nos" and x["rate"] > 0)
    v2 = ok(owner.patch(f"/quotations/{v1['id']}/lines/{line['id']}", json={"qty": line["qty"] + 1}))
    assert v2["version"] == 2 and v2["status"] == "draft"
    v2 = ok(owner.post(f"/quotations/{v2['id']}/lines", json={"room": line["room"], "item": "tscheck brass handles", "basis": "nos", "qty": 4, "rate": 450, "reason": "Client asked"}))
    return fid, v1, v2, line


def test_compare_qty_added_total(consultant, sent_v1_v2):
    fid, v1, v2, line = sent_v1_v2
    d = ok(consultant.get(f"/quotations/{v1['id']}/compare/{v2['id']}"))
    assert d["from"]["version"] == 1 and d["to"]["version"] == 2
    ch = next(r for r in d["lines"] if r["id"] == line["id"])
    assert ch["change"] == "changed" and ch["fields"] == ["qty"] and ch["qty_old"] == line["qty"] and ch["qty_new"] == line["qty"] + 1 and ch["diff"] == line["rate"]
    add = next(r for r in d["lines"] if r["change"] == "added")
    assert add["item"] == "tscheck brass handles" and add["amount_new"] == 4 * 45000 and add["diff"] == 180000
    assert d["summary"] == {"added": 1, "removed": 0, "qty_changed": 1, "rate_changed": 0}
    assert d["totals"]["subtotal"]["diff"] == line["rate"] + 180000
    assert d["totals"]["total"]["diff"] == v2["total"] - v1["total"] and d["totals"]["total"]["old"] == v1["total"]
    assert ok(consultant.get(f"/quotations/{v2['id']}/compare/{v1['id']}"))["from"]["version"] == 1  # order-free
    v1_now = ok(consultant.get(f"/quotations/{v1['id']}"))
    assert v1_now["lines"] == v1["lines"] and v1_now["total"] == v1["total"]  # the sent version stays frozen


def test_remove_line_and_rules(owner, consultant, sent_v1_v2):
    fid, v1, v2, line = sent_v1_v2
    gone = next(x for x in v2["lines"] if x["id"] != line["id"] and x["amount"] > 0)
    assert consultant.delete(f"/quotations/{v2['id']}/lines/{gone['id']}", params={"reason": "x"}).status_code == 403
    assert owner.delete(f"/quotations/{v2['id']}/lines/{gone['id']}").status_code == 400  # reason needed
    v2b = ok(owner.delete(f"/quotations/{v2['id']}/lines/{gone['id']}", params={"reason": "Client keeps the old one"}))
    assert v2b["id"] == v2["id"] and gone["id"] not in [x["id"] for x in v2b["lines"]]
    d = ok(owner.get(f"/quotations/{v1['id']}/compare/{v2['id']}"))
    rm = next(r for r in d["lines"] if r["change"] == "removed")
    assert rm["id"] == gone["id"] and rm["diff"] == -gone["amount"] and d["summary"]["removed"] == 1
    assert consultant.post(f"/quotations/{v2['id']}/lines", json={"room": "Living", "item": "x", "qty": 1, "rate": 1, "reason": "x"}).status_code == 403
    assert owner.post(f"/quotations/{v2['id']}/lines", json={"room": "Living", "item": "x", "qty": 1, "rate": 1}).status_code == 400
    other = ok(owner.post(f"/families/{fid}/quotations", json={}))
    assert owner.get(f"/quotations/{v1['id']}/compare/{other['id']}").status_code == 400  # different quotation numbers


@pytest.mark.parametrize("who,code", [("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403), (None, 401)])
def test_compare_privacy(sent_v1_v2, who, code):
    import httpx

    from conftest import BASE
    _, v1, v2, _ = sent_v1_v2
    c = client_for(who) if who else httpx.Client(base_url=BASE, timeout=30)
    assert c.get(f"/quotations/{v1['id']}/compare/{v2['id']}").status_code == code
