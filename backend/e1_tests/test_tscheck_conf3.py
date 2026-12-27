"""CONF3 (REQ-2960..2965): Confirm on a production-shaped VV flat (look heart + unnamed package Defaults + vibe Suggested / From-your-vibe rows +
a default pattern with no name), an optional part that can't be read is skipped and recorded (never a failed Confirm), the version stays a valid
document, hearts / earlier versions unchanged, and every Ref lands in the Owner-only Error log. Snapshot of everything else, 0 paid AI.
Fixture: e1_tests/uitest_conf3_fixture.py (memory/product/conf3/fixture.json)."""
import asyncio
import json
import logging
import os
import sys
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/conf3/fixture.json"))
A, B = FX["families"]["A"], FX["families"]["B"]
FAM = [A["family"], B["family"]]


def snap():
    return {"hearts": db.card1_selections.count_documents({"family_id": {"$nin": FAM}}), "versions": db.pre5_versions.count_documents({"family_id": {"$nin": FAM}}),
            "notes": db.step_notes.count_documents({"family_id": {"$nin": FAM}}), "skips": db.card1_vibe_skips.count_documents({"family_id": {"$nin": FAM}}),
            "patterns": db.vv_items.count_documents({"kind": "pattern"}), "vibes": db.vibe_boards.count_documents({})}


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def guard():
    s0, a0 = snap(), db.ai_calls.count_documents({"mock": {"$ne": True}})
    db.pre5_versions.delete_many({"family_id": {"$in": FAM}})  # test-only families: start from version 0 every run
    yield
    db.step_notes.delete_many({"family_id": {"$in": FAM}, "conf3_broken": True})
    assert snap() == s0
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


def hearts(fid):
    return sorted(json.dumps(r, sort_keys=True, default=str) for r in db.card1_selections.find({"family_id": fid}, {"_id": 0}))


def test_production_shape_confirms_and_is_idempotent(o):
    sid, h0 = A["session"], hearts(A["family"])
    hub = o.get(f"/card1/{sid}/hub").json()
    assert [s["pattern"]["state"] for s in hub["spaces"]] == ["default"] * 3 and hub["n_missing"] == 1  # unnamed defaults · WARDROBE to choose
    plan = o.get(f"/roomplan/{sid}").json()
    liv = plan["rooms"][0]
    assert liv["pattern"]["title"] is None and {p["label"] for p in liv["products"]} >= {"From your vibe", "Suggested", "You chose ♥"}
    assert o.post(f"/card1/{sid}/confirm", json={}).status_code == 409  # 1 to choose → the sheet first
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text
    assert r.json()["confirm_note"] == "Confirmed as version 1" and "confirm_skipped" not in r.json()
    v = db.pre5_versions.find_one({"family_id": A["family"], "n": 1})
    assert v["skipped"] == [] and v["snapshot"]["spaces"][0]["looks"][0]["title"] == "Ivory Neo-classical" and v["plan"] and v["counts"]["default"] >= 8
    r2 = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r2.json()["confirm_note"] == "Already confirmed as version 1"
    assert db.pre5_versions.count_documents({"family_id": A["family"]}) == 1 and hearts(A["family"]) == h0  # REQ-2965


def test_broken_optional_part_is_skipped_recorded_and_logged(o):
    sid = B["session"]
    uid = db.present_sessions.find_one({"id": sid})["unit_id"]
    db.step_notes.insert_one({"id": uuid.uuid4().hex[:12], "family_id": B["family"], "unit_id": uid, "kind": "item", "key": "item:broken", "step": "heart",
                              "room": "whole", "conf3_broken": True})  # an older note shape (no item_key): notes can't be read
    h0 = hearts(B["family"])
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text
    assert r.json()["confirm_skipped"] == ["notes"]
    v = db.pre5_versions.find_one({"family_id": B["family"]}, sort=[("n", -1)])
    sk = v["skipped"][0]
    assert sk["part"] == "notes" and sk["error"] == "KeyError" and len(sk["ref"]) == 8 and v["notes2"] == []
    assert hearts(B["family"]) == h0
    e = o.get("/errlog", params={"q": sk["ref"]}).json()["errors"]
    assert len(e) == 1 and e[0]["endpoint"] == "/api/card1/{sid}/confirm" and e[0]["role"] == "Owner" and e[0]["type"] == "KeyError"
    assert e[0]["ids"] == {"sid": sid} and "item_key" in e[0]["trace"] and e[0]["method"] == "POST"


def test_error_log_owner_only_and_search():
    assert client_for("designer@vvinterio.test").get("/errlog").status_code == 403
    assert client_for("consultant@vvinterio.test").get("/errlog").status_code == 403
    o = client_for("owner@vvinterio.test")
    assert o.get("/errlog", params={"q": "ZZZZ0000"}).json()["errors"] == []
    assert o.get("/errlog").json()["keep_days"] == 30


def test_handler_masks_contact_details_and_keeps_ids_only():
    import errlog
    ref, h = uuid.uuid4().hex[:8].upper(), errlog.Handler()
    logging.getLogger("vv").addHandler(h)  # the server installs it at start; this test process adds its own
    try:
        raise ValueError("bad row for someone@example.org 9876543210")
    except ValueError:
        logging.getLogger("vv").error("Test failed ref=%s", ref, exc_info=True)
    finally:
        logging.getLogger("vv").removeHandler(h)
    row = db.error_log.find_one({"ref": ref})
    assert row and "<email>" in row["trace"] and "<phone>" in row["trace"] and "9876543210" not in json.dumps(row, default=str)
    assert db.error_log.index_information()["at_dt_1"]["expireAfterSeconds"] == 30 * 86400
    db.error_log.delete_one({"ref": ref})
    assert errlog.mask("a@b.co 9123456789") == "<email> <phone>"


def test_storable_makes_parts_bson_safe_and_drops_oversize():
    import pre5
    sk = []
    v = pre5._storable({"rich": {"tags": {"a", "b"}}, "notes2": [], "plan": [], "lst": [], "snapshot": {"spaces": []}}, sk)
    assert sorted(v["rich"]["tags"]) == ["a", "b"] and sk == []
    big = "x" * 1_000_000
    v = pre5._storable({"rich": [big] * 16, "notes2": [], "plan": [], "lst": [], "snapshot": {"spaces": []}}, sk)
    assert v["rich"] is None and sk[0]["part"] == "book inputs" and sk[0]["error"] == "TooLarge"


def test_every_vv_model_confirm_parts_dry_run():
    """Q-2960 on this database: every VV model's first flat — the snapshot, room plan, signatures, notes, book inputs and the version document."""
    import bson
    import book2
    import note2
    import pre5
    import present2

    async def run():
        bad, n = [], 0
        for m in db.models.find({"spaces.0": {"$exists": True}}, {"_id": 0, "id": 1}):
            u = db.units.find_one({"model_id": m["id"]}, {"_id": 0, "id": 1})
            if not u:
                continue
            n += 1
            fid = "conf3-dry-" + m["id"]
            try:
                lst = ((await present2.unit_pack(u["id"]) or {}).get("spaces") or {}).get("list") or []
                snap = await pre5.hub_data(fid, u["id"], lst)
                doc = {"snapshot": snap, "lst": lst, "rich": await book2.rich_inputs(fid, u["id"]), **await pre5.plan_record(fid, u["id"]),
                       "sel_sig": await pre5.sel_sig(fid, u["id"]), "notes2": await note2.grouped(fid, u["id"]), "d": pre5.digest(snap), "g": pre5.groups_of(snap)}
                assert len(bson.encode(doc)) < 15_000_000
            except Exception as e:  # noqa: BLE001
                bad.append((m["id"], repr(e)[:160]))
        return n, bad
    n, bad = asyncio.new_event_loop().run_until_complete(run())
    print(f"models checked: {n}")
    assert n > 0 and bad == []
