"""COPY1.x retest: few flats (link+copy, preview label, undo), all-144 vs individual, Choose pick counts, Used in / Move / Move down + undo."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_copy1_fixture import drop, make  # noqa: E402

NAME = "tscheck COPY1X"


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    d["o"] = client_for("owner@vvinterio.test")
    d["flats"] = sorted(u["id"] for u in db.units.find({"model_id": d["model_T"]}, {"id": 1}))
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


def npack(o, flat):
    pack = o.get(f"/vv/flats/{flat}/pack").json()
    sp = pack["spaces"]["list"]
    return sum(len(c["products"]) for s in sp for c in s.get("categories") or []), sum(len(s.get("patterns") or []) for s in sp)


@pytest.mark.parametrize("mode", ["link", "copy"])
def test_few_flats_preview_apply_undo(fx, mode):
    o, fl = fx["o"], fx["flats"]
    pick, other = (fl[:2], fl[-1]) if mode == "link" else (fl[2:4], fl[-2])
    body = {"source_kind": "model", "source_id": fx["model_A"], "mode": mode, "targets": [{"kind": "flat", "id": f} for f in pick]}
    pv = o.post("/vv/copy/preview", json=body).json()
    assert [t["label"] for t in pv["targets"]] == ["2 flats · Model T"], pv["targets"]
    b0 = [npack(o, f) for f in pick + [other]]
    r = o.post("/vv/copy/apply", json=body)
    assert r.status_code == 200, r.text
    b = wait(o, r.json()["id"])
    assert b["status"] == "done", b
    a = [npack(o, f) for f in pick + [other]]
    assert a[0][0] > b0[0][0] and a[1][0] > b0[1][0], (b0, a)
    assert a[2] == b0[2], f"unselected flat changed {b0[2]} -> {a[2]}"
    u = o.post(f"/vv/copy/batches/{b['id']}/undo")
    assert u.status_code == 200, u.text
    assert [npack(o, f) for f in pick + [other]] == b0


def test_all_flats_model_and_144_individual(fx):
    o, fl = fx["o"], fx["flats"]
    assert len(fl) == 144
    pv = o.post("/vv/copy/preview", json={"source_kind": "model", "source_id": fx["model_A"], "targets": [{"kind": "model", "id": fx["model_T"]}]}).json()
    assert pv["targets"][0]["label"] == "Model T · all 144 flats", pv["targets"][0]["label"]
    src_assets = {x["asset_id"] for x in db.vv_items.find({"owner_id": fx["model_A"], "deleted_at": None}, {"asset_id": 1}) if x.get("asset_id")}
    t0 = time.time()
    r = o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_A"], "mode": "copy", "targets": [{"kind": "flat", "id": f} for f in fl]})
    assert r.status_code == 200, r.text
    b = wait(o, r.json()["id"], 60)
    dt = time.time() - t0
    assert b["status"] == "done" and dt <= 30, (b["status"], dt)
    new = list(db.vv_items.find({"copy_batch": b["id"]}, {"asset_id": 1}))
    assert new and all(x.get("asset_id") in src_assets for x in new if x.get("asset_id")), "new bytes stored"
    assert npack(o, fl[77])[0] >= 300
    o.post(f"/vv/copy/batches/{b['id']}/undo")


def test_choose_4_patterns_2_sofas(fx):
    o = fx["o"]
    tree = o.get(f"/vv/copy/source/model/{fx['model_A']}").json()
    liv = next(s for s in tree["spaces"] if s["key"] == "living room")
    sofa = next(c for c in liv["categories"] if c["key"] == "sofa")
    items = [p["id"] for p in liv["patterns"][:4]] + [p["id"] for p in sofa["products"][:2]]
    body = {"source_kind": "model", "source_id": fx["model_A"], "pick": {"items": items}, "conflict": "alongside", "targets": [{"kind": "model", "id": fx["model_P"]}]}
    c = o.post("/vv/copy/preview", json=body).json()["targets"][0]["counts"]
    assert (c["patterns"], c["products"]) == (4, 2), c
    b = wait(o, o.post("/vv/copy/apply", json=body).json()["id"])
    tc = b["targets"][0].get("counts") or {}
    assert db.vv_items.count_documents({"copy_batch": b["id"], "kind": "pattern"}) == 4
    assert db.vv_items.count_documents({"copy_batch": b["id"], "kind": "product"}) == 2, tc
    o.post(f"/vv/copy/batches/{b['id']}/undo")


def test_used_in_move_and_move_down(fx):
    o, fl = fx["o"], fx["flats"]
    tree = o.get(f"/vv/copy/source/model/{fx['model_A']}").json()
    pid = tree["spaces"][0]["patterns"][0]["id"]
    b = wait(o, o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_A"], "pick": {"items": [pid]},
                                                "targets": [{"kind": "flat", "id": f} for f in fl[10:13]]}).json()["id"])
    ui = o.get(f"/vv/copy/used-in/{pid}").json()
    assert "3 flats of Model T" in ui["text"], ui["text"]
    mv = o.post(f"/vv/copy/move/{pid}", json={"to": "tower"})
    assert mv.status_code == 200, mv.text
    moved = db.vv_items.find_one({"copy_batch": mv.json()["id"], "owner_kind": "tower"}, {"id": 1})
    assert moved, "nothing at tower"
    ui2 = o.get(f"/vv/copy/used-in/{moved['id']}").json()
    assert ui2["owner_kind"] == "tower" and ui2["move_down"], ui2
    dn = o.post(f"/vv/copy/move/{moved['id']}", json={"to": "model", "model_id": ui2["move_down"][0]["id"]})
    assert dn.status_code == 200, dn.text
    for bid in (dn.json()["id"], mv.json()["id"]):
        assert o.post(f"/vv/copy/batches/{bid}/undo").status_code == 200
    assert db.vv_items.find_one({"id": pid})["archived_at"] is None, "move undo did not restore original"
    o.post(f"/vv/copy/batches/{b['id']}/undo")


def test_downstream_family_untouched(fx):
    import hashlib
    import json
    o, fl = fx["o"], fx["flats"]
    snap = lambda: hashlib.sha256(json.dumps(list(db.pre5_versions.find({"family_id": fx["family"]}, {"_id": 0})), sort_keys=True, default=str).encode()).hexdigest()  # noqa: E731
    before, pf = snap(), npack(o, fx["pearl_flat"])
    b = wait(o, o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_A"], "targets": [{"kind": "flat", "id": f} for f in fl[20:22]]}).json()["id"])
    assert snap() == before and npack(o, fx["pearl_flat"]) == pf and npack(o, fl[30]) == (0, 0)
    o.post(f"/vv/copy/batches/{b['id']}/undo")
