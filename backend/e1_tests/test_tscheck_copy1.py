"""COPY1 — roles, preview == apply, Link vs Copy (zero new bytes), name mapping, conflicts, 144 flats, Undo (+ expired), history, Used in, Move up / down,
independent home, test/real guard + typed confirmation, family data untouched (sha256)."""
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_copy1_fixture import drop, make  # noqa: E402

NAME = "tscheck COPY1"


def fam_hash(fid):
    parts = [list(db[c].find({"family_id": fid}, {"_id": 0}).sort("id", 1)) for c in ("card1_selections", "pre5_versions", "shares")]
    parts.append(db.projects.find_one({"id": fid}, {"_id": 0, "sels": 1, "family": 1}))
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    d["o"] = client_for("owner@vvinterio.test")
    d["fam0"] = fam_hash(d["family"])
    yield d
    drop(NAME)


def body(fx, targets, **kw):
    return {"source_kind": "model", "source_id": fx["model_A"], "targets": targets, **kw}


def wait(o, bid, limit=60):
    t0 = time.time()
    while time.time() - t0 < limit:
        b = o.get(f"/vv/copy/batches/{bid}").json()
        if b["status"] != "running":
            return b, time.time() - t0
        time.sleep(0.2)
    raise AssertionError("batch did not finish")


def test_roles(fx):
    b = body(fx, [{"kind": "model", "id": fx["model_P"]}])
    for who in ("consultant@vvinterio.test", "estimator@vvinterio.test"):
        assert client_for(who).post("/vv/copy/preview", json=b).status_code == 403
        assert client_for(who).post("/vv/copy/apply", json=b).status_code == 403


def test_preview_mapping_and_144_flats_copy_zero_bytes(fx):
    o = fx["o"]
    flats = [u["id"] for u in db.units.find({"model_id": fx["model_T"]}, {"id": 1})]
    assert len(flats) == 144
    b = body(fx, [{"kind": "flat", "id": f} for f in flats] + [{"kind": "model", "id": fx["model_O"]}], mode="copy")
    t0 = time.time()
    p = o.post("/vv/copy/preview", json=b).json()
    assert time.time() - t0 < 3
    rows = {r["label"]: r for r in p["targets"]}
    assert set(rows) == {"144 flats · Model T", "Model O · all 1 flat"}  # 144 picked flats = one flat-level target (only those flats)
    assert rows["144 flats · Model T"]["counts"]["spaces"] == 0 and rows["144 flats · Model T"]["counts"]["products"] == 300  # Living room + Master bedroom only (no new spaces for some flats)
    rows["Model O"] = rows.pop("Model O · all 1 flat")
    rows["Model T"] = rows.pop("144 flats · Model T")
    assert rows["Model O"]["counts"]["spaces"] == 7  # "living  room" = "Living room"; the other 7 spaces are new
    assert rows["Model O"]["counts"]["categories"] == 3 and rows["Model O"]["counts"]["products"] == 300 and rows["Model O"]["counts"]["patterns"] == 30
    assert {u["name"] for u in rows["Model O"]["unmatched"]} == {"Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Kids room", "Study", "Balcony"}
    r = o.post("/vv/copy/apply", json=b).json()
    done, secs = wait(o, r["id"])
    assert done["status"] == "done" and secs < 30 and done["progress"] == "2/2 targets"
    assert sorted(t["counts"].items() for t in done["targets"]) == sorted(v["counts"].items() for v in rows.values())  # preview == apply
    mine = [x.get("asset_id") for x in db.vv_items.find({"copy_batch": r["id"]}, {"asset_id": 1})]  # TST1: scoped to this copy (other xdist workers upload meanwhile)
    src_assets = {x.get("asset_id") for x in db.vv_items.find({"owner_id": fx["model_A"], "deleted_at": None}, {"asset_id": 1})}
    assert mine and set(mine) <= src_assets  # zero new bytes: every copied item points at the source's stored asset
    src = {x["sha"] for x in db.vv_items.find({"owner_id": fx["model_A"], "deleted_at": None})}
    got = {x["sha"] for x in db.vv_items.find({"owner_id": fx["model_O"], "copy_batch": r["id"]})}
    assert got == src and not db.vv_items.find_one({"copy_batch": r["id"], "link_of": {"$exists": True}})
    pack = o.get(f"/vv/flats/{flats[0]}/pack").json()
    assert sum(len(c["products"]) for s in pack["spaces"]["list"] for c in s.get("categories") or []) == 300
    fx["copy_batch"] = r["id"]


def test_link_edit_shows_in_target_then_replace_and_undo(fx):
    o = fx["o"]
    b = body(fx, [{"kind": "model", "id": fx["model_P"]}], pick={"spaces": ["living room"]}, links=False, plans=False)
    r = o.post("/vv/copy/apply", json=b).json()
    wait(o, r["id"])
    srcp = db.vv_items.find_one({"owner_id": fx["model_A"], "kind": "pattern", "space_id": fx["spaces_A"]["Living room"], "deleted_at": None})
    o.patch(f"/vv/patterns/{srcp['id']}", json={"title": "Linked oak"})
    liv = next(s for s in o.get(f"/vv/models/{fx['model_P']}/patterns").json()["spaces"] if s["name"] == "Living room")
    assert any(x["title"] == "Linked oak" for x in liv["items"])  # REQ-1961
    used = o.get(f"/vv/copy/used-in/{srcp['id']}").json()
    assert "Model A (Aqua)" in used["text"] and "Model P (Pearl)" in used["text"]
    p = o.post("/vv/copy/preview", json={**b, "conflict": "replace"}).json()["targets"][0]["counts"]
    r2 = o.post("/vv/copy/apply", json={**b, "conflict": "replace"}).json()
    d2, _ = wait(o, r2["id"])
    assert d2["targets"][0]["counts"] == p and p["replace"] == p["patterns"] + p["products"] > 0
    old = list(db.vv_items.find({"archived_by_copy": r2["id"]}))
    assert len(old) == p["replace"] and all(x["deleted_at"] is None for x in old)  # archived, never deleted
    u = o.post(f"/vv/copy/batches/{r2['id']}/undo").json()
    assert u["undo"] == "undone"
    assert db.vv_items.count_documents({"id": {"$in": [x["id"] for x in old]}, "archived_at": None, "deleted_at": None}) == len(old)
    assert db.vv_items.count_documents({"copy_batch": r2["id"], "deleted_at": None}) == 0
    w0 = db.tour_links.find_one({"kind": "model", "target_id": fx["model_O"], "vv1": True})
    r3 = o.post("/vv/copy/apply", json=body(fx, [{"kind": "model", "id": fx["model_O"]}], pick={"spaces": ["balcony"]})).json()
    wait(o, r3["id"])
    assert db.tour_links.find_one({"kind": "model", "target_id": fx["model_O"], "vv1": True})  # link copied
    o.post(f"/vv/copy/batches/{r3['id']}/undo")
    assert (db.tour_links.find_one({"kind": "model", "target_id": fx["model_O"], "vv1": True}, {"_id": 0}) or None) == (w0 and {k: v for k, v in w0.items() if k != "_id"})
    sk = o.post("/vv/copy/preview", json=b).json()["targets"][0]["counts"]
    assert sk["skip"] == p["replace"] and sk["patterns"] == 0  # Skip (default) adds nothing twice


def test_undo_expired_history_and_audit(fx):
    o = fx["o"]
    db.copy_batches.update_one({"id": fx["copy_batch"]}, {"$set": {"undo_until": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}})
    r = o.post(f"/vv/copy/batches/{fx['copy_batch']}/undo")
    assert r.status_code == 410 and "Undo expired" in r.text
    h = o.get("/vv/copy/history").json()["batches"]
    mine = next(x for x in h if x["id"] == fx["copy_batch"])
    assert mine["undo"] == "expired" and mine["by"] and mine["source_label"] == "Model A" and mine["mode"] == "copy" and mine["totals"]["products"] == 600
    assert db.card1_audit.count_documents({"key": fx["copy_batch"], "action": "copy"}) == 1


def test_independent_home_and_move_up_down(fx):
    o = fx["o"]
    r = o.post("/vv/copy/apply", json={"source_kind": "model", "source_id": fx["model_P"], "targets": [{"kind": "flat", "id": fx["home"]}]}).json()
    d, _ = wait(o, r["id"])
    m = db.units.find_one({"id": fx["home"]})["model_id"]
    assert d["status"] == "done" and db.models.find_one({"id": m})["name"] == "Home 901"
    o.post(f"/vv/copy/batches/{r['id']}/undo")
    assert not db.units.find_one({"id": fx["home"]}).get("model_id")
    x = db.vv_items.find_one({"owner_id": fx["model_A"], "kind": "pattern", "space_id": fx["spaces_A"]["Study"], "deleted_at": None, "archived_at": None})
    mv = o.post(f"/vv/copy/move/{x['id']}", json={"to": "tower"}).json()
    up = db.vv_items.find_one({"copy_batch": mv["id"]})
    assert up["owner_kind"] == "tower" and up["owner_id"] == fx["towers"]["Aqua"] and not up.get("link_of")
    study = next(s for s in o.get(f"/vv/models/{fx['model_A']}/patterns").json()["spaces"] if s["name"] == "Study")
    assert any(i["id"] == up["id"] and i["source"] == "tower" for i in study["items"])  # siblings inherit it
    o.post(f"/vv/copy/batches/{mv['id']}/undo")
    assert db.vv_items.find_one({"id": x["id"]})["archived_at"] is None
    mv2 = o.post(f"/vv/copy/move/{x['id']}", json={"to": "tower"}).json()
    up2 = db.vv_items.find_one({"copy_batch": mv2["id"]})
    dn = o.post(f"/vv/copy/move/{up2['id']}", json={"to": "model", "model_id": fx["model_P"]}).json()
    pinned = db.vv_items.find_one({"copy_batch": dn["id"]})
    assert pinned["owner_kind"] == "model" and pinned["owner_id"] == fx["model_P"] and db.vv_items.find_one({"id": up2["id"]})["archived_at"]  # Move down: one model only
    o.post(f"/vv/copy/batches/{dn['id']}/undo")
    assert db.vv_items.find_one({"id": up2["id"]})["archived_at"] is None


def test_guards_test_real_and_typed_confirmation(fx):
    o = fx["o"]
    real = {"id": "tscheck-real-sim", "name": "Veena Vatika", "vv1": True, "test_only": False, "deleted_at": None, "archived_at": None}
    if db.sites.find_one({"vv1": True, "test_only": {"$ne": True}}):
        pytest.skip("a real Veena Vatika exists — don't simulate one")
    db.sites.insert_one(dict(real))
    db.towers.insert_one({"id": "tscheck-real-tower", "site_id": real["id"], "name": "Sim", "vv1": True, "test_only": False, "deleted_at": None})
    try:
        r = o.post("/vv/copy/preview", json=body(fx, [{"kind": "tower", "id": "tscheck-real-tower"}]))
        assert r.status_code == 400 and "Test and real projects can't be mixed" in r.text
        rr = o.post("/vv/copy/preview", json={"source_kind": "tower", "source_id": "tscheck-real-tower", "targets": [{"kind": "tower", "id": "tscheck-real-tower"}]}).json()
        assert rr["needs_confirm"] == "Veena Vatika"
        a = o.post("/vv/copy/apply", json={"source_kind": "tower", "source_id": "tscheck-real-tower", "targets": [{"kind": "tower", "id": "tscheck-real-tower"}]})
        assert a.status_code == 400 and 'Type "Veena Vatika"' in a.json()["error"]["message"]  # never applied to real data
        assert not db.copy_batches.find_one({"site_id": real["id"]})
    finally:
        db.towers.delete_one({"id": "tscheck-real-tower"})
        db.sites.delete_one({"id": real["id"]})


def test_family_data_untouched(fx):
    assert fam_hash(fx["family"]) == fx["fam0"]


def test_two_flats_of_a_shared_model_only(fx):
    o = fx["o"]
    new = sorted(u["id"] for u in db.units.find({"model_id": fx["model_T"]}))[:3]  # three flats on shared Model T
    pick, other = new[:2], new[2]
    base = {f: o.get(f"/vv/flats/{f}/pack").json() for f in new}
    count = lambda pk: sum(len(c["products"]) for s in pk["spaces"]["list"] for c in s.get("categories") or []) + sum(len(s.get("patterns") or []) for s in pk["spaces"]["list"])  # noqa: E731
    b = body(fx, [{"kind": "flat", "id": f} for f in pick], mode="copy", pick={"spaces": ["bedroom 2"]})
    b["source_id"] = fx["model_P"]
    b["pick"] = {"spaces": ["living room"]}
    p = o.post("/vv/copy/preview", json=b).json()["targets"]
    assert [r["label"] for r in p] == ["2 flats · Model T"] and p[0]["units"] == 2
    r = o.post("/vv/copy/apply", json=b).json()
    d, _ = wait(o, r["id"])
    assert d["targets"][0]["counts"] == p[0]["counts"]
    after = {f: o.get(f"/vv/flats/{f}/pack").json() for f in new}
    assert count(after[other]) == count(base[other])  # the unselected flat on the same model is untouched
    assert all(count(after[f]) > count(base[f]) for f in pick)
    o.post(f"/vv/copy/batches/{r['id']}/undo")
    assert all(count(o.get(f"/vv/flats/{f}/pack").json()) == count(base[f]) for f in new)
