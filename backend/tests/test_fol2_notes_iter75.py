# FOL2 (iteration 75, public URL): follow-up notes, call-back groups (IST), validation, roles, money-only Timeline, FOL1 regression.
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from test_fol1_followups_iter73 import BASE, DB, IST, client_for, iso, now, ok
from cost1_helpers import new_family

pytestmark = pytest.mark.xdist_group("fol1")
CB = "Call back on…"


@pytest.fixture(scope="module")
def cons():
    return client_for("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def today():
    return datetime.now(IST).date()


def silent_quote(c, tag):
    fid = new_family(c, tag, measure=False)
    q = ok(c.post(f"/families/{fid}/quotations", json={}))
    ok(c.post(f"/quotations/{q['id']}/send"))
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=8))}})
    return fid, q


def groups(c):
    return {g["id"]: {x["number"]: x for x in g["items"]} for g in ok(c.get("/quotations/follow-ups"))["groups"]}


def fu_lines(fid):
    return [t["text"] for t in DB.projects.find_one({"id": fid})["timeline"] if t["text"].startswith("Follow-up")]


# Group order and shape (REQ-1233/1234 + FOL1 regression)
def test_group_order_and_card_fields(cons):
    _, q = silent_quote(cons, "fol2-i75-order")
    d = ok(cons.get("/quotations/follow-ups"))
    assert [g["id"] for g in d["groups"]] == ["callback_today", "opened_today", "expiring", "silent", "waiting"]
    assert d["timezone"] == "Asia/Kolkata" and d["today"] == today().isoformat()
    assert d["groups"][-1].get("collapsed") is True
    x = {i["number"]: i for i in d["groups"][3]["items"]}[q["number"]]
    assert x["last_note"] is None and x["notes_count"] == 0 and x["callback_on"] is None


# One Timeline line per note, exact text, owner sees it (REQ-1235)
def test_timeline_exact_and_one_per_note(cons, owner):
    fid, q = silent_quote(cons, "fol2-i75-tl")
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Called – no answer"}))
    assert fu_lines(fid) == [f"Follow-up: Called – no answer ({q['number']})"]
    tl = [t["text"] for t in ok(owner.get(f"/families/{fid}"))["timeline"] if t["text"].startswith("Follow-up")]
    assert tl == [f"Follow-up: Called – no answer ({q['number']})"]
    for who in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        r = client_for(who).get(f"/families/{fid}")
        if r.status_code == 200:
            assert not [t for t in r.json()["timeline"] if "Follow-up" in t["text"]], who


# Validation (REQ-1236): 400 plain messages, chip+text, 280 boundary, >2000 / bad date / unknown chip
def test_validation_edges(cons):
    fid, q = silent_quote(cons, "fol2-i75-val")
    u = f"/quotations/{q['number']}/follow-up-notes"
    for body in ({"text": ""}, {"chip": None, "text": "\n\t "}, {"text": "y" * 281}, {"chip": CB, "callback_on": None},
                 {"text": "ring", "callback_on": (today() - timedelta(days=1)).isoformat()}):
        r = cons.post(u, json=body)
        assert r.status_code == 400, (body, r.text)
        assert r.json()["error"]["message"] and "Traceback" not in r.text
    assert cons.post(u, json={"chip": "Bogus"}).status_code == 422
    assert cons.post(u, json={"chip": CB, "callback_on": "2026-13-40"}).status_code == 422
    big = cons.post(u, json={"text": "z" * 2001})
    print("2001-char status:", big.status_code, big.text[:200])
    assert DB.followup_notes.count_documents({"number": q["number"]}) == 0 and fu_lines(fid) == []
    n = ok(cons.post(u, json={"chip": "Asked for changes", "text": "w" * 280}))
    assert n["note"] == "Asked for changes – " + "w" * 280
    n2 = ok(cons.post(u, json={"text": "  padded  "}))
    assert n2["text"] == "padded"
    assert len(fu_lines(fid)) == 2


# Call-back: today (IST) allowed, future -> waiting, shift to today -> callback_today first, past -> overdue, later note clears
def test_callback_full_cycle(cons, owner):
    _, q = silent_quote(cons, "fol2-i75-cb")
    fri = today() + timedelta(days=(4 - today().weekday()) % 7 or 7)
    n = ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": CB, "callback_on": fri.isoformat()}))
    assert n["note"] == f"Call back on Fri {fri.day} {fri.strftime('%b')}"
    for c in (cons, owner):
        g = groups(c)
        assert q["number"] in g["waiting"] and all(q["number"] not in g[k] for k in ("callback_today", "opened_today", "expiring", "silent"))
    DB.followup_notes.update_one({"id": n["id"]}, {"$set": {"callback_on": today().isoformat()}})
    d = ok(cons.get("/quotations/follow-ups"))
    assert d["groups"][0]["id"] == "callback_today"
    x = {i["number"]: i for i in d["groups"][0]["items"]}[q["number"]]
    assert x["overdue"] is False
    DB.followup_notes.update_one({"id": n["id"]}, {"$set": {"callback_on": (today() - timedelta(days=3)).isoformat()}})
    assert groups(cons)["callback_today"][q["number"]]["overdue"] is True
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": "Spoke – thinking"}))
    g = groups(cons)
    assert q["number"] in g["silent"] and q["number"] not in g["callback_today"] and q["number"] not in g["waiting"]
    assert g["silent"][q["number"]]["notes_count"] == 2


# Call-back on an opened-today card moves it out of opened_today
def test_callback_removes_from_opened_today(cons):
    _, q = silent_quote(cons, "fol2-i75-open")
    lk = ok(cons.post(f"/quotations/{q['id']}/links"))
    DB.quote_links.update_one({"id": lk["id"]}, {"$set": {"opened_at": iso(now())}})
    assert q["number"] in groups(cons)["opened_today"]
    ok(cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"chip": CB, "callback_on": (today() + timedelta(days=2)).isoformat()}))
    g = groups(cons)
    assert q["number"] in g["waiting"] and q["number"] not in g["opened_today"]


# Roles (REQ-1237)
@pytest.mark.parametrize("who,code", [("estimator@vvinterio.test", 403), ("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403), (None, 401)])
def test_roles_all_three_endpoints(cons, who, code):
    _, q = silent_quote(cons, "fol2-i75-role")
    c = client_for(who) if who else httpx.Client(base_url=BASE, timeout=30)
    assert c.post(f"/quotations/{q['number']}/follow-up-notes", json={"text": "hi"}).status_code == code
    assert c.get(f"/quotations/{q['number']}/follow-up-notes").status_code == code
    assert c.get("/quotations/follow-ups").status_code == code
    assert DB.followup_notes.count_documents({"number": q["number"]}) == 0


# Unknown / archived quotation -> 404
def test_unknown_and_archived_404(cons):
    fid, q = silent_quote(cons, "fol2-i75-arch")
    assert cons.get("/quotations/Q-1999-0001/follow-up-notes").status_code == 404
    DB.quotations.update_many({"number": q["number"]}, {"$set": {"archived": True}})
    try:
        assert cons.post(f"/quotations/{q['number']}/follow-up-notes", json={"text": "hi"}).status_code == 404
    finally:
        DB.quotations.update_many({"number": q["number"]}, {"$unset": {"archived": ""}})
