# PAT1: patterns per space (REQ-1660..1677) on a tscheck project (removed after); Object Storage via media.make_asset.
import io
import os
import random
import time
import uuid

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import client_for

load_dotenv("/app/backend/.env")


def jpg(seed, big=False):
    from PIL import Image
    random.seed(seed)
    w, h = (2400, 1800) if big else (64, 48)
    im = Image.frombytes("RGB", (w, h), random.randbytes(w * h * 3)) if big else Image.new("RGB", (w, h), (seed * 7 % 255, seed * 13 % 255, seed * 29 % 255))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92 if big else 85)
    return b.getvalue()


def files(n, start=0, big=False):
    return [("files", (f"p{start + i}.jpg", jpg(start + i + 1, big), "image/jpeg")) for i in range(n)]


@pytest.fixture(scope="module")
def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def ctx(owner, mdb):
    p = owner.post("/vv/projects", json={"name": f"tscheck PAT1 {uuid.uuid4().hex[:6]}"}).json()
    sid = p["project"]["id"]
    aqua = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    owner.post(f"/vv/towers/{aqua}/paste", json={"text": "101\n102\n103\n104"})
    flats = {x["code"]: x["id"] for f in owner.get(f"/vv/towers/{aqua}").json()["floors"] for x in f["flats"]}
    m = owner.post(f"/vv/towers/{aqua}/models", json={"ref_unit_id": flats["101"]}).json()
    m = owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n} for n in m["suggestions"]]}).json()
    owner.post(f"/vv/towers/{aqua}/apply-model", json={"ids": [flats[c] for c in ("102", "103", "104")], "model_id": m["id"]})
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    yield {"sid": sid, "aqua": aqua, "flats": flats, "mid": m["id"], "sp": sp}
    ids = [x["id"] for x in mdb.vv_items.find({"site_id": sid}, {"asset_id": 1, "id": 1})]
    mdb.assets.delete_many({"id": {"$in": [a for x in mdb.vv_items.find({"site_id": sid}, {"asset_id": 1, "replaced_from": 1}) for a in (x["asset_id"], x.get("replaced_from")) if a]},
                            "source": "pat1"})  # replaced pictures too
    for c in ("vv_items", "units", "floors", "towers", "vv1_log", "models"):
        mdb[c].delete_many({"site_id": sid})
    mdb.sites.delete_one({"id": sid, "test_only": True})
    assert ids is not None


def pats(owner, ctx):
    return {s["name"]: s for s in owner.get(f"/vv/models/{ctx['mid']}/patterns").json()["spaces"]}


def test_upload_limit_and_refusals(ctx, owner):  # REQ-1660..1663 (JRN-1240..1242)
    url = f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Living room']}/patterns"
    r = owner.post(url, files=files(4)).json()
    assert r["added"] == 4 and pats(owner, ctx)["Living room"]["count"] == 4
    assert not any(c["missing"].startswith("Living room") for c in owner.get(f"/vv/models/{ctx['mid']}").json()["checklist"])
    r = owner.post(url, files=files(8, 10)).json()
    assert r["added"] == 6 and [x["reason"] for x in r["refused"]] == ["Living room already has 10 patterns"] * 2
    k = f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Kitchen']}/patterns"
    r = owner.post(k, files=[("files", ("photo.heic", b"\x00\x00\x00\x18ftypheic" + b"0" * 64, "image/heic")), ("files", ("notes.txt", b"hello", "text/plain"))]).json()
    assert r["added"] == 0 and [x["reason"] for x in r["refused"]] == ["Save it as JPG", "Not a picture"]


def test_details_default_order_replace_archive(ctx, owner):  # REQ-1664..1668 (JRN-1243..1245)
    k = ctx["sp"]["Kitchen"]
    owner.post(f"/vv/models/{ctx['mid']}/spaces/{k}/patterns", files=files(3, 30))
    it = pats(owner, ctx)["Kitchen"]["items"]
    assert it[0]["first"] and it[0]["default"] and not any(c["default"] for c in it[1:])
    owner.patch(f"/vv/patterns/{it[2]['id']}", json={"title": "L-shaped sofa, TV in front, trophy wall", "notes": "tscheck note"})
    owner.put(f"/vv/models/{ctx['mid']}/spaces/{k}/default", json={"item_id": it[2]["id"]})
    it = pats(owner, ctx)["Kitchen"]["items"]
    assert [c["default"] for c in it] == [False, False, True] and not it[2].get("first") and it[2]["title"].startswith("L-shaped")
    owner.put(f"/vv/models/{ctx['mid']}/spaces/{k}/default", json={"item_id": it[0]["id"]})
    assert [c["default"] for c in pats(owner, ctx)["Kitchen"]["items"]] == [True, False, False]
    owner.put(f"/vv/models/{ctx['mid']}/spaces/{k}/order", json={"ids": [it[2]["id"], it[0]["id"], it[1]["id"]]})
    it2 = pats(owner, ctx)["Kitchen"]["items"]
    assert [c["id"] for c in it2] == [it[2]["id"], it[0]["id"], it[1]["id"]]
    old = it2[1]["asset_id"]
    r = owner.post(f"/vv/patterns/{it2[1]['id']}/replace", files={"file": ("new.jpg", jpg(99), "image/jpeg")})
    after = pats(owner, ctx)["Kitchen"]["items"][1]
    assert r.status_code == 200 and after["asset_id"] != old and after["default"] is True and after["id"] == it2[1]["id"]
    owner.post(f"/vv/patterns/{it2[0]['id']}/archive", json={"archived": True})
    s = pats(owner, ctx)["Kitchen"]
    assert s["count"] == 2 and s["archived"][0]["title"].startswith("L-shaped")
    owner.post(f"/vv/patterns/{it2[0]['id']}/archive", json={"archived": False})
    assert pats(owner, ctx)["Kitchen"]["count"] == 3


def test_confirm_rule_and_needs_attention(ctx, owner):  # REQ-1669..1671 (JRN-1246/1247)
    st = ctx["sp"]["Study"]
    owner.post(f"/vv/models/{ctx['mid']}/spaces/{st}/patterns", files=files(1, 40))
    gaps = [g["text"] for g in owner.get(f"/vv/models/{ctx['mid']}").json()["gaps_list"]]
    assert "Dining: add 3 more patterns" in gaps  # FIX1: the minimum is advice ("Still to add"), not a Confirm blocker
    rows = [c["missing"] for c in owner.get(f"/vv/models/{ctx['mid']}").json()["checklist"] if not c["ok"] and c["key"].startswith("patterns")]
    assert "Study: 1 of min 3 patterns" in rows and not any(x.startswith(("Living room", "Kitchen")) for x in rows)
    for name, s in pats(owner, ctx).items():
        if s["count"] < 3:
            owner.post(f"/vv/models/{ctx['mid']}/spaces/{ctx['sp'][name]}/patterns", files=files(3 - s["count"], 50 + len(name)))
    owner.put(f"/vv/models/{ctx['mid']}/gallery", json={"url": "https://photos.app.goo.gl/tscheckPat1"})
    assert owner.post(f"/vv/models/{ctx['mid']}/confirm").json()["status"] == "confirmed"
    owner.post(f"/vv/patterns/{pats(owner, ctx)['Dining']['items'][0]['id']}/archive", json={"archived": True})
    m = owner.get(f"/vv/models/{ctx['mid']}").json()
    assert m["status"] == "confirmed" and "Dining: add 1 more pattern" in [g["text"] for g in m["gaps_list"]]


def test_shared_hide_pack(ctx, owner):  # REQ-1672..1674 (JRN-1248..1250)
    r = owner.post(f"/vv/shared/tower/{ctx['aqua']}/patterns?space=Dining", files=files(2, 70)).json()
    assert r["added"] == 2
    d = pats(owner, ctx)["Dining"]
    assert d["count"] == 4 and [c["label"] for c in d["items"]][-2:] == ["From tower", "From tower"]
    owner.post(f"/vv/shared/project/{ctx['sid']}/patterns?space=Living room", files=files(1, 80))
    assert pats(owner, ctx)["Living room"]["count"] == 10  # max 10 still enforced
    liv = pats(owner, ctx)["Living room"]["items"][1]["id"]
    owner.post(f"/vv/patterns/{liv}/hide", json={"unit_ids": [ctx["flats"]["103"], ctx["flats"]["104"]]})
    pack = lambda c: {s["name"]: s for s in owner.get(f"/vv/flats/{ctx['flats'][c]}/pack").json()["spaces"]["list"]}  # noqa: E731
    assert liv not in [p["id"] for p in pack("103")["Living room"]["patterns"]] and liv in [p["id"] for p in pack("102")["Living room"]["patterns"]]
    owner.post(f"/vv/patterns/{liv}/hide", json={"unit_ids": [ctx["flats"]["103"], ctx["flats"]["104"]], "hidden": False})
    p = pack("103")
    assert liv in [x["id"] for x in p["Living room"]["patterns"]] and sum(x["default"] for x in p["Kitchen"]["patterns"]) == 1
    assert {x["source"] for x in p["Dining"]["patterns"]} == {"model", "tower"}
    for name, s in pats(owner, ctx).items():  # 8 spaces × 10 patterns
        if s["count"] < 10:
            owner.post(f"/vv/models/{ctx['mid']}/spaces/{ctx['sp'][name]}/patterns", files=files(10 - s["count"], 100 + 10 * len(name)))
    assert all(s["count"] == 10 for s in pats(owner, ctx).values())
    t0 = time.time()
    for _ in range(20):
        owner.get(f"/vv/flats/{ctx['flats']['102']}/pack")
    assert (time.time() - t0) / 20 < 0.3  # Q-1661


def test_upload_speed_10_phone_jpgs(ctx, owner):  # Q-1660 (API part): 10 × ~3–5 MB JPGs
    t = ctx["aqua"]
    fs = files(10, 200, big=True)
    assert all(len(f[1][1]) > 2_500_000 for f in fs)
    t0 = time.time()
    r = owner.post(f"/vv/shared/tower/{t}/patterns?space=Study", files=fs, timeout=120).json()
    assert r["added"] == 10 and time.time() - t0 < 20


def test_undo_bulk_upload_and_roles(ctx, owner):  # REQ-1675 / REQ-1676 (JRN-1251/1252)
    page = owner.get(f"/vv/towers/{ctx['aqua']}").json()
    ch = next(c for c in page["changes"] if c["kind"] == "patterns" and c["text"].startswith("Study: 10"))
    assert ch["can_undo"]
    assert owner.post(f"/vv/changes/{ch['id']}/undo").json()["patterns"] == 10
    shared = owner.get(f"/vv/shared/tower/{ctx['aqua']}/patterns").json()["spaces"]
    assert next(s for s in shared if s["name"] == "Study")["count"] == 0
    for who in ("consultant", "frontdesk"):
        c = client_for(f"{who}@vvinterio.test")
        assert c.get(f"/vv/models/{ctx['mid']}/patterns").json()["can_edit"] is False
        assert c.post(f"/vv/models/{ctx['mid']}/spaces/{ctx['sp']['Study']}/patterns", files=files(1, 300)).status_code == 403
    assert client_for("estimator@vvinterio.test").get(f"/vv/models/{ctx['mid']}/patterns").status_code == 403
