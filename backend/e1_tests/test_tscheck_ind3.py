"""IND3 InDesigns for a flat (REQ-2870..2882): roles, upload / dupes / limit 20 incl. shared, order, hide per flat, archive / restore + Undo,
meeting "Made for your flat" (pack hook) → heart → Confirm → version → New design book, COPY1 preview / apply / limit / undo, snapshot, 0 AI.
Fixture: e1_tests/uitest_ind3_fixture.py (memory/product/ind3/fixture.json)."""
import asyncio
import io
import json
import os
import sys
import time

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

SERIAL = "ind3"
FX = json.load(open("/app/memory/product/ind3/fixture.json"))
MID, A, B = FX["model"], FX["a"], FX["b"]
P = f"/vv/models/{MID}/indesigns"


def jpg(seed, size=(640, 480)):
    b = io.BytesIO()
    Image.new("RGB", size, ((seed * 37) % 255, (seed * 91) % 255, (seed * 53) % 255)).save(b, "JPEG")
    return b.getvalue()


def add(o, name, seed, rooms=(), path=P, **form):
    files = [("hero", (f"h{seed}.jpg", jpg(seed), "image/jpeg"))] + [("rooms", (f"r{seed}-{i}.jpg", jpg(seed * 100 + i + 1), "image/jpeg")) for i, _ in enumerate(rooms)]
    return o.post(path, data={"name": name, "room_spaces": list(rooms), **form}, files=files)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def snap():
    fam = [A["family"], B["family"]]
    return {"styles": db.indesign_styles.count_documents({}), "packages": db.packages.count_documents({}), "patterns": db.vv_items.count_documents({"kind": "pattern"}),
            "hearts": db.card1_selections.count_documents({"family_id": {"$nin": fam}}), "versions": db.pre5_versions.count_documents({"family_id": {"$nin": fam}})}


@pytest.fixture(scope="module", autouse=True)
def guard():
    s0, a0 = snap(), db.ai_calls.count_documents({"mock": {"$ne": True}})
    db.vv_items.delete_many({"kind": "indesign", "site_id": FX["site"]})
    yield
    db.vv_items.delete_many({"kind": "indesign", "site_id": FX["site"]})
    assert snap() == s0  # 0 changes to styles, packages, patterns, other families' hearts / versions
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


def test_roles_read_only_for_front_desk_and_estimator(o):
    for who in ("frontdesk@vvinterio.test", "consultant@vvinterio.test"):
        c = client_for(who)
        r = c.get(P)
        assert r.status_code == 200 and r.json()["can_edit"] is False
        assert add(c, "Nope", 1).status_code == 403


def test_no_uploads_chapter_identical(o):
    r = o.get(f"/families/{A['family']}/indesign", params={"unit_id": A["unit"]})
    assert r.status_code == 200 and r.json()["made"] == [] and r.json()["styles"]


def test_upload_rules(o):
    r = add(o, "Warm Teak Home", 2, ["living room", "master bedroom"], category="Luxe", story="Teak, cane and brass for the Mehta family")
    assert r.status_code == 200, r.text
    x = r.json()["added"]
    assert x["category"] == "Luxe" and [q["space"] for q in x["rooms"]] == ["Living room", "Master bedroom"] and r.json()["count"] == 1
    assert add(o, "Same hero again", 2).json()["error"]["code"] == "duplicate"
    assert add(o, "Bad category", 3, category="Boho").status_code == 400
    assert add(o, "Bad space", 4, ["garage"]).status_code == 400
    heic = o.post(P, data={"name": "Heic"}, files=[("hero", ("x.heic", b"\x00\x00\x00\x18ftypheic" + b"0" * 64, "image/heic"))])
    assert heic.status_code == 400 and "JPG" in heic.text
    r = o.post(f"/vv/indesigns/{x['id']}/rooms", data={"spaces": ["Kitchen", "Kitchen"]},
               files=[("files", ("k.jpg", jpg(900), "image/jpeg")), ("files", ("k2.jpg", jpg(900), "image/jpeg"))])
    assert r.status_code == 200 and len(r.json()["rooms"]) == 3  # the exact duplicate in the same upload is skipped


def test_meeting_made_for_your_flat_first_then_heart_confirm_book(o):
    r = o.get(f"/families/{A['family']}/indesign", params={"unit_id": A["unit"]}).json()
    m = r["made"][0]
    assert m["name"] == "Warm Teak Home" and m["key"].startswith("design:ind3-") and m["rooms"] and r["styles"]
    sp = o.get(f"/card1/{A['session']}/heart-rooms").json()["spaces"]
    liv = next(s["id"] for s in sp if s["name"] == "Living room")
    h = o.post(f"/card1/{A['session']}/heart", json={"key": m["key"], "kind": "design", "title": m["name"], "asset_id": m["hero"]["asset_id"],
                                                     "source": "InDesign · Made for your flat", "rooms": [liv]})
    assert h.status_code == 200, h.text
    rk = m["rooms"][0]
    assert o.post(f"/card1/{A['session']}/heart", json={"key": rk["key"], "kind": "design", "title": f"{m['name']} · {rk['room']}", "asset_id": rk["asset_id"],
                                                        "rooms": [next(s["id"] for s in sp if s["name"] == rk["room"])]}).status_code == 200
    c = o.post(f"/card1/{A['session']}/confirm", json={"anyway": True}, timeout=120)
    assert c.status_code == 200, c.text[:300]
    v = db.pre5_versions.find_one({"family_id": A["family"], "unit_id": A["unit"]}, {"_id": 0}, sort=[("n", -1)])
    looks = [i for sp_ in v["rich"]["heart"]["rooms"] for i in sp_["looks"]]
    assert any(i["key"] == m["key"] for i in looks)
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import design3
    b = asyncio.new_event_loop().run_until_complete(design3.compose(v))
    living = next(p for p in b["pages"] if p["kind"] == "d3_room" and p["title"] == "Living room")
    assert living["look"] == "Warm Teak Home" and m["hero"]["asset_id"] in living["heroes"]


def test_hide_per_flat_and_order(o):
    x = add(o, "Calm Minimal", 5, category="Minimal").json()["added"]
    ids = [c["id"] for c in o.get(P).json()["items"] if c["source"] == "model"]
    r = o.put(f"{P}/order", json={"ids": list(reversed(ids))})
    assert [c["id"] for c in r.json()["items"]][:2] == list(reversed(ids))[:2]
    assert o.post(f"/vv/indesigns/{x['id']}/hide", json={"unit_ids": [B["unit"]]}).status_code == 200
    a = [m["id"] for m in o.get(f"/families/{A['family']}/indesign", params={"unit_id": A["unit"]}).json()["made"]]
    b = [m["id"] for m in o.get(f"/families/{B['family']}/indesign", params={"unit_id": B["unit"]}).json()["made"]]
    assert x["id"] in a and x["id"] not in b and a[0] == x["id"]


def test_archive_restore_undo(o):
    x = add(o, "To archive", 6).json()
    iid = x["added"]["id"]
    r = o.post(f"/vv/indesigns/{iid}/archive", json={"archived": True}).json()
    assert iid in [c["id"] for c in o.get(P).json()["archived"]]
    assert o.post(f"/vv/changes/{r['undo_id']}/undo").status_code == 200
    assert iid in [c["id"] for c in o.get(P).json()["items"]]
    assert o.post(f"/vv/changes/{x['undo_id']}/undo").status_code == 200  # Undo the add → gone
    assert iid not in [c["id"] for c in o.get(P).json()["items"] + o.get(P).json()["archived"]]


def test_limit_20_counting_shared(o):
    tp = f"/vv/shared/tower/{FX['tower']}/indesigns"
    assert add(o, "Tower shared one", 7, path=tp).status_code == 200
    n = o.get(P).json()["count"]
    for i in range(20 - n):
        assert add(o, f"Filler {i}", 20 + i).status_code == 200
    d = o.get(P).json()
    assert d["count"] == 20 and any(c["source"] == "tower" for c in d["items"])
    r = add(o, "One too many", 99)
    assert r.status_code == 409 and r.json()["error"]["code"] == "indesign_limit" and "20 InDesigns is the limit" in r.json()["error"]["message"]
    assert add(o, "Tower too many", 98, path=tp).status_code == 409  # the tower can't push a flat past 20 either
    last = d["items"][-1]["id"] if d["items"][-1]["source"] == "model" else next(c["id"] for c in reversed(d["items"]) if c["source"] == "model")
    o.post(f"/vv/indesigns/{last}/archive", json={"archived": True})
    assert add(o, "Fits again", 97).status_code == 200
    assert o.post(f"/vv/indesigns/{last}/archive", json={"archived": False}).status_code == 409  # restore keeps the limit
    assert len(o.get(f"/families/{A['family']}/indesign", params={"unit_id": A["unit"]}).json()["made"]) <= 20


def test_copy_preview_apply_limit_undo(o):
    db.vv_items.delete_many({"kind": "indesign", "owner_kind": "tower", "owner_id": FX["tower"]})
    homes = o.get(f"/vv/copy/targets/{FX['site']}").json()["homes"]
    assert homes, "the fixture tower needs a flat with no model"
    home = homes[0]["id"]
    body = {"source_kind": "model", "source_id": MID, "targets": [{"kind": "home", "id": home}], "mode": "copy", "conflict": "skip", "links": False, "plans": False,
            "pick": {"spaces": ["__indesign"]}}
    own = [c for c in o.get(P).json()["items"] if c["source"] == "model"]
    row = o.post("/vv/copy/preview", json=body).json()["targets"][0]
    assert row["counts"]["indesigns"] == len(own) and row["limited"] == [] and row["counts"]["patterns"] == 0
    r = o.post("/vv/copy/apply", json=body).json()
    t0 = time.time()
    while (b := o.get(f"/vv/copy/batches/{r['id']}").json())["done"] < b["total"]:
        assert time.time() - t0 < 60
        time.sleep(0.5)
    nm = db.units.find_one({"id": home}, {"_id": 0, "model_id": 1})["model_id"]
    got = o.get(f"/vv/models/{nm}/indesigns").json()["items"]
    src = {c["title"]: c for c in own}
    assert len(got) == len(own) and all(g["asset_id"] == src[g["title"]]["asset_id"] and len(g["rooms"]) == len(src[g["title"]]["rooms"]) for g in got)  # same files
    body2 = {**body, "targets": [{"kind": "model", "id": nm}]}
    again = o.post("/vv/copy/preview", json=body2).json()["targets"][0]
    assert again["counts"]["indesigns"] == 0 and again["counts"]["skip"] == len(own)  # conflict by name → Skip
    side = o.post("/vv/copy/preview", json={**body2, "conflict": "alongside"}).json()["targets"][0]
    assert side["counts"]["indesigns"] == 20 - len(own) and len(side["limited"]) == len(own) - (20 - len(own))  # never past 20: extras listed by name
    assert o.post(f"/vv/copy/batches/{r['id']}/undo").status_code == 200
    assert db.units.find_one({"id": home}, {"_id": 0, "model_id": 1}).get("model_id") is None
