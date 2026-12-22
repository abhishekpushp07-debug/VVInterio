"""Cycle 10.3 · Family microsite (JRN-386–387): private 14-day link, seen + notice, revoke / expiry 410, +2 d / +5 d reminders (time hook)."""
import sys
from datetime import datetime, timedelta, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

LOCAL = "http://localhost:8001/api"
FID = "c2e14e50a00b"


@pytest.fixture(scope="module")
def tok():
    snap = db.projects.find_one({"id": FID}, {"_id": 0, "timeline": 1})
    yield {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}
    ids = [m["id"] for m in db.microsites.find({"family_id": FID}, {"id": 1})]
    db.outbox.delete_many({"microsite_id": {"$in": ids}})
    db.microsites.delete_many({"family_id": FID})
    db.projects.update_one({"id": FID}, {"$set": {"timeline": snap.get("timeline", [])}})


def test_jrn386_link_seen_private_payload(tok):
    assert call("POST", f"/families/{FID}/microsite", token=tok["designer"])[0] == 403
    s, d = call("POST", f"/families/{FID}/microsite", token=tok["consultant"])
    m = d["microsite"]
    assert s == 200 and m["live"] and m["seen_count"] == 0 and "/f/" in m["url"]
    mid = db.microsites.find_one({"token": m["token"]})["id"]
    assert db.outbox.find_one({"microsite_id": mid, "channel": "whatsapp", "status": "Not sent (outbox only)"})
    exp = datetime.fromisoformat(db.microsites.find_one({"id": mid})["expires_at"]) - datetime.now(timezone.utc)
    assert timedelta(days=13, hours=23) < exp <= timedelta(days=14)
    p = requests.get(f"{LOCAL}/public/microsite/{m['token']}", timeout=30)
    assert p.status_code == 200
    body = p.json()
    assert body["name"] == "Anita" and "book-visit" in body["book_url"] and f"fp={m['token']}" in body["book_url"]
    assert not any(k in p.text.lower() for k in ("budget", "\"price", "note", "mobile", "supplier", "pitch"))
    requests.get(f"{LOCAL}/public/microsite/{m['token']}", timeout=30)
    assert len(db.microsites.find_one({"id": mid})["seen"]) == 1
    requests.get(f"{LOCAL}/public/microsite/{m['token']}", cookies={"vv_session": "staff-preview"}, timeout=30)
    assert len(db.microsites.find_one({"id": mid})["seen"]) == 1
    db.microsites.update_one({"id": mid}, {"$set": {"seen": [(datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()]}})
    requests.get(f"{LOCAL}/public/microsite/{m['token']}", timeout=30)
    assert db.outbox.count_documents({"microsite_id": mid, "subject": {"$regex": "^Seen"}}) == 1
    st = call("GET", f"/families/{FID}/microsite", token=tok["consultant"])[1]["microsite"]
    assert st["seen_count"] == 2 and st["last_seen_label"].endswith("IST")
    assert any("opened their private page" in t["text"] for t in db.projects.find_one({"id": FID})["timeline"])


def test_revoke_and_expiry_410(tok):
    old = call("POST", f"/families/{FID}/microsite", token=tok["consultant"])[1]["microsite"]["token"]
    new = call("POST", f"/families/{FID}/microsite", token=tok["consultant"])[1]["microsite"]["token"]
    assert requests.get(f"{LOCAL}/public/microsite/{old}", timeout=30).status_code == 410
    assert requests.get(f"{LOCAL}/public/microsite/{new}", timeout=30).status_code == 200
    db.microsites.update_one({"token": new}, {"$set": {"expires_at": (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()}})
    r = requests.get(f"{LOCAL}/public/microsite/{new}", timeout=30)
    assert r.status_code == 410 and "expired" in r.json()["error"]["message"]
    nt = call("POST", f"/families/{FID}/microsite", token=tok["consultant"])[1]["microsite"]["token"]
    assert call("POST", f"/families/{FID}/microsite/revoke", token=tok["consultant"])[1]["revoked"] == 1
    assert requests.get(f"{LOCAL}/public/microsite/{nt}", timeout=30).status_code == 410
    assert requests.get(f"{LOCAL}/public/microsite/nope", timeout=30).status_code == 410


def test_jrn387_reminders_2d_5d_once_and_stop_on_booking(tok):
    m = call("POST", f"/families/{FID}/microsite", token=tok["consultant"])[1]["microsite"]
    mid = db.microsites.find_one({"token": m["token"]})["id"]
    db.microsites.update_one({"id": mid}, {"$set": {"created_at": (datetime.now(timezone.utc) - timedelta(days=2, minutes=5)).isoformat()}})
    assert call("POST", "/microsites-tick", token=tok["consultant"])[0] == 403
    call("POST", "/microsites-tick", token=tok["owner"])
    call("POST", "/microsites-tick", token=tok["owner"])
    assert db.outbox.count_documents({"microsite_id": mid, "subject": {"$regex": r"reminder \(2d\)"}}) == 1
    assert db.outbox.count_documents({"microsite_id": mid, "subject": {"$regex": r"reminder \(5d\)"}}) == 0
    db.microsites.update_one({"id": mid}, {"$set": {"created_at": (datetime.now(timezone.utc) - timedelta(days=5, minutes=5)).isoformat()}})
    call("POST", "/microsites-tick", token=tok["owner"])
    assert db.outbox.count_documents({"microsite_id": mid, "subject": {"$regex": r"reminder \(5d\)"}}) == 1
    m2 = call("POST", f"/families/{FID}/microsite", token=tok["consultant"])[1]["microsite"]
    mid2 = db.microsites.find_one({"token": m2["token"]})["id"]
    db.microsites.update_one({"id": mid2}, {"$set": {"created_at": (datetime.now(timezone.utc) - timedelta(days=6)).isoformat(), "booked_at": datetime.now(timezone.utc).isoformat()}})
    call("POST", "/microsites-tick", token=tok["owner"])
    assert db.outbox.count_documents({"microsite_id": mid2, "subject": {"$regex": "reminder"}}) == 0
