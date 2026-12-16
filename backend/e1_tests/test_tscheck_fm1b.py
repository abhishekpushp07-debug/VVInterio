# FM1b — tour files download, use-as-plan, plans while creating, per-flat override + history, remove
import io
import uuid

import httpx

import pytest
from PIL import Image

OWNER_TOUR, OWNER_LAYOUT, OWNER_PLAN = "ffe76585146a", "34cc6ad467dd", "d9f3d4ec1a1c"
RAO_FAM = "5e1f9f58459d"
TEST_TOWER = "320a8d822b19"


def png(c):
    b = io.BytesIO(); Image.new("RGB", (200, 150), c).save(b, "PNG"); return b.getvalue()


def up(cl, data, name, **scope):
    try:
        return cl.post("/plans", data={"kind": "2d", **scope}, files={"file": (name, data, "image/png")})
    except (httpx.ReadError, httpx.RemoteProtocolError):  # QA1 (c): the preview ingress sometimes resets an upload under the parallel run; try once more
        return cl.post("/plans", data={"kind": "2d", **scope}, files={"file": (name, data, "image/png")})


@pytest.fixture(scope="module")
def tsflat(owner):
    s = uuid.uuid4().hex[:5]
    r = owner.post("/flat-type-library", json={"code": f"TSCHECK{s}", "name": f"tscheck-fm1b-{s}", "bhk": "2 BHK", "carpet_sqft": 700,
                                               "rooms": [{"name": "Bed", "area_type": "bedroom", "L": 11, "W": 10}]})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    f = owner.post(f"/towers/{TEST_TOWER}/flats", json={"layout_id": lid, "floor": "98", "numbers": f"98{__import__('random').randint(10,99)}1"})
    assert f.status_code == 200, f.text
    flats = f.json()["flats"]
    yield {"lid": lid, "unit": flats[0]["id"]}
    for x in flats:
        owner.post(f"/trash/delete/flat/{x['id']}")
    owner.post(f"/trash/delete/flat_type/{lid}")


def tour_files(owner):
    r = owner.get(f"/families/{RAO_FAM}/your-flat")
    assert r.status_code == 200, r.text
    t = [t for t in r.json()["tours"] if (t.get("tour") or {}).get("id") == OWNER_TOUR]
    assert t
    return t[0]["tour"]["files"]


def test_jrn609_tour_file_download(owner, consultant):
    fs = tour_files(owner)
    assert {f["name"] for f in fs} >= {"VV_Interio_Pearl_Plan.pdf", "VV_Interio_Pearl_360_Plan.pdf"}
    f = next(x for x in fs if x["name"] == "VV_Interio_Pearl_Plan.pdf")
    r = consultant.get(f"/fm1/tours/{OWNER_TOUR}/files/{f['id']}")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    assert r.headers["content-disposition"].startswith("attachment")


def test_jrn610_use_as_plan_and_restore(owner, consultant):
    f = next(x for x in tour_files(owner) if x["name"] == "VV_Interio_Pearl_Plan.pdf")
    assert consultant.post(f"/fm1/tours/{OWNER_TOUR}/files/{f['id']}/use-as-plan", json={"layout_id": OWNER_LAYOUT}).status_code == 403
    try:
        r = owner.post(f"/fm1/tours/{OWNER_TOUR}/files/{f['id']}/use-as-plan", json={"layout_id": OWNER_LAYOUT})
        assert r.status_code == 200, r.text
        new = r.json()
        h = {x["id"]: x for x in owner.get("/plans/history", params={"layout_id": OWNER_LAYOUT}).json()["history"]}
        assert h[OWNER_PLAN]["current"] is False and h[new["id"]]["current"] is True
    finally:
        assert owner.post(f"/plans/{OWNER_PLAN}/restore").status_code == 200
    cur = owner.get("/plans", params={"layout_id": OWNER_LAYOUT}).json()["plans"]
    assert [p["id"] for p in cur if p["kind"] == "2d"] == [OWNER_PLAN]


def test_jrn611_plan_on_new_library_type(owner, tsflat):
    r = up(owner, png("blue"), f"tscheck-type-{uuid.uuid4().hex[:6]}.png", layout_id=tsflat["lid"])
    assert r.status_code == 200, r.text
    cur = owner.get("/plans", params={"layout_id": tsflat["lid"]}).json()["plans"]
    assert r.json()["id"] in [p["id"] for p in cur]


def test_jrn612_unit_override_history_restore(owner, consultant, tsflat):
    u = tsflat["unit"]
    a = up(owner, png("red"), f"tscheck-a-{uuid.uuid4().hex[:6]}.png", unit_id=u).json()["id"]
    b = up(owner, png("green"), f"tscheck-b-{uuid.uuid4().hex[:6]}.png", unit_id=u).json()["id"]
    h = {x["id"]: x for x in owner.get("/plans/history", params={"unit_id": u}).json()["history"]}
    assert h[a]["current"] is False and h[b]["current"] is True and h[a]["by"] == "Meera Kapoor" and h[a]["created_at"]
    assert owner.post(f"/plans/{a}/restore").status_code == 200
    cur = owner.get("/plans", params={"unit_id": u}).json()["plans"]
    assert [p["id"] for p in cur if p["kind"] == "2d"] == [a]


def test_jrn613_remove_plan(owner, tsflat):
    u = tsflat["unit"]
    for p in owner.get("/plans", params={"unit_id": u}).json()["plans"]:
        assert owner.delete(f"/plans/{p['id']}").status_code == 200
    assert owner.get("/plans", params={"unit_id": u}).json()["plans"] == []
    row = [x for x in owner.get("/plans/history", params={"unit_id": u}).json()["history"] if x.get("deleted_by")]
    assert row and row[0]["deleted_at"]
