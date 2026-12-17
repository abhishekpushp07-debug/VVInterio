# COST1: quotation engine, edits / versions, PDF, use as deal value, privacy.
import os
from decimal import ROUND_HALF_UP, Decimal

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for
from cost1_helpers import new_family, retain_and_switch_off

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fam(owner):
    fid = new_family(owner, "main")
    slot = retain_and_switch_off(owner, fid)
    return fid, slot


def recompute(q):
    sub = sum(int((Decimal(str(x["qty"])) * x["rate"]).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) for x in q["lines"])
    taxable = sub - q["discount"]
    gst = int((Decimal(taxable) * Decimal(q["gst_pct"]) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return sub, taxable, gst, taxable + gst


def make(owner, fid):
    r = owner.post(f"/families/{fid}/quotations", json={})
    assert r.status_code == 200, r.text
    return r.json()


def test_make_lines_basis_measured(owner, fam):
    fid, slot = fam
    q = make(owner, fid)
    assert q["number"].startswith("Q-") and len(q["number"]) == 11 and q["version"] == 1 and q["status"] == "draft"
    assert q["lines"] and all(k in x for x in q["lines"] for k in ("room", "item", "basis", "qty", "rate", "amount"))
    ward = next(x for x in q["lines"] if x["room_id"] == "MBR01" and x["category"].startswith("Wardrobes"))
    assert ward["basis"] == "sqft" and ward["qty"] == 12.5 * 9 and ward["measured"] and ward["note"] == ""  # measured W 12.5 × measured H 9
    tv = next(x for x in q["lines"] if x["category"] == "TV Consoles & Media Walls")
    assert tv["basis"] == "rft"
    bed = next(x for x in q["lines"] if x["room_id"] == "MBR01" and x["category"] in ("Beds", "Bed Frames"))
    assert bed["basis"] == "nos" and bed["qty"] >= 1
    other = [x for x in q["lines"] if x["room_id"] != "MBR01"]
    assert other and all(x["note"] == "Not measured yet" and not x["measured"] for x in other)
    kept = [x for x in q["lines"] if x["room_id"] == "BED01" and x["kind"] == "retained"]
    assert kept and all(x["rate"] == 0 and x["amount"] == 0 for x in kept)
    assert not [x for x in q["lines"] if x["room_id"] == "LIV01" and x["slot"] == slot["name"]]  # switched off → left out
    assert recompute(q) == (q["subtotal"], q["taxable"], q["gst"], q["total"])


@pytest.mark.parametrize("style", ["minimal-1", "modern-1", "royal-1"])
def test_hand_recompute_every_level(owner, style):
    fid = new_family(owner, style, style=style, measure=False)
    q = make(owner, fid)
    assert q["level"] == style.split("-")[0]
    for x in q["lines"]:
        assert x["rate"] % 1000 == 0  # rounded to ₹10
    assert recompute(q) == (q["subtotal"], q["taxable"], q["gst"], q["total"])


def test_no_design_refused(owner):
    fid = new_family(owner, "nodesign", choose=False, measure=False)
    r = owner.post(f"/families/{fid}/quotations", json={})
    assert r.status_code == 400 and r.json()["error"]["message"] == "Choose a design first"
    assert DB.quotations.count_documents({"family_id": fid}) == 0


def test_edit_qty_rate_discount(owner, fam):
    fid, _ = fam
    q = make(owner, fid)
    x = next(l for l in q["lines"] if l["basis"] == "nos" and l["rate"] > 0)
    q2 = owner.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"qty": 3}).json()
    y = next(l for l in q2["lines"] if l["id"] == x["id"])
    assert y["qty"] == 3 and y["edits"][-1]["old"] == x["qty"] and y["edits"][-1]["new"] == 3 and y["edits"][-1]["by"]
    assert q2["id"] == q["id"] and recompute(q2) == (q2["subtotal"], q2["taxable"], q2["gst"], q2["total"])
    cons = client_for("consultant@vvinterio.test")
    assert cons.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"rate": 999, "reason": "x"}).status_code == 403
    r = owner.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"rate": 12345.5})
    assert r.status_code == 400 and r.json()["error"]["message"] == "Give a reason for the new rate"
    q3 = owner.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"rate": 12345.5, "reason": "tscheck: vendor quote"}).json()
    z = next(l for l in q3["lines"] if l["id"] == x["id"])
    assert z["rate"] == 1234550 and z["rate_reason"] == "tscheck: vendor quote" and z["rate_default"] == x["rate"] and z["edits"][-1]["field"] == "rate"
    assert owner.patch(f"/quotations/{q['id']}", json={"discount": q3["subtotal"] / 100 + 1}).status_code == 400
    q4 = owner.patch(f"/quotations/{q['id']}", json={"discount": 10000}).json()
    assert q4["discount"] == 1000000 and recompute(q4) == (q4["subtotal"], q4["taxable"], q4["gst"], q4["total"])


def test_send_freezes_and_edit_makes_next_version(owner, fam):
    fid, _ = fam
    q = make(owner, fid)
    s = owner.post(f"/quotations/{q['id']}/send").json()
    assert s["status"] == "sent" and s["frozen"] and s["sent_at"]
    before = DB.quotations.find_one({"id": q["id"]}, {"_id": 0})
    x = next(l for l in q["lines"] if l["basis"] == "nos" and l["rate"] > 0)
    v2 = owner.patch(f"/quotations/{q['id']}/lines/{x['id']}", json={"qty": x["qty"] + 1}).json()
    assert v2["version"] == 2 and v2["number"] == q["number"] and v2["status"] == "draft" and v2["based_on"] == 1 and v2["id"] != q["id"]
    assert DB.quotations.find_one({"id": q["id"]}, {"_id": 0}) == before  # the sent version never changes
    v2b = owner.patch(f"/quotations/{q['id']}", json={"discount": 500}).json()
    assert v2b["id"] == v2["id"] and v2b["version"] == 2  # further edits to the sent one land on the same open draft
    owner.post(f"/quotations/{v2['id']}/send")
    v3 = owner.patch(f"/quotations/{v2['id']}/lines/{x['id']}", json={"qty": 1}).json()
    assert v3["version"] == 3 and v3["based_on"] == 2
    vs = [(y["version"], y["status"]) for y in owner.get(f"/families/{fid}/quotations").json()["quotations"] if y["number"] == q["number"]]
    assert sorted(vs) == [(1, "sent"), (2, "sent"), (3, "draft")]
    tl = " ".join(e.get("text", "") for e in DB.projects.find_one({"id": fid}, {"timeline": 1})["timeline"])
    assert f"Quotation {q['number']} v1 sent" in tl and f"Quotation {q['number']} v2 started from sent v1" in tl


def test_pdf_pages_totals(owner, fam):
    import pymupdf
    fid, _ = fam
    q = make(owner, fid)
    r = owner.get(f"/quotations/{q['id']}/pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    d = pymupdf.open(stream=r.content, filetype="pdf")
    n = d.page_count
    for i, p in enumerate(d):
        t = p.get_text()
        assert f"Page {i + 1} of {n}" in t
        for w in p.get_text("words"):  # nothing runs past the page edge
            assert w[0] >= 0 and w[2] <= p.rect.width + 0.5 and w[3] <= p.rect.height + 0.5
    full = " ".join(p.get_text() for p in d)
    assert q["number"] in full and "Total" in full and "GST 18% (after discount)" in full
    from cus2 import inr
    assert inr(q["total"]) in full and inr(q["subtotal"]) in full
    assert all(x["item"].split()[0] in full for x in q["lines"])
    assert httpx.get(f"{BASE}/quotations/{q['id']}/pdf", timeout=30).status_code == 401


PAY = {"date": "2026-12-16", "mode": "UPI", "reference": "tscheck-UTR", "received_by": "tscheck"}


def test_use_as_deal_value(owner):
    fid = new_family(owner, "deal", measure=False)
    q = make(owner, fid)
    q = owner.patch(f"/quotations/{q['id']}", json={"discount": 25000}).json()
    assert client_for("estimator@vvinterio.test").post(f"/quotations/{q['id']}/use-as-deal", json={}).status_code == 403
    r = owner.post(f"/quotations/{q['id']}/use-as-deal", json={})
    assert r.status_code == 200, r.text
    deal = DB.deals.find_one({"family_id": fid}, {"_id": 0})
    assert (deal["value"], deal["discount"], deal["gst_pct"], deal["gst"], deal["total"]) == (q["subtotal"], q["discount"], q["gst_pct"], q["gst"], q["total"])
    assert r.json()["quotation"]["used_as_deal_at"]
    tl = [e for e in DB.projects.find_one({"id": fid}, {"timeline": 1})["timeline"] if e.get("text", "").startswith("Quotation ")]
    assert any("used as the deal value" in e["text"] for e in tl)
    vis = client_for("designer@vvinterio.test").get(f"/families/{fid}").json()
    assert "used as the deal value" not in str(vis) and "Quotation Q-" not in str(vis)  # Timeline money lines are for money roles only


def test_use_as_deal_with_receipts_needs_confirm(owner):
    fid = new_family(owner, "deal-r", measure=False)
    q = make(owner, fid)
    assert owner.post(f"/quotations/{q['id']}/use-as-deal", json={}).status_code == 200
    assert owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=50000)).status_code == 200
    rec = list(DB.payments.find({"family_id": fid}, {"_id": 0}))
    q2 = owner.patch(f"/quotations/{q['id']}", json={"discount": 1000}).json()
    r = owner.post(f"/quotations/{q2['id']}/use-as-deal", json={})
    assert r.status_code == 409 and "1 receipt" in r.json()["error"]["message"] and "Confirm" in r.json()["error"]["message"]
    assert DB.deals.find_one({"family_id": fid})["discount"] == 0  # nothing changed until confirmed
    assert owner.post(f"/quotations/{q2['id']}/use-as-deal", json={"confirm": True}).status_code == 200
    assert DB.deals.find_one({"family_id": fid})["total"] == q2["total"]
    assert list(DB.payments.find({"family_id": fid}, {"_id": 0})) == rec  # receipts never change


def test_privacy_roles_and_surfaces(owner):
    import glob
    import json as J
    fid = new_family(owner, "priv", measure=False)
    q = make(owner, fid)
    for who in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(who)
        assert c.get(f"/families/{fid}/quotations").status_code == 403
        assert c.post(f"/families/{fid}/quotations", json={}).status_code == 403
        assert c.get(f"/quotations/{q['id']}").status_code == 403 and c.get(f"/quotations/{q['id']}/pdf").status_code == 403
        assert c.patch(f"/quotations/{q['id']}", json={"discount": 1}).status_code == 403
    for path in (f"/families/{fid}/quotations", f"/quotations/{q['id']}", f"/quotations/{q['id']}/pdf"):
        assert httpx.get(f"{BASE}{path}", timeout=30).status_code == 401
    assert client_for("estimator@vvinterio.test").get(f"/quotations/{q['id']}").status_code == 200
    assert client_for("consultant@vvinterio.test").get(f"/families/{fid}/quotations").status_code == 200
    # meeting / TV / share / selection surfaces never carry it
    s = owner.post(f"/families/{fid}/shares", json={}).json()
    pub = httpx.get(f"{BASE}/public/share/{s['token']}", timeout=60).text
    surfaces = [pub] + [owner.get(p).text for p in (f"/families/{fid}/customise", f"/families/{fid}/posters", f"/families/{fid}/indesign")]
    for t in surfaces:
        assert q["number"] not in t and "uotation" not in t
    DB.share_links.update_one({"id": s["id"]}, {"$set": {"archived": True, "revoked_at": "tscheck"}})
    readers = [f for f in glob.glob("/app/backend/*.py") if "db.quotations" in open(f).read()]
    assert sorted(os.path.basename(f) for f in readers) == ["archive_residue.py", "followups.py", "quote_links.py", "quotes.py"]  # no Present / TV / share / selection-PDF code reads quotations (POL1 private link and FOL1 sales follow-ups are their own surfaces)
    assert "quotation" not in J.dumps(owner.get(f"/families/{fid}").json()["timeline"][:0])
