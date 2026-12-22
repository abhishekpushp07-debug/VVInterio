"""Cycle 10.3 · Offers (JRN-385): Owner CRUD, eligibility, countdown target, expired vanish. TEST offers removed."""
import sys
from datetime import datetime, timedelta, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

FID = "c2e14e50a00b"


def iso(**kw):
    return (datetime.now(timezone.utc) + timedelta(**kw)).isoformat()


@pytest.fixture(scope="module")
def tok():
    yield {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}
    db.offers.delete_many({"title": {"$regex": "^TEST "}})


def test_jrn385_offer_crud_and_countdown(tok):
    db.offers.delete_many({"title": {"$regex": "^TEST "}})
    body = {"title": "TEST Diwali 5% off", "terms": "On confirmed selections", "start": iso(minutes=-5), "end": iso(days=3), "societies": [], "levels": []}
    assert call("POST", "/offers", body, tok["consultant"])[0] == 403
    assert call("POST", "/offers", {**body, "end": iso(minutes=-10)}, tok["owner"])[0] == 400
    assert call("POST", "/offers", {**body, "levels": ["gold"]}, tok["owner"])[0] == 400
    assert call("POST", "/offers", {**body, "start": "2026-12-01T10:00"}, tok["owner"])[0] == 400
    s, d = call("POST", "/offers", body, tok["owner"])
    assert s == 200
    o = next(x for x in d["offers"] if x["title"] == body["title"])
    assert o["state"] == "Live" and o["end_label"].endswith("IST")
    live = call("GET", f"/families/{FID}/offer", token=tok["consultant"])[1]["offer"]
    assert live["title"] == body["title"] and live["end"] == o["end"]
    call("PUT", f"/offers/{o['id']}", {**body, "societies": ["no-such-site"]}, tok["owner"])
    assert call("GET", f"/families/{FID}/offer", token=tok["consultant"])[1]["offer"] is None
    call("PUT", f"/offers/{o['id']}", {**body, "start": iso(days=-3), "end": iso(seconds=-1)}, tok["owner"])
    assert call("GET", f"/families/{FID}/offer", token=tok["consultant"])[1]["offer"] is None
    assert next(x for x in call("GET", "/offers", token=tok["owner"])[1]["offers"] if x["id"] == o["id"])["state"] == "Expired"
    call("PUT", f"/offers/{o['id']}", {**body, "start": iso(days=1), "end": iso(days=2)}, tok["owner"])
    assert call("GET", f"/families/{FID}/offer", token=tok["consultant"])[1]["offer"] is None
    assert call("DELETE", f"/offers/{o['id']}", token=tok["owner"])[0] == 200
    assert call("PUT", f"/offers/{o['id']}", body, tok["owner"])[0] == 404
