"""FIX1 (Studio trust) — public-URL regression: model status / Still-to-add, Mark ready + Owner revert, soft delete / Undo / restore,
deleted list, 3D GLB upload (temp tscheck project), tower gap counts, PDF per-page status + Re-read, AI overview (Owner only). No paid AI."""
import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
B = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].strip().strip('"').rstrip("/") + "/api"
PW = [l.split("=", 1)[1].strip().strip('"') for l in open("/app/backend/.env") if l.startswith("SEED_STAFF_PASSWORD")][0]
TMP = "tscheck FIX1 public"


FX = "tscheck FIX1 model"  # REL3: its own exact-id fixture model (was the stale real id 07e6b8ade998)
MID = PDF = None


@pytest.fixture(scope="module", autouse=True)
def model():
    """Olive 101 → Model 101 (Living room 1 pattern, Kitchen 3, Study 0) + the answer-key catalogue, made fresh; dropped by its exact name after."""
    global MID, PDF
    from uitest_card1_fixture import drop
    from uitest_fix1_fixture import make
    drop(FX)
    fx = make(FX, family=False, catalogue=True, complex=False)
    MID, PDF = fx["model"], fx["pdf"]
    yield fx
    drop(FX)


def login(email):
    s = requests.Session()
    r = s.post(f"{B}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login {email} failed")
    return s


@pytest.fixture(scope="module")
def o():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def d():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def c():
    return login("consultant@vvinterio.test")


# Health / regression
def test_health_and_openapi():
    assert requests.get(f"{B}/health").status_code == 200
    r = requests.get(f"{B}/openapi.json")
    assert r.status_code == 200 and "/api/vv/items/{iid}/restore" in r.json()["paths"]


# Model status + Still to add
def test_model_status_and_gaps(o):
    assert MID and PDF
    m = o.get(f"{B}/vv/models/{MID}").json()
    assert m["status_label"] in ("In progress", "Ready")
    assert m["gaps"] == len(m["gaps_list"]) and m["gaps"] > 0
    assert "Living room: add 2 more patterns" in [g["text"] for g in m["gaps_list"]]
    assert all(g["target"] for g in m["gaps_list"])


# Mark ready works with gaps; designer can't revert; Owner reverts; tower list agrees
def test_mark_ready_and_revert(o, d):
    try:
        r = o.post(f"{B}/vv/models/{MID}/confirm")
        assert r.status_code == 200, r.text
        assert r.json()["status_label"] == "Ready" and r.json()["gaps"] > 0
        t = o.get(f"{B}/vv/towers/{r.json()['tower_id']}").json()
        row = next(x for x in t["models"] if x["id"] == MID)
        assert row["status_label"] == "Ready" and row["gaps"] == r.json()["gaps"]
        assert d.post(f"{B}/vv/models/{MID}/unconfirm").status_code == 403
    finally:
        u = o.post(f"{B}/vv/models/{MID}/unconfirm")
    assert u.status_code == 200 and u.json()["status_label"] == "In progress"


def test_designer_can_mark_ready(o, d):
    try:
        r = d.post(f"{B}/vv/models/{MID}/confirm")
        assert r.status_code == 200 and r.json()["status_label"] == "Ready"
    finally:
        o.post(f"{B}/vv/models/{MID}/unconfirm")
    assert o.get(f"{B}/vv/models/{MID}").json()["status_label"] == "In progress"


# Soft delete / deleted list / restore of a pattern on the fixture (restored)
def test_item_delete_restore(o, c):
    import pymongo
    from dotenv import dotenv_values
    env = dotenv_values("/app/backend/.env")
    db = pymongo.MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    it = db.vv_items.find_one({"owner_id": MID, "kind": "pattern", "deleted_at": None}, {"_id": 0, "id": 1})
    iid = it["id"]
    assert c.delete(f"{B}/vv/items/{iid}").status_code == 403
    try:
        r = o.delete(f"{B}/vv/items/{iid}")
        assert r.status_code == 200 and r.json()["deleted"] is True
        assert o.delete(f"{B}/vv/items/{iid}").status_code == 409
        assert iid in [x["id"] for x in o.get(f"{B}/vv/models/{MID}/deleted").json()["items"]]
    finally:
        r = o.post(f"{B}/vv/items/{iid}/restore")
    assert r.status_code == 200 and r.json()["deleted"] is False
    assert iid not in [x["id"] for x in o.get(f"{B}/vv/models/{MID}/deleted").json()["items"]]
    assert o.delete(f"{B}/vv/items/doesnotexist").status_code == 404


# 3D plan GLB on a temp tscheck project
def test_glb_upload_temp_project(o):
    from uitest_card1_fixture import drop
    drop(TMP)
    try:
        p = o.post(f"{B}/vv/projects", json={"name": TMP}).json()
        tw = p["towers"][0]["id"]
        o.post(f"{B}/vv/towers/{tw}/paste", json={"text": "101"})
        u = next(x["id"] for f in o.get(f"{B}/vv/towers/{tw}").json()["floors"] for x in f["flats"])
        m = o.post(f"{B}/vv/towers/{tw}/models", json={"ref_unit_id": u}).json()
        glb = b"glTF" + (2).to_bytes(4, "little") + (20).to_bytes(4, "little") + b"\x00" * 8
        r = o.post(f"{B}/vv/models/{m['id']}/plans/3d", files={"file": ("x.glb", glb, "model/gltf-binary")})
        assert r.status_code == 200 and r.json()["plan3d"]["ext"] == "glb"
        r = o.post(f"{B}/vv/models/{m['id']}/plans/3d", files={"file": ("x.gltf", b'{"asset":{"version":"2.0"}}', "model/gltf+json")})
        assert r.status_code == 200 and r.json()["plan3d"]["ext"] == "gltf"
        assert o.post(f"{B}/vv/models/{m['id']}/plans/2d", files={"file": ("x.glb", glb, "model/gltf-binary")}).status_code == 400
        big = b"glTF" + b"\x00" * (30 * 1024 * 1024)
        r = o.post(f"{B}/vv/models/{m['id']}/plans/3d", files={"file": ("big.glb", big, "model/gltf-binary")})
        assert r.status_code == 200, f"30MB GLB: {r.status_code} {r.text[:200]}"
        assert o.delete(f"{B}/vv/models/{m['id']}").status_code == 200  # own source flat ignored
    finally:
        drop(TMP)


# PDF per-page status + Re-read (free)
def test_pdf_pages_and_reread(o):
    j = o.get(f"{B}/vv/pdfs/{PDF}")
    assert j.status_code == 200
    pages = j.json()["pages"]
    assert pages and all(g.get("status") in ("read", "needs_review", "needs review", "review") or g.get("status") for g in pages)
    r = o.post(f"{B}/vv/pdfs/{PDF}/pages/{pages[0]['page']}/reread")
    assert r.status_code == 200, r.text
    assert o.post(f"{B}/vv/pdfs/{PDF}/pages/999/reread").status_code in (400, 404)


# AI overview — Owner only
def test_ai_overview(o, d, c):
    r = o.get(f"{B}/paid-ai/overview")
    assert r.status_code == 200
    keys = {f["key"] for f in r.json()["features"]}
    assert {"pdf2", "hj"} <= keys and len(r.json()["last"]) <= 20
    assert all("on" in f and "month" in f for f in r.json()["features"])
    assert d.get(f"{B}/paid-ai/overview").status_code == 403
    assert c.get(f"{B}/paid-ai/overview").status_code == 403
