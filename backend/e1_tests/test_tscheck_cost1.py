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
