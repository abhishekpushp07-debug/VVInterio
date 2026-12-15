"""MAS1 T1 regression: library search, create/duplicate/edit (on own test types), add flats from master, floors, delete=archive/refuse/restore edge cases, roles."""
import os

import pytest
import requests
from dotenv import dotenv_values

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER3 = "34cc6ad467dd"
SID2 = "d119cef38f72"
TRASH = []  # trash ids we created (left archived = cleaned up)


def H(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def O():
    return H("owner@vvinterio.test")


@pytest.fixture(scope="module")
def tower(O):
    return requests.get(f"{BASE}/masters/projects/{SID2}/towers", headers=O).json()["towers"][0]


@pytest.fixture(scope="module")
def libtype(O):
    """A fresh library type (no project) used for all mutating tests; archived at the end."""
    body = {"code": "TSCHK-MAS1", "name": "tscheck-mas1-type", "bhk": "2 BHK", "carpet_sqft": 900,
            "rooms": [{"name": "Living", "area_type": "living", "L": 16, "W": 12}, {"name": "", "area_type": "foyer", "L": 7, "W": 5}]}
    r = requests.post(f"{BASE}/flat-type-library", headers=O, json=body)
    if r.status_code == 409:  # leftover from an earlier run
        r = requests.get(f"{BASE}/flat-type-library/" + requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": "TSCHK-MAS1"}).json()["flat_types"][0]["id"], headers=O)
    assert r.status_code == 200, r.text
    d = r.json()
    yield d
    t = requests.post(f"{BASE}/trash/delete/flat_type/{d['id']}", headers=O)
    print("cleanup type", t.status_code, t.text[:200])


# --- library search ---
def test_library_search_variants(O):
    for q in ("OWNER-3BHK", "owner plan dec 14", "3bhk"):
        d = requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": q}).json()
        assert any(t["id"] == OWNER3 for t in d["flat_types"]), q
    x = next(t for t in requests.get(f"{BASE}/flat-type-library", headers=O).json()["flat_types"] if t["id"] == OWNER3)
    assert x["first_used_in"] == "VV Proof — Owner plan Dec 14" and x["usage"]["projects"] == 2
    area = str(x["carpet_sqft"])
    assert any(t["id"] == OWNER3 for t in requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": area}).json()["flat_types"])
    b = requests.get(f"{BASE}/flat-type-library", headers=O, params={"bhk": x["bhk"]}).json()
    assert all(t["bhk"] == x["bhk"] for t in b["flat_types"]) and b["count"] == len(b["flat_types"])


def test_library_detail_usage(O):
    d = requests.get(f"{BASE}/flat-type-library/{OWNER3}", headers=O).json()
    assert d["usage"]["projects"] == 2 and sum(u["count"] for u in d["usage"]["list"]) == d["usage"]["flats"]
    assert any(u["project_id"] == SID2 and "B-503" in u["flats"] for u in d["usage"]["list"])
    assert requests.get(f"{BASE}/flat-type-library/nope", headers=O).status_code == 404


# --- create / duplicate / edit ---
def test_create_validation(O):
    assert requests.post(f"{BASE}/flat-type-library", headers=O, json={"code": "", "name": "x", "bhk": "2 BHK", "carpet_sqft": 900, "rooms": []}).status_code == 400
    r = requests.post(f"{BASE}/flat-type-library", headers=O, json={"code": "TSCHK-BAD", "name": "tscheck-mas1-bad", "bhk": "2 BHK", "carpet_sqft": 900,
                                                                 "rooms": [{"name": "x", "area_type": "nope", "L": 10, "W": 10}]})
    assert r.status_code == 400


def test_created_type_is_library(O, libtype):
    assert libtype["first_used_in"] == "Flat-type library" and libtype["usage"]["flats"] == 0 and len(libtype["rooms"]) == 2
    assert requests.post(f"{BASE}/flat-type-library", headers=O, json={"code": "TSCHK-MAS1", "name": "tscheck-mas1-type", "bhk": "2 BHK", "carpet_sqft": 900,
                                                                     "rooms": [{"name": "L", "area_type": "living", "L": 16, "W": 12}]}).status_code == 409


def test_duplicate_copy_and_conflict(O, libtype):
    r = requests.post(f"{BASE}/flat-type-library/{libtype['id']}/duplicate", headers=O, json={"code": "TSCHK-MAS1-D", "name": "tscheck-mas1-dup"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["duplicated_from"] == libtype["id"] and d["usage"]["flats"] == 0 and d["rev"] == 1
    assert [(x["name"], x["L"], x["W"]) for x in d["rooms"]] == [(x["name"], x["L"], x["W"]) for x in libtype["rooms"]]
    assert requests.post(f"{BASE}/flat-type-library/{libtype['id']}/duplicate", headers=O, json={"code": "TSCHK-MAS1-D", "name": "x"}).status_code == 409
    assert requests.post(f"{BASE}/flat-type-library/{libtype['id']}/duplicate", headers=O, json={"code": " ", "name": "x"}).status_code == 400
    t = requests.post(f"{BASE}/trash/delete/flat_type/{d['id']}", headers=O)
    assert t.status_code == 200


def test_duplicate_owner3_keeps_original(O):
    before = requests.get(f"{BASE}/flat-type-library/{OWNER3}", headers=O).json()
    r = requests.post(f"{BASE}/flat-type-library/{OWNER3}/duplicate", headers=O, json={"code": "TSCHK-O3", "name": "tscheck-mas1-o3copy"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["plan2d"] and before["plan2d"] and d["plan2d"]["asset_id"] == before["plan2d"]["asset_id"]
    after = requests.get(f"{BASE}/flat-type-library/{OWNER3}", headers=O).json()
    assert after["rev"] == before["rev"] and after["rooms"] == before["rooms"] and after["usage"] == before["usage"]
    print("dup first_used_in:", d["first_used_in"])
    assert requests.post(f"{BASE}/trash/delete/flat_type/{d['id']}", headers=O).status_code == 200


def test_edit_validation_and_confirm(O, libtype):
    rid = libtype["rooms"][0]["id"]
    w = requests.patch(f"{BASE}/flat-type-library/{libtype['id']}/rooms", headers=O, json={"sizes": [{"room_id": rid, "L": 18, "W": 12}]}).json()
    assert w["confirm_needed"]
    assert requests.patch(f"{BASE}/flat-type-library/{libtype['id']}/rooms", headers=O, json={"sizes": [{"room_id": rid, "L": 99, "W": 12}], "confirm": True}).status_code == 400
    assert requests.patch(f"{BASE}/flat-type-library/{libtype['id']}/rooms", headers=O, json={"sizes": [{"room_id": "zz", "L": 10, "W": 12}], "confirm": True}).status_code == 400
    C = H("consultant@vvinterio.test")
    assert requests.patch(f"{BASE}/flat-type-library/{libtype['id']}/rooms", headers=C, json={"sizes": [{"room_id": rid, "L": 18, "W": 12}], "confirm": True}).status_code == 403


# --- add flats from master + pinned revision + floors ---
def test_add_flats_edit_pin_and_delete_chain(O, libtype, tower):
    tid = tower["id"]
    bad = requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": libtype["id"], "floor": "9", "numbers": "905-903"})
    assert bad.status_code == 400
    assert requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": libtype["id"], "floor": "", "numbers": "901"}).status_code == 400
    assert requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": "nope", "floor": "9", "numbers": "901"}).status_code == 404
    r = requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": libtype["id"], "floor": "9", "numbers": "901-902", "mirrored": ["902"]})
    assert r.status_code == 200, r.text
    fl = {f["label"]: f for f in r.json()["flats"]}
    assert set(fl) == {"B-901", "B-902"} and fl["B-902"]["mirrored"] and not fl["B-901"]["mirrored"]
    floors = requests.get(f"{BASE}/towers/{tid}/floors", headers=O).json()["floors"]
    f9 = next(f for f in floors if f["label"] == "9")
    assert f9["flats"] == 2
    # edit warning counts our 2 flats in 1 project; confirm → rev+1, flats stay pinned
    rid = libtype["rooms"][0]["id"]
    w = requests.patch(f"{BASE}/flat-type-library/{libtype['id']}/rooms", headers=O, json={"sizes": [{"room_id": rid, "L": 17, "W": 12}]}).json()
    assert w["warning"] == "This changes 2 flats in 1 project", w
    c = requests.patch(f"{BASE}/flat-type-library/{libtype['id']}/rooms", headers=O, json={"sizes": [{"room_id": rid, "L": 17, "W": 12}], "confirm": True}).json()
    cur = requests.get(f"{BASE}/flat-type-library/{libtype['id']}", headers=O).json()
    assert c["rev"] == cur["rev"] and cur["rooms"][0]["L"] == 17
    flats = {f["label"]: f for f in requests.get(f"{BASE}/masters/projects/{SID2}/flats", headers=O).json()["flats"]}
    assert flats["B-901"].get("layout_rev") in (None, c["rev"] - 1), flats["B-901"]
    # in-use refusals
    t = requests.post(f"{BASE}/trash/delete/flat_type/{libtype['id']}", headers=O)
    assert t.status_code == 409 and "Used by 2 flats in 1 project" in t.json()["error"]["message"]
    assert requests.post(f"{BASE}/trash/delete/floor/{f9['id']}", headers=O).status_code == 409
    assert requests.post(f"{BASE}/trash/delete/tower/{tid}", headers=O).status_code == 409
    # floor rename + conflict
    assert requests.patch(f"{BASE}/floors/{f9['id']}", headers=O, json={"label": "5"}).status_code == 409
    assert requests.patch(f"{BASE}/floors/{f9['id']}", headers=O, json={"label": "9a"}).json()["label"] == "9A"
    requests.patch(f"{BASE}/floors/{f9['id']}", headers=O, json={"label": "9"})
    # delete flats → undo one → delete again
    ids = {f["label"]: f["id"] for f in r.json()["flats"]}
    d1 = requests.post(f"{BASE}/trash/delete/flat/{ids['B-901']}", headers=O).json()
    assert requests.post(f"{BASE}/trash/restore/{d1['trash_id']}", headers=O).status_code == 200
    assert requests.post(f"{BASE}/trash/restore/{d1['trash_id']}", headers=O).status_code == 404
    for lab in ("B-901", "B-902"):
        assert requests.post(f"{BASE}/trash/delete/flat/{ids[lab]}", headers=O).status_code == 200
    df = requests.post(f"{BASE}/trash/delete/floor/{f9['id']}", headers=O)
    assert df.status_code == 200, df.text
    labels = {f["label"] for f in requests.get(f"{BASE}/masters/projects/{SID2}/flats", headers=O).json()["flats"]}
    assert not {"B-901", "B-902"} & labels and {"B-501", "B-502", "B-503", "B-504"} <= labels


def test_duplicate_numbers_in_one_request(O, libtype, tower):
    r = requests.post(f"{BASE}/towers/{tower['id']}/flats", headers=O, json={"layout_id": libtype["id"], "floor": "9", "numbers": "911, 911"})
    labels = [f["label"] for f in r.json().get("flats", [])] if r.status_code == 200 else []
    print("dup-numbers:", r.status_code, labels)
    # cleanup what got created
    for f in r.json().get("flats", []) if r.status_code == 200 else []:
        requests.post(f"{BASE}/trash/delete/flat/{f['id']}", headers=O)
    fl = next((f for f in requests.get(f"{BASE}/towers/{tower['id']}/floors", headers=O).json()["floors"] if f["label"] == "9"), None)
    if fl and fl["flats"] == 0:
        requests.post(f"{BASE}/trash/delete/floor/{fl['id']}", headers=O)
    assert r.status_code == 400 or len(labels) == 1, f"duplicate flats created: {labels}"


# --- project archive / restore ---
def test_project_delete_restore(O):
    p = requests.post(f"{BASE}/masters/projects", headers=O, json={"name": "tscheck-mas1-project", "city": "Pune"}).json()
    t = requests.post(f"{BASE}/trash/delete/project/{p['id']}", headers=O).json()
    assert not any(x["id"] == p["id"] for x in requests.get(f"{BASE}/masters/projects", headers=O).json()["projects"])
    assert requests.post(f"{BASE}/trash/restore/{t['trash_id']}", headers=O).status_code == 200
    assert any(x["id"] == p["id"] for x in requests.get(f"{BASE}/masters/projects", headers=O).json()["projects"])
    assert requests.post(f"{BASE}/trash/delete/project/{p['id']}", headers=O).status_code == 200


# --- trash list + roles ---
def test_trash_roles(O):
    C, D = H("consultant@vvinterio.test"), H("designer@vvinterio.test")
    items = requests.get(f"{BASE}/trash", headers=O).json()["items"]
    tf = next(x for x in items if x["kind"] == "flat_type")
    assert requests.post(f"{BASE}/trash/restore/{tf['id']}", headers=C).status_code == 403
    assert requests.post(f"{BASE}/trash/delete/nope/x", headers=O).status_code == 404
    ck = requests.get(f"{BASE}/trash", headers=C)
    print("consultant /trash:", ck.status_code, len(ck.json().get("items", [])) if ck.ok else ck.text[:100])
    assert not any(x["kind"] in ("family", "person") for x in requests.get(f"{BASE}/trash", headers=D).json()["items"])
    assert requests.get(f"{BASE}/trash", headers=O, params={"kind": "flat_type"}).json()["items"]
    assert requests.post(f"{BASE}/people/nope/restore", headers=O).status_code == 404
    assert requests.post(f"{BASE}/people/nope/restore", headers=D).status_code == 403


def test_item_board_in_use(O):
    D = H("designer@vvinterio.test")
    r = requests.post(f"{BASE}/trash/delete/board/MIN-06", headers=D)
    assert r.status_code == 409, r.text
    print("board:", r.json()["error"]["message"])
