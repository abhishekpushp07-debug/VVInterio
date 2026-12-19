# MOD1: model flats + spaces (REQ-1630..1648) on a tscheck test project (removed after); never the real Veena Vatika.
import io
import os
import time
import uuid

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import client_for

load_dotenv("/app/backend/.env")


@pytest.fixture(scope="module")
def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def ctx(owner, mdb):
    p = owner.post("/vv/projects", json={"name": f"tscheck MOD1 {uuid.uuid4().hex[:6]}"}).json()
    sid = p["project"]["id"]
    aqua = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    marine = next(t["id"] for t in p["towers"] if t["name"] == "Marine")
    owner.post(f"/vv/towers/{aqua}/paste", json={"text": "\n".join(str(c) for c in range(101, 113))})
    flats = {x["code"]: x["id"] for f in owner.get(f"/vv/towers/{aqua}").json()["floors"] for x in f["flats"]}
    yield {"sid": sid, "aqua": aqua, "marine": marine, "flats": flats}
    tids = [t["id"] for t in p["towers"]]
    mids = [m["id"] for m in mdb.models.find({"site_id": sid}, {"id": 1})]
    unit_ids = [u["id"] for u in mdb.units.find({"site_id": sid}, {"id": 1})]
    for ln in mdb.tour_links.find({"target_id": {"$in": tids + mids + unit_ids + [sid]}, "vv1": True}):
        mdb.tours.delete_one({"id": ln["tour_id"], "vv1": True})
    mdb.tour_links.delete_many({"target_id": {"$in": tids + mids + unit_ids + [sid]}, "vv1": True})
    mdb.assets.delete_many({"source": "mod1", "source_key": {"$regex": f"^mod1/({'|'.join(mids) or 'x'})/"}})
    for c in ("units", "floors", "towers", "vv1_log", "models"):
        mdb[c].delete_many({"site_id": sid})
    mdb.sites.delete_one({"id": sid, "test_only": True})


def counts(mdb):
    return {c: mdb[c].count_documents({}) for c in ("assets", "plan_files", "tours", "tour_links", "spec_items", "films", "film_links", "models", "units", "projects")}


def png():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (400, 300), (200, 180, 160)).save(b, "PNG")
    return b.getvalue()


def pdf():
    import pymupdf
    d = pymupdf.open()
    d.new_page().insert_text((72, 72), "tscheck 3D plan")
    return d.tobytes()


def test_create_spaces_sizes(ctx, owner):  # REQ-1630..1635 (JRN-1220..1222)
    m = owner.post(f"/vv/towers/{ctx['aqua']}/models", json={"ref_unit_id": ctx["flats"]["101"]}).json()
    assert m["name"] == "Model 101" and m["status"] == "draft" and m["used"] == ["101"]
    assert m["suggestions"] == ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Guest/Child room", "Study", "Balconies"]
    sp = [{"name": n} for n in m["suggestions"]] + [{"name": "Pooja"}]
    m = owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": sp}).json()
    assert len(m["spaces"]) == 9
    s = [dict(x) for x in m["spaces"]]
    s[7]["name"] = "Balcony"
    s[2], s[6] = s[6], s[2]  # Study above Kitchen
    s = [x for x in s if x["name"] != "Pooja"]
    s[0].update(size_l=18, size_w=12, unit="ft")
    m = owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": s}).json()
    m = owner.get(f"/vv/models/{m['id']}").json()
    assert [x["name"] for x in m["spaces"]] == ["Living room", "Dining", "Study", "Master bedroom", "Bedroom 2", "Guest/Child room", "Kitchen", "Balcony"]
    assert (m["spaces"][0]["size_l"], m["spaces"][0]["size_w"], m["spaces"][0]["unit"]) == (18, 12, "ft")
    assert owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "A"}, {"name": "a"}]}).status_code == 400
    ctx["m101"] = m["id"]


def test_walk_gallery_plans_checklist(ctx, owner):  # REQ-1636 / REQ-1637 (JRN-1223)
    mid = ctx["m101"]
    m = owner.put(f"/vv/models/{mid}/walkthrough", json={"url": "https://not-a-real-host.invalid/tour/?room=1", "default_mode": "auto_walk"}).json()
    w = m["walkthrough"]
    assert w["auto_walk"].endswith("/tour/?view=walk&auto=1") and w["gallery"].endswith("/tour/?view=gallery") and w["default_mode"] == "auto_walk"
    assert w["ok"] is False and w["message"] == "Couldn't open this link — check it"
    owner.put(f"/vv/models/{mid}/gallery", json={"url": "https://not-a-real-host.invalid/gallery"})
    r = owner.post(f"/vv/models/{mid}/plans/2d", files={"file": ("plan.png", png(), "image/png")})
    assert r.status_code == 200 and r.json()["plan2d"]["asset_id"]
    r = owner.post(f"/vv/models/{mid}/plans/3d", files={"file": ("plan3d.pdf", pdf(), "application/pdf")})
    m = r.json()
    assert r.status_code == 200 and m["plan3d"]["ext"] == "pdf" and m["plan3d"]["asset_id"]
    assert owner.get(f"/media/{m['plan3d']['asset_id']}/thumb").status_code == 200
    f = owner.get(f"/vv/models/{mid}/plans/3d/file")
    assert f.status_code == 200 and f.content[:4] == b"%PDF"
    assert owner.post(f"/vv/models/{mid}/plans/2d", files={"file": ("x.exe", b"MZ", "application/octet-stream")}).status_code == 400
    assert all(c["ok"] for c in m["checklist"] if not c["key"].startswith("patterns"))  # PAT1 rows are tested in test_tscheck_pat1


def test_confirm_needs_a_space(ctx, owner):  # REQ-1638 (JRN-1224); FIX1: Mark ready = a space + a walkthrough or gallery, the rest is advice
    m = owner.post(f"/vv/towers/{ctx['aqua']}/models", json={"ref_unit_id": ctx["flats"]["108"]}).json()
    assert [c["missing"] for c in m["checklist"] if not c["ok"]][:3] == ["Add at least one space first", "Add a walkthrough or a gallery link first", "No walkthrough yet"]
    r = owner.post(f"/vv/models/{m['id']}/confirm")
    assert r.status_code == 409 and r.json()["error"]["message"] == "Add at least one space first"
    owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room"}]})
    r = owner.post(f"/vv/models/{m['id']}/confirm")
    assert r.status_code == 409 and r.json()["error"]["message"] == "Add a walkthrough or a gallery link first"
    gaps = owner.get(f"/vv/models/{m['id']}").json()["gaps_list"]
    assert "Living room: add 3 more patterns" in [g["text"] for g in gaps]  # PAT1 minimum is advice now
    mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    mdb.models.update_one({"id": m["id"]}, {"$set": {"status": "confirmed"}})
    ctx["m108"] = m["id"]


def test_apply_used_by_pack_light(ctx, owner, mdb):  # REQ-1639..1643 (JRN-1225..1229)
    page = owner.get(f"/vv/towers/{ctx['aqua']}").json()
    assert [m["name"] for m in page["models"]] == ["Model 101", "Model 108"]
    f = ctx["flats"]
    before = counts(mdb)
    r = owner.post(f"/vv/towers/{ctx['aqua']}/apply-model", json={"ids": [f[c] for c in ("102", "103", "104", "105", "106")], "model_id": ctx["m101"]})
    assert r.json()["updated"] == 5
    owner.post(f"/vv/towers/{ctx['aqua']}/apply-model", json={"ids": [f[c] for c in ("109", "110", "111", "112")], "model_id": ctx["m108"]})
    assert counts(mdb) == before  # Q-1631: no files, items or links created by applying
    assert owner.get(f"/vv/models/{ctx['m101']}").json()["used"] == ["101", "102", "103", "104", "105", "106"]
    assert len(owner.get(f"/vv/models/{ctx['m108']}").json()["used"]) == 5
    p = owner.get(f"/vv/flats/{f['104']}/pack").json()
    assert p["model"]["name"] == "Model 101" and p["walkthrough"]["source"] == "model" and p["gallery"]["source"] == "model"
    assert p["plans"]["2d"]["source"] == "model" and p["plans"]["3d"]["source"] == "model" and p["spaces"]["source"] == "model" and len(p["spaces"]["list"]) == 8
    m = owner.get(f"/vv/models/{ctx['m101']}").json()
    sp = [dict(x, name="Study / Office") if x["name"] == "Study" else x for x in m["spaces"]]
    owner.put(f"/vv/models/{ctx['m101']}/spaces", json={"spaces": sp})
    owner.put(f"/vv/models/{ctx['m101']}/walkthrough", json={"url": "https://not-a-real-host.invalid/tour2/", "default_mode": "gallery"})
    p = owner.get(f"/vv/flats/{f['104']}/pack").json()
    assert "Study / Office" in [s["name"] for s in p["spaces"]["list"]] and p["walkthrough"]["url"] == "https://not-a-real-host.invalid/tour2/"
    assert p["walkthrough"]["open"].endswith("?view=gallery")
    owner.put(f"/vv/flats/{f['105']}/own", json={"walkthrough_url": "https://not-a-real-host.invalid/own105/"})
    assert owner.get(f"/vv/flats/{f['105']}/pack").json()["walkthrough"]["source"] == "flat"
    assert owner.get(f"/vv/flats/{f['104']}/pack").json()["walkthrough"]["source"] == "model"
    t0 = time.time()
    for _ in range(20):
        owner.get(f"/vv/flats/{f['104']}/pack")
    assert (time.time() - t0) / 20 < 0.3  # Q-1632
    import asyncio
    import fm1
    tours = asyncio.new_event_loop().run_until_complete(fm1.tours_for_unit(f["104"]))
    assert tours and tours[0]["via"] == "model"  # Present picks up the model's walkthrough through the existing resolver


def test_delete_archive_undo(ctx, owner, mdb):  # REQ-1644..1646 (JRN-1230/1231)
    r = owner.delete(f"/vv/models/{ctx['m108']}")
    assert r.status_code == 409 and r.json()["error"]["message"] == "Used by 4 flats — remove it from them first"  # FIX1: its own source flat (108) no longer counts
    assert owner.post(f"/vv/models/{ctx['m108']}/archive", json={"archived": True}).json()["archived"] is True
    page = owner.get(f"/vv/towers/{ctx['aqua']}").json()
    assert next(m for m in page["models"] if m["id"] == ctx["m108"])["archived"] is True
    assert {x["model_id"] for fl in page["floors"] for x in fl["flats"] if x["code"] in ("109", "110", "111", "112")} == {ctx["m108"]}
    assert owner.post(f"/vv/towers/{ctx['aqua']}/apply-model", json={"ids": [ctx["flats"]["107"]], "model_id": ctx["m108"]}).status_code == 400
    ch = next(c for c in page["changes"] if c["kind"] == "apply" and "Model 101" in c["text"])
    assert ch["can_undo"]
    assert owner.post(f"/vv/changes/{ch['id']}/undo").json()["back"] == 5
    assert owner.get(f"/vv/models/{ctx['m101']}").json()["used"] == ["101"]
    kinds = {c["kind"] for c in owner.get(f"/vv/projects/{ctx['sid']}/changes").json()["changes"]}
    assert {"model", "apply", "undo"} <= kinds
    spare = owner.post(f"/vv/towers/{ctx['aqua']}/models", json={"ref_unit_id": ctx["flats"]["107"]}).json()
    owner.post(f"/vv/towers/{ctx['aqua']}/apply-model", json={"ids": [ctx["flats"]["107"]], "model_id": None})
    assert owner.delete(f"/vv/models/{spare['id']}").status_code == 200


def test_view_only_roles(ctx):  # REQ-1647 (JRN-1232)
    for who in ("consultant", "frontdesk"):
        c = client_for(f"{who}@vvinterio.test")
        assert c.get(f"/vv/models/{ctx['m101']}").json()["can_edit"] is False
        assert c.put(f"/vv/models/{ctx['m101']}/spaces", json={"spaces": []}).status_code == 403
        assert c.post(f"/vv/towers/{ctx['aqua']}/apply-model", json={"ids": [ctx["flats"]["102"]], "model_id": ctx["m101"]}).status_code == 403
        assert c.get(f"/vv/flats/{ctx['flats']['104']}/pack").status_code == 200
    assert client_for("estimator@vvinterio.test").get(f"/vv/models/{ctx['m101']}").status_code == 403


def test_apply_144_speed(ctx, owner, mdb):  # Q-1630 / Q-1631 (JRN-1233)
    t = ctx["marine"]
    owner.post(f"/vv/towers/{t}/paste", json={"text": "\n".join(f"{f}{n:02d}" for f in range(1, 25) for n in range(1, 7))})
    ids = [x["id"] for fl in owner.get(f"/vv/towers/{t}").json()["floors"] for x in fl["flats"]]
    m = owner.post(f"/vv/towers/{t}/models", json={"ref_unit_id": ids[0]}).json()
    before = counts(mdb)
    t0 = time.time()
    r = owner.post(f"/vv/towers/{t}/apply-model", json={"ids": ids, "model_id": m["id"]})
    page = owner.get(f"/vv/towers/{t}").json()
    assert r.json()["updated"] == 144 and time.time() - t0 < 3
    assert all(x["model_id"] == m["id"] for fl in page["floors"] for x in fl["flats"])
    assert counts(mdb) == before


def test_paste_undo_and_remove_keep_model_flats(ctx, owner):  # iteration_94: flats on a model / a model's reference flat are in use
    t = ctx["marine"]
    page = owner.get(f"/vv/towers/{t}").json()
    ch = next(c for c in page["changes"] if c["kind"] == "paste")
    some = next(x for fl in page["floors"] for x in fl["flats"])
    r = owner.delete(f"/vv/flats/{some['id']}")
    assert r.status_code == 409 and r.json()["error"]["message"].startswith("Used by Model ")
    owner.post(f"/vv/towers/{t}/apply-model", json={"ids": [x["id"] for fl in page["floors"] for x in fl["flats"]][1:10], "model_id": None})
    u = owner.post(f"/vv/changes/{ch['id']}/undo").json()
    assert u["kept"] == 135 and u["removed"] == 9  # the reference flat + 134 flats on the model stay
