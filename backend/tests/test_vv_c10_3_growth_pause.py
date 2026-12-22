"""Owner pause of growth waves: no auto-resume, data + cursor kept, only the Owner resumes (no AI calls in this test)."""
import sys
import uuid
from datetime import datetime, timedelta, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)


@pytest.fixture(scope="module")
def tok():
    wid = "test-owner-pause-" + uuid.uuid4().hex[:6]
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    db.growth_waves.insert_one({"id": wid, "name": "TEST wave", "status": "paused", "families": [], "level": "modern", "cap": 1, "designs": 0, "images": 0, "duplicates": 0,
                                "cursor": 7, "auto_resume_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(), "pause_kind": "daily_limit", "started_at": past})
    yield {**{r: login(f"{r}@vvinterio.test") for r in ("owner", "designer", "consultant")}, "wid": wid}
    db.growth_waves.delete_many({"id": wid})


def test_owner_pause_blocks_auto_resume(tok):
    w = tok["wid"]
    assert call("POST", f"/growth/waves/{w}/owner-pause", token=tok["designer"])[0] == 403
    s, d = call("POST", f"/growth/waves/{w}/owner-pause", token=tok["owner"])
    assert s == 200, d
    assert d["message"] == "Paused by Owner — resume anytime"
    db.growth_waves.update_one({"id": w}, {"$set": {"auto_resume_at": (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()}})
    assert w not in call("POST", "/growth/auto-resume/tick", token=tok["owner"])[1]["resumed"]
    db.growth_waves.update_one({"id": w}, {"$unset": {"auto_resume_at": ""}})
    doc = db.growth_waves.find_one({"id": w})
    assert doc["status"] == "paused" and doc["pause_kind"] == "owner" and doc["cursor"] == 7 and "auto_resume_at" not in doc
    assert call("POST", f"/growth/waves/{w}/resume", token=tok["designer"])[0] == 403
    assert call("POST", "/growth/waves/nope/owner-pause", token=tok["owner"])[0] == 404
    ws = call("GET", "/growth/waves", token=tok["owner"])[1]
    row = next(x for x in (ws if isinstance(ws, list) else ws.get("waves", [])) if x["id"] == w)
    assert row["message"] == "Paused by Owner — resume anytime"


def test_wave1_is_owner_paused():
    w1 = db.growth_waves.find_one({"name": "Wave 1"}, sort=[("started_at", -1)])
    assert w1["status"] == "paused" and w1["pause_kind"] == "owner" and "auto_resume_at" not in w1 and w1["cursor"] == 25
