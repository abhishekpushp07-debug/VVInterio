"""Cycle 10.3 slice 1 retest (iteration_30): move_in validation, Why VV comparison gating, tscheck consultants hidden."""
import sys

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login, A
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

FID = "c2e14e50a00b"


@pytest.fixture(scope="module")
def tok():
    snap = db.projects.find_one({"id": FID}, {"_id": 0, "family.move_in": 1})
    why = db.why_vv.find_one({"id": "default"}, {"_id": 0})
    yield {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}
    db.projects.update_one({"id": FID}, {"$set": {"family.move_in": snap["family"]["move_in"]}})
    if why is None:
        db.why_vv.delete_one({"id": "default"})
    else:
        db.why_vv.replace_one({"id": "default"}, why, upsert=True)


# Move-in validation (FamilyPatch pattern)
@pytest.mark.parametrize("bad", ["2026-13", "2027-00", "abcd-ef", "2027-5", "27-05"])
def test_bad_move_in_rejected(tok, bad):
    s, _ = call("PATCH", f"/families/{FID}", {"move_in": bad}, tok["consultant"])
    assert s in (400, 422)


def test_good_and_empty_move_in_accepted(tok):
    assert call("PATCH", f"/families/{FID}", {"move_in": "2027-05"}, tok["consultant"])[0] == 200
    s, p = call("GET", f"/families/{FID}/move-in-plan", token=tok["consultant"])
    assert s == 200 and p["move_in"] == "2027-05"
    assert call("PATCH", f"/families/{FID}", {"move_in": ""}, tok["consultant"])[0] == 200
    s, p = call("GET", f"/families/{FID}/move-in-plan", token=tok["consultant"])
    assert s == 200 and p["move_in"] is None


def test_bad_stored_move_in_returns_400(tok):
    db.projects.update_one({"id": FID}, {"$set": {"family.move_in": "2026-13"}})
    s, _ = call("GET", f"/families/{FID}/move-in-plan", token=tok["consultant"])
    assert s == 400


# Why VV comparison public gating
def _blocks(tok):
    d = call("GET", "/why-vv", token=tok["owner"])[1]
    return [{k: b[k] for k in ("key", "title", "body", "items")} for b in d["blocks"]]


def test_whyvv_partial_row_hidden(tok):
    blocks = _blocks(tok)
    rows = [{"aspect": "TEST_Finish", "factory": "TEST_Machine edge", "local": "TEST_Hand"}, {"aspect": "TEST_Only aspect", "factory": "", "local": ""}]
    s, d = call("PUT", "/why-vv", {"blocks": blocks, "comparison": rows}, tok["owner"])
    assert s == 200 and d["comparison_edited"] is False
    assert requests.get(f"{A}/public/why-vv", timeout=30).json()["comparison"] == []


def test_whyvv_placeholder_cell_hidden(tok):
    blocks = _blocks(tok)
    rows = [{"aspect": "TEST_Finish", "factory": "Edit me", "local": "TEST_Hand"}]
    assert call("PUT", "/why-vv", {"blocks": blocks, "comparison": rows}, tok["owner"])[1]["comparison_edited"] is False
    assert requests.get(f"{A}/public/why-vv", timeout=30).json()["comparison"] == []


def test_whyvv_full_rows_shown(tok):
    blocks = _blocks(tok)
    rows = [{"aspect": "TEST_Finish", "factory": "TEST_Machine edge", "local": "TEST_Hand"}]
    assert call("PUT", "/why-vv", {"blocks": blocks, "comparison": rows}, tok["owner"])[1]["comparison_edited"] is True
    pub = requests.get(f"{A}/public/why-vv", timeout=30).json()["comparison"]
    assert len(pub) == 1 and pub[0]["aspect"] == "TEST_Finish"


# Leads consultant list excludes tscheck users
def test_leads_consultants_no_tscheck(tok):
    s, d = call("GET", "/leads", token=tok["owner"])
    assert s == 200 and d["consultants"]
    assert not [c for c in d["consultants"] if "tscheck" in c["name"].lower()]
    assert any(c["name"] == "Rohan Mehta" for c in d["consultants"])
