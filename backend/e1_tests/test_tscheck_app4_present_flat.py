# APP4 JRN-1708/1709: present the two-flat VV customer for the chosen flat; meetings list records exactly that flat.
from conftest import client_for

TWO_FLAT = "493818bbbca1"   # uitest VVC1 Two-flat family (fixture from briefing)
OLIVE, PEARL = "c908e97f4f5f", "c4b53ca6dcd3"


def _meetings(c):
    r = c.get(f"/vv/customers/{TWO_FLAT}/meetings")
    assert r.status_code == 200, r.text[:200]
    return r.json()["meetings"]


def test_present_requires_flat_choice_when_two_flats():
    c = client_for("consultant@vvinterio.test")
    r = c.post(f"/vv/customers/{TWO_FLAT}/present", json={})
    assert r.status_code == 400, r.text[:200]
    assert r.json()["error"]["code"] == "choose_flat"


def test_present_olive_then_pearl_logs_only_chosen_flats():
    c = client_for("consultant@vvinterio.test")
    from uitest_card1_fixture import db as _db  # REL2: start clean — an open meeting left by another suite (VVC1/VVC2) would be resumed, not logged as new
    for s in _db.present_sessions.find({"family_id": TWO_FLAT, "ended_at": None}, {"_id": 0, "id": 1}):
        c.post(f"/present/{s['id']}/end")
    before = {m["id"] for m in _meetings(c)}
    r = c.post(f"/vv/customers/{TWO_FLAT}/present", json={"unit_id": OLIVE})
    assert r.status_code == 200 and r.json()["flat"] == "Olive 121", r.text[:200]
    olive_sid = r.json()["id"]
    assert c.post(f"/present/{olive_sid}/end").status_code == 200
    r = c.post(f"/vv/customers/{TWO_FLAT}/present", json={"unit_id": PEARL})
    assert r.status_code == 200 and r.json()["flat"] == "Pearl 205", r.text[:200]
    pearl_sid = r.json()["id"]
    assert c.post(f"/present/{pearl_sid}/end").status_code == 200
    new = [m for m in _meetings(c) if m["id"] not in before]
    flats = sorted(m["flat"] for m in new)
    # expected: exactly one Olive 121 meeting and one Pearl 205 meeting
    assert flats == ["Olive 121", "Pearl 205"], f"new meetings logged: {[(m['id'], m['flat'], m['at']) for m in new]}"


# --- Switch-flat regression (same module: shares the one two-flat customer, so it runs on one worker) ---
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

import pytest  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def two_flat():
    for f in db.projects.find({"kind": "family", "project_scope": {"$ne": None}, "flats.1": {"$exists": True}}, {"_id": 0, "id": 1, "flats": 1}):
        return f["id"], [x["unit_id"] for x in f["flats"][:2]]
    pytest.skip("no two-flat VV customer")


def open_ids(fid):
    return [s["id"] for s in db.present_sessions.find({"family_id": fid, "ended_at": None}, {"_id": 0, "id": 1})]


def test_switch_flat_makes_exactly_one_meeting_for_the_chosen_flat():
    c = client_for("owner@vvinterio.test")
    fid, (a, b) = two_flat()
    for sid in open_ids(fid):
        c.post(f"/present/{sid}/end")
    before = db.present_sessions.count_documents({"family_id": fid})
    r = c.post(f"/vv/customers/{fid}/present", json={"unit_id": a})
    sa = r.json()["id"]
    c.patch(f"/present/{sa}", json={"chapter": "flat"})  # used → switching ends it
    r = c.post(f"/vv/customers/{fid}/present", json={"unit_id": b})
    sb = r.json()["id"]
    rows = list(db.present_sessions.find({"family_id": fid}, {"_id": 0, "id": 1, "unit_id": 1, "ended_at": 1}).sort("started_at", 1))[before:]
    assert [(x["id"], x["unit_id"]) for x in rows] == [(sa, a), (sb, b)]
    assert rows[0]["ended_at"] and not rows[1]["ended_at"] and open_ids(fid) == [sb]
    c.post(f"/present/{sb}/end")
    n = db.present_sessions.count_documents({"family_id": fid})
    r = c.post(f"/vv/customers/{fid}/present", json={"unit_id": b})  # after an end: one new meeting for the chosen flat, no stray one for flat 1
    assert db.present_sessions.count_documents({"family_id": fid}) == n + 1 and r.json()["unit_id"] == b
    assert db.present_sessions.find_one({"id": r.json()["id"]})["unit_id"] == b
    c.post(f"/present/{r.json()['id']}/end")


def test_double_tap_opens_one_meeting():
    c = client_for("owner@vvinterio.test")
    fid, (a, b) = two_flat()
    for sid in open_ids(fid):
        c.post(f"/present/{sid}/end")
    n = db.present_sessions.count_documents({"family_id": fid})
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda _: c.post(f"/vv/customers/{fid}/present", json={"unit_id": b}), range(4)))
    assert all(r.status_code == 200 for r in res), [r.text for r in res]
    assert len({r.json()["id"] for r in res}) == 1 and db.present_sessions.count_documents({"family_id": fid}) == n + 1
    assert open_ids(fid) == [res[0].json()["id"]] and db.present_sessions.find_one({"id": res[0].json()["id"]})["unit_id"] == b
    c.post(f"/present/{res[0].json()['id']}/end")
