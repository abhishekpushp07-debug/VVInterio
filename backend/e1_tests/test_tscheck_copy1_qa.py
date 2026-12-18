"""COPY1 QA extras: few-flats targeting, Copy-mode independence, forced failure + retry, used-in."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_copy1_fixture import drop, make  # noqa: E402

NAME = "tscheck COPY1QA"


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    d["o"] = client_for("owner@vvinterio.test")
    yield d
    drop(NAME)


def wait(o, bid, limit=60):
    t0 = time.time()
    while time.time() - t0 < limit:
        b = o.get(f"/vv/copy/batches/{bid}").json()
        if b["status"] != "running":
            return b
        time.sleep(0.2)
    raise AssertionError("batch did not finish")


def npat(o, flat):
    pack = o.get(f"/vv/flats/{flat}/pack").json()
    return sum(len(c["products"]) for s in pack["spaces"]["list"] for c in s.get("categories") or [])


def test_few_flats_only_change_those(fx):
    o = fx["o"]
    flats = sorted(u["id"] for u in db.units.find({"model_id": fx["model_T"]}, {"id": 1}))
    pick, other = flats[:2], flats[-1]
    before = npat(o, other)
    r = o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_A"], "mode": "copy",
                                       "targets": [{"kind": "flat", "id": f} for f in pick]})
    assert r.status_code == 200, r.text
    wait(o, r.json()["id"])
    assert npat(o, pick[0]) == 300
    after = npat(o, other)
    assert after == before, f"un-selected flat changed: products {before} -> {after} (flats resolve to whole model)"


def test_copy_mode_target_edit_leaves_source(fx):
    o = fx["o"]
    r = o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_A"], "mode": "copy", "pick": {"spaces": ["study"]},
                                       "targets": [{"kind": "model", "id": fx["model_P"]}]}).json()
    wait(o, r["id"])
    tgt = db.vv_items.find_one({"copy_batch": r["id"], "kind": "pattern"})
    src = db.vv_items.find_one({"owner_id": fx["model_A"], "sha": tgt["sha"], "deleted_at": None})
    res = o.patch(f"/vv/patterns/{tgt['id']}", json={"title": "tscheck target only"})
    assert res.status_code == 200, res.text
    assert db.vv_items.find_one({"id": src["id"]})["title"] != "tscheck target only"


def test_forced_failure_then_retry(fx):
    o = fx["o"]
    r = o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_A"], "mode": "copy",
                                       "targets": [{"kind": "model", "id": fx["model_P"]}, {"kind": "model", "id": fx["model_O"]}]}).json()
    db.models.update_one({"id": fx["model_O"]}, {"$set": {"deleted_at": "2020-01-01T00:00:00+00:00"}})
    b = wait(o, r["id"])
    db.models.update_one({"id": fx["model_O"]}, {"$set": {"deleted_at": None}})
    st = {t["label"].split(" · ")[0]: t["status"] for t in b["targets"]}
    if b["status"] != "failed":
        pytest.skip(f"could not force a failure (race): {st}")
    assert st["Model P"] == "done" and st["Model O"] == "failed"
    rr = o.post(f"/vv/copy/batches/{r['id']}/retry")
    assert rr.status_code == 200, rr.text
    b2 = wait(o, r["id"])
    assert b2["status"] == "done" and all(t["status"] == "done" for t in b2["targets"])
