# FOL2: notes on follow-up cards (F2.1) and call-back groups (F2.2).
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for
from cost1_helpers import new_family

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(scope="module")
def cons():
    return client_for("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def today():
    return datetime.now(IST).date()


def silent_quote(c, tag):
    """A sent quotation that FOL1 lists under 'No response in 7 days'."""
    fid = new_family(c, tag, measure=False)
    q = ok(c.post(f"/families/{fid}/quotations", json={}))
    ok(c.post(f"/quotations/{q['id']}/send"))
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()}})
    return fid, q


def groups(c):
    return {g["id"]: {x["number"]: x for x in g["items"]} for g in ok(c.get("/quotations/follow-ups"))["groups"]}


def test_chip_note_card_history_timeline(cons, owner):
    fid, q = silent_quote(cons, "fol2-note")
    n = ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Called – no answer"}))
    assert n["note"] == "Called – no answer" and n["by"] and n["at"] and n["callback_on"] is None
    for c in (cons, owner):  # JRN-861: the desk is in sync
        x = groups(c)["silent"][q["number"]]
        assert x["last_note"]["note"] == "Called – no answer" and x["last_note"]["by"] == n["by"] and x["notes_count"] == 1 and x["callback_on"] is None
    ok(owner.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Spoke – thinking", "text": "Wants a cheaper wardrobe"}))
    h = ok(cons.get(f"/quotations/{q['number']}/follow-up-notes"))["notes"]
    assert [x["note"] for x in h] == ["Spoke – thinking – Wants a cheaper wardrobe", "Called – no answer"]
    assert groups(cons)["silent"][q["number"]]["notes_count"] == 2
    tl = [t["text"] for t in ok(owner.get(f"/families/{fid}"))["timeline"] if t["text"].startswith("Follow-up: ")]
    assert tl[0].startswith("Follow-up: Spoke – thinking") or tl[-1].startswith("Follow-up: Spoke – thinking")
    assert sum(1 for t in tl if t.startswith("Follow-up: Called – no answer")) == 1 and len(tl) == 2
    assert not [t for t in ok(client_for("designer@vvinterio.test").get(f"/families/{fid}"))["timeline"] if "Follow-up" in t["text"]]  # JRN-865
    assert not [t for t in ok(client_for("frontdesk@vvinterio.test").get(f"/families/{fid}"))["timeline"] if "Follow-up" in t["text"]]


def test_note_rules(cons):
    fid, q = silent_quote(cons, "fol2-rules")
    u = f"/quotations/{q['number']}/follow-up-notes"
    for body, msg in (({"text": "   "}, "Write a note"), ({"text": "x" * 300}, "280 characters"), ({"chip": "Call back on…"}, "Pick the call-back date"),
                      ({"chip": "Call back on…", "callback_on": (today() - timedelta(days=1)).isoformat()}, "in the past")):
        r = cons.post(u, json=body)
        assert r.status_code == 400 and msg in r.json()["error"]["message"], (body, r.text)
    assert cons.post(u, json={"chip": "Bogus"}).status_code == 422
    assert ok(cons.get(u))["notes"] == [] and DB.followup_notes.count_documents({"number": q["number"]}) == 0  # nothing saved
    assert not [t for t in DB.projects.find_one({"id": fid})["timeline"] if t["text"].startswith("Follow-up")]
    assert ok(cons.post(u, json={"text": "x" * 280}))["note"] == "x" * 280
    assert cons.post("/quotations/Q-1999-0000/follow-up-notes", json={"text": "hi"}).status_code == 404


@pytest.mark.parametrize("who,code", [("estimator@vvinterio.test", 403), ("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403), (None, 401)])
def test_note_roles(cons, who, code):
    _, q = silent_quote(cons, "fol2-roles")
    c = client_for(who) if who else httpx.Client(base_url=BASE, timeout=30)
    assert c.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Called – no answer"}).status_code == code
    assert c.get(f"/quotations/{q['number']}/follow-up-notes").status_code == code
    assert DB.followup_notes.count_documents({"number": q["number"]}) == 0


# ---------- F2.2: call-back groups (IST) ----------
def test_callback_waiting_then_today(cons):
    _, q = silent_quote(cons, "fol2-cb")
    fri = today() + timedelta(days=(4 - today().weekday()) % 7 or 7)  # next Friday (a week ahead if today is Friday)
    n = ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Call back on…", "callback_on": fri.isoformat()}))
    assert n["callback_on"] == fri.isoformat() and n["note"].startswith("Call back on Fri")
    g = groups(cons)
    assert q["number"] in g["waiting"] and g["waiting"][q["number"]]["callback_on"] == fri.isoformat()
    assert all(q["number"] not in g[k] for k in ("callback_today", "opened_today", "expiring", "silent"))  # left its group
    d = ok(cons.get("/quotations/follow-ups"))
    assert d["groups"][0]["id"] == "callback_today" and d["groups"][-1]["id"] == "waiting" and d["groups"][-1]["collapsed"] is True
    DB.followup_notes.update_one({"id": n["id"]}, {"$set": {"callback_on": today().isoformat()}})  # JRN-863 fixture shift
    g = groups(cons)
    x = g["callback_today"][q["number"]]
    assert x["overdue"] is False and x["callback_on"] == today().isoformat() and x["quotation_id"] == q["id"]
    assert q["number"] not in g["waiting"] and q["number"] not in g["silent"]
    DB.followup_notes.update_one({"id": n["id"]}, {"$set": {"callback_on": (today() - timedelta(days=2)).isoformat()}})
    assert groups(cons)["callback_today"][q["number"]]["overdue"] is True  # a missed call-back stays on top
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Spoke – thinking"}))  # the call happened: the latest note has no date
    g = groups(cons)
    assert q["number"] not in g["callback_today"] and q["number"] not in g["waiting"] and q["number"] in g["silent"]


def test_callback_ist_date_edges(cons):
    _, q = silent_quote(cons, "fol2-ist")
    tomorrow = (today() + timedelta(days=1)).isoformat()
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Call back on…", "callback_on": today().isoformat()}))  # today (IST) is allowed
    assert q["number"] in groups(cons)["callback_today"]
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"text": "Asked to ring after Diwali", "callback_on": tomorrow}))  # free text + date
    g = groups(cons)
    assert q["number"] in g["waiting"] and g["waiting"][q["number"]]["last_note"]["note"].startswith("Asked to ring after Diwali (call back ")


def test_callback_skips_used_as_deal(cons):
    _, q = silent_quote(cons, "fol2-deal")
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Call back on…", "callback_on": today().isoformat()}))
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"used_as_deal_at": datetime.now(timezone.utc).isoformat()}})
    g = groups(cons)
    assert all(q["number"] not in g[k] for k in g)


def test_long_text_and_far_date_plain_400(cons):
    _, q = silent_quote(cons, "fol2-far")
    u = f"/quotations/{q['number']}/follow-up-notes"
    r = cons.post(u, json={"text": "x" * 5000})
    assert r.status_code == 400 and "280 characters (5000 now)" in r.json()["error"]["message"]
    r = cons.post(u, json={"chip": "Call back on…", "callback_on": (today() + timedelta(days=400)).isoformat()})
    assert r.status_code == 400 and "within the next year" in r.json()["error"]["message"]
    assert DB.followup_notes.count_documents({"number": q["number"]}) == 0
