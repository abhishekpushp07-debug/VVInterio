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
