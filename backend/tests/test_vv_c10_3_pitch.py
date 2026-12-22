"""Cycle 10.3 · Move-in plan (JRN-383, REQ-591/592) + Payment comfort (JRN-384, REQ-593/594)."""
import sys
from datetime import date, datetime, timedelta, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

FID = "c2e14e50a00b"
IST = timezone(timedelta(hours=5, minutes=30))


@pytest.fixture(scope="module")
def tok():
    snap = db.projects.find_one({"id": FID}, {"_id": 0, "family.move_in": 1, "payment_comfort": 1, "timeline": 1})
    ps = db.pitch_settings.find_one({"id": "default"}, {"_id": 0})
    yield {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "estimator", "designer", "frontdesk")}
    db.projects.update_one({"id": FID}, {"$set": {"family.move_in": snap["family"]["move_in"], "timeline": snap.get("timeline", [])}, **({"$unset": {"payment_comfort": 1}} if "payment_comfort" not in snap else {})})
    db.pitch_settings.delete_many({}) if ps is None else db.pitch_settings.replace_one({"id": "default"}, ps)


def test_plan_rule_unit():
    import pitch
    w = pitch.DEFAULTS["weeks"]
    p = pitch.plan("2027-02", w, date(2026, 12, 13))
    assert [x["key"] for x in p["phases"]] == ["design", "measurement", "production", "installation", "handover"] and p["total_weeks"] == 11
    assert p["handover"] == "2027-02-28" and p["tight"] and p["message"] == "Tight — book by 13 Dec 2026 to make it"
    late = pitch.plan("2027-01", w, date(2026, 12, 13))
    assert late["tight"] and late["over_by_days"] == 28 and late["book_by"] == "2026-12-13"
    ok = pitch.plan("2027-08", w, date(2026, 12, 13))
    assert not ok["tight"] and ok["message"] is None and ok["latest_start"] == "2027-06-15"
    assert pitch.plan("", w, date(2026, 12, 13))["move_in"] is None
    assert pitch.emi(100_000_00, 12, 12) == 888488 and pitch.emi(120_000, 0, 12) == 10_000


def test_jrn383_move_in_two_months(tok):
    t = datetime.now(IST).date()
    m = (t.replace(day=1) + timedelta(days=62)).strftime("%Y-%m")
    assert call("PATCH", f"/families/{FID}", {"move_in": m}, tok["consultant"])[0] == 200
    s, p = call("GET", f"/families/{FID}/move-in-plan", token=tok["consultant"])
    assert s == 200 and p["move_in"] == m and p["tight"] and p["message"].startswith("Tight — book by ")
    far = (t.replace(day=1) + timedelta(days=300)).strftime("%Y-%m")
    call("PATCH", f"/families/{FID}", {"move_in": far}, tok["consultant"])
    assert not call("GET", f"/families/{FID}/move-in-plan", token=tok["consultant"])[1]["tight"]
    assert call("GET", f"/families/{FID}/move-in-plan", token=tok["estimator"])[0] == 403
    assert call("GET", "/families/nope/move-in-plan", token=tok["consultant"])[0] == 404


def test_settings_owner_only_and_validated(tok):
    cur = call("GET", "/pitch-settings", token=tok["consultant"])[1]
    body = {"weeks": cur["weeks"], "milestones": cur["milestones"], "emi_rate_pct": 10.5}
    assert call("PUT", "/pitch-settings", body, tok["consultant"])[0] == 403
    assert call("PUT", "/pitch-settings", {**body, "milestones": [{"label": "All", "pct": 90}]}, tok["owner"])[0] == 400
    assert call("PUT", "/pitch-settings", {**body, "weeks": {**cur["weeks"], "production": 40}}, tok["owner"])[0] == 400
    s, d = call("PUT", "/pitch-settings", {**body, "weeks": {**cur["weeks"], "production": 6}}, tok["owner"])
    assert s == 200 and d["emi_rate_pct"] == 10.5 and d["weeks"]["production"] == 6
    assert call("GET", f"/families/{FID}/move-in-plan", token=tok["owner"])[1]["total_weeks"] == 12
    call("PUT", "/pitch-settings", {**body, "emi_rate_pct": cur["emi_rate_pct"]}, tok["owner"])


def test_jrn384_payment_comfort_toggle_and_privacy(tok):
    s, off = call("PUT", f"/families/{FID}/payment-comfort", {"enabled": False}, tok["consultant"])
    assert s == 200 and not off["enabled"] and "emi" not in off
    s, on = call("PUT", f"/families/{FID}/payment-comfort", {"enabled": True, "amount_paise": 15_00_000_00}, tok["consultant"])
    assert s == 200 and on["label"] == "Indicative — subject to lender approval" and [e["months"] for e in on["emi"]] == [6, 12, 24]
    assert sum(m["pct"] for m in on["milestones"]) == 100 and sum(m["amount_paise"] for m in on["milestones"]) == 15_00_000_00
    assert [m["label"] for m in on["milestones"]] == ["Booking", "Design sign-off", "Production", "Handover"]
    assert on["emi"][0]["monthly_paise"] > on["emi"][2]["monthly_paise"] > 0
    s, eng = call("PUT", f"/families/{FID}/payment-comfort", {"enabled": True}, tok["consultant"])
    assert s == 200 and eng["enabled"] and eng["basis"]
    assert call("GET", f"/families/{FID}/payment-comfort", token=tok["estimator"])[0] == 403
    from smoke_api import A
    assert "lender approval" not in requests.get(f"{A}/public/site", timeout=30).text


def test_bad_move_in_month_rejected(tok):
    for bad in ("2026-13", "2027-00", "abcd-ef"):
        assert call("PATCH", f"/families/{FID}", {"move_in": bad}, tok["consultant"])[0] in (400, 422)
    db.projects.update_one({"id": FID}, {"$set": {"family.move_in": "2026-13"}})
    assert call("GET", f"/families/{FID}/move-in-plan", token=tok["consultant"])[0] == 400
    db.projects.update_one({"id": FID}, {"$set": {"family.move_in": ""}})


def test_pres4_payment_comfort_is_sales_only(tok):
    """PRES4 rule (replaces the old 'all studio staff' expectation): Designers and Front desk no longer see payment comfort."""
    for k in ("designer", "frontdesk"):
        if k in tok:
            assert call("GET", f"/families/{FID}/payment-comfort", token=tok[k])[0] == 403
            assert call("PUT", f"/families/{FID}/payment-comfort", {"enabled": True}, tok[k])[0] == 403
