"""MAS1: flat-type library, reuse, edit warning, duplicate, delete safety + undo/restore, roles."""
import random
import time

OWNER3 = "34cc6ad467dd"
SID2 = "d119cef38f72"
TOWER_B = "40e77bd3a924"
ROOMS = [{"name": "Living", "area_type": "living", "L": 16, "W": 12}, {"name": "Foyer", "area_type": "foyer", "L": 7, "W": 5}]


def test_library_search_and_usage(owner):
    for q in ("OWNER-3BHK", "Owner 3BHK", "3 BHK", "716"):
        t0 = time.time()
        r = owner.get("/flat-type-library", params={"q": q})
        assert r.status_code == 200 and time.time() - t0 < 1.5, (q, r.status_code)
        assert any(t["id"] == OWNER3 for t in r.json()["flat_types"]), q
    x = next(t for t in owner.get("/flat-type-library", params={"q": "OWNER-3BHK"}).json()["flat_types"] if t["id"] == OWNER3)
    assert x["first_used_in"] and x["usage"]["flats"] >= 6 and x["usage"]["projects"] >= 2


def test_create_without_project_dup_edit_delete_restore(owner, consultant, suffix):
    code = f"TSCHECK-{suffix}".upper()
    r = owner.post("/flat-type-library", json={"code": code, "name": f"tscheck-mas1-{suffix}", "bhk": "2 BHK", "carpet_sqft": 650, "rooms": ROOMS})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    assert consultant.post("/flat-type-library", json={"code": code + "C", "name": "tscheck-x", "bhk": "2 BHK", "carpet_sqft": 650, "rooms": ROOMS}).status_code == 403
    d = owner.post(f"/flat-type-library/{lid}/duplicate", json={"code": code + "D", "name": f"tscheck-mas1-dup-{suffix}"})
    assert d.status_code == 200, d.text
    dj = d.json()
    assert dj["duplicated_from"] == lid and len(dj["rooms"]) == 2 and dj["usage"]["flats"] == 0
    det = owner.get(f"/flat-type-library/{lid}").json()
    e = owner.patch(f"/flat-type-library/{lid}/rooms", json={"sizes": [{"room_id": det["rooms"][0]["id"], "L": 18, "W": 12}], "confirm": True})
    assert e.status_code == 200 and e.json()["rev"] == det["rev"] + 1, e.text
    assert consultant.post(f"/trash/delete/flat_type/{dj['id']}").status_code == 403
    t = owner.post(f"/trash/delete/flat_type/{dj['id']}")
    assert t.status_code == 200, t.text
    assert owner.get(f"/flat-type-library/{dj['id']}").status_code == 404
    assert any(i["id"] == t.json()["trash_id"] for i in owner.get("/trash").json()["items"])
    assert owner.post(f"/trash/restore/{t.json()['trash_id']}").status_code == 200
    assert owner.get(f"/flat-type-library/{dj['id']}").status_code == 200
    for x in (dj["id"], lid):
        owner.post(f"/trash/delete/flat_type/{x}")


def test_reuse_add_flats_and_warn_and_refuse(owner):
    before = owner.get(f"/flat-type-library/{OWNER3}").json()["usage"]["flats"]
    fl = str(random.randint(60, 99))
    r = owner.post(f"/towers/{TOWER_B}/flats", json={"layout_id": OWNER3, "floor": fl, "numbers": f"{fl}01-{fl}02", "mirrored": [f"{fl}02"]})
    assert r.status_code == 200, r.text
    flats = r.json()["flats"]
    assert r.json()["usage"]["flats"] == before + 2 and any(f["mirrored"] for f in flats)
    w = owner.patch(f"/flat-type-library/{OWNER3}/rooms", json={"sizes": [{"room_id": owner.get(f"/flat-type-library/{OWNER3}").json()["rooms"][0]["id"], "L": 20, "W": 12}]}).json()
    assert w["confirm_needed"] and w["warning"].startswith("This changes") and "projects" in w["warning"]
    ref = owner.post(f"/trash/delete/flat_type/{OWNER3}")
    assert ref.status_code == 409 and "Used by" in ref.json()["error"]["message"]
    for f in flats:
        assert owner.post(f"/trash/delete/flat/{f['id']}").status_code == 200
    floors = [x for x in owner.get(f"/towers/{TOWER_B}/floors").json()["floors"] if x["label"] == fl]
    for x in floors:
        owner.post(f"/trash/delete/floor/{x['id']}")
