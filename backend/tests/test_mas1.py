"""MAS1: flat-type library, reuse in a 2nd project, edit warning + new revision, duplicate, delete = archive / refuse / restore, per-role guards."""
import os

import pytest
import requests
from dotenv import dotenv_values

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER3 = "34cc6ad467dd"
SID2 = "d119cef38f72"  # MAS1 Proof — Second project


def H(email):
    return {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW}).json()["token"]}


@pytest.fixture(scope="module")
def O():
    return H("owner@vvinterio.test")


def test_library_lists_types_with_usage(O):
    d = requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": "owner"}).json()
    x = next(t for t in d["flat_types"] if t["id"] == OWNER3)
    assert x["first_used_in"] == "VV Proof — Owner plan Dec 14" and x["usage"]["projects"] >= 2
    assert requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": "3 bhk"}).json()["count"] > 10


def test_second_project_uses_master_type(O):
    flats = requests.get(f"{BASE}/masters/projects/{SID2}/flats", headers=O).json()["flats"]
    b = {f["label"]: f for f in flats}
    assert {"B-501", "B-502", "B-503", "B-504"} <= set(b)
    soc = requests.get(f"{BASE}/societies/{SID2}", headers=O).json()
    assert any(t["id"] == OWNER3 and t["from_library"] for t in soc["flat_types"])


def test_add_flats_refuses_duplicates(O):
    tid = requests.get(f"{BASE}/masters/projects/{SID2}/towers", headers=O).json()["towers"][0]["id"]
    r = requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": OWNER3, "floor": "5", "numbers": "502-503"})
    assert r.status_code == 409 and "B-502" in r.json()["error"]["message"]
    assert requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": OWNER3, "floor": "5", "numbers": "abc"}).status_code == 400


def test_edit_warns_with_usage(O):
    d = requests.get(f"{BASE}/flat-type-library/{OWNER3}", headers=O).json()
    r = requests.patch(f"{BASE}/flat-type-library/{OWNER3}/rooms", headers=O, json={"sizes": [{"room_id": d["rooms"][0]["id"], "L": 20, "W": 12}]}).json()
    assert r["confirm_needed"] and r["warning"].startswith(f"This changes {d['usage']['flats']} flats in {d['usage']['projects']} projects")
    assert requests.get(f"{BASE}/flat-type-library/{OWNER3}", headers=O).json()["rev"] == d["rev"]  # nothing saved without confirm


def test_duplicate_edit_and_delete_roundtrip(O):
    dup = requests.post(f"{BASE}/flat-type-library/{OWNER3}/duplicate", headers=O, json={"code": "OWN3-TEST", "name": "MAS1 test copy"})
    if dup.status_code == 409:
        lib = requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": "OWN3-TEST"}).json()["flat_types"][0]
        nid = lib["id"]
    else:
        nid = dup.json()["id"]
    d = requests.get(f"{BASE}/flat-type-library/{nid}", headers=O).json()
    assert d["duplicated_from"] == OWNER3 and d["usage"]["flats"] == 0 and len(d["rooms"]) == len(requests.get(f"{BASE}/flat-type-library/{OWNER3}", headers=O).json()["rooms"])
    r = requests.patch(f"{BASE}/flat-type-library/{nid}/rooms", headers=O, json={"sizes": [{"room_id": d["rooms"][0]["id"], "L": 15.5, "W": 12}], "confirm": True}).json()
    assert r["rev"] == d["rev"] + 1
    t = requests.post(f"{BASE}/trash/delete/flat_type/{nid}", headers=O).json()
    assert requests.get(f"{BASE}/flat-type-library/{nid}", headers=O).status_code == 404
    assert any(x["id"] == t["trash_id"] for x in requests.get(f"{BASE}/trash", headers=O).json()["items"])
    assert requests.post(f"{BASE}/trash/restore/{t['trash_id']}", headers=O).status_code == 200
    back = requests.get(f"{BASE}/flat-type-library/{nid}", headers=O).json()
    assert back["rev"] == r["rev"] and back["revisions"] == 2
    requests.post(f"{BASE}/trash/delete/flat_type/{nid}", headers=O)


def test_delete_refused_when_in_use(O):
    for kind, rid, word in (("flat_type", OWNER3, "Used by"), ("project", SID2, "towers"), ("film", "06ee8eeb9193", "Linked"), ("board", "MIN-06", "design")):
        r = requests.post(f"{BASE}/trash/delete/{kind}/{rid}", headers=O)
        assert r.status_code == 409 and word in r.json()["error"]["message"], (kind, r.text)


def test_delete_roles(O):
    C, D = H("consultant@vvinterio.test"), H("designer@vvinterio.test")
    for kind in ("project", "tower", "floor", "flat", "flat_type", "film", "item", "picture", "board"):
        assert requests.post(f"{BASE}/trash/delete/{kind}/nope", headers=C).status_code == 403
        assert requests.post(f"{BASE}/trash/delete/{kind}/nope", headers=D).status_code == 404


def test_tower_regenerate_keeps_library_and_family_flats(O):
    t = requests.get(f"{BASE}/masters/projects/{SID2}/towers", headers=O).json()["towers"][0]
    d = requests.post(f"{BASE}/masters/projects/{SID2}/towers", headers=O, json={"code": t["code"], "name": t["name"], **t["master"], "confirm": False}).json()
    assert d["diff"]["remove"] == 0, d["diff"]
    why = {c["label"]: c["reason"] for c in d["diff"]["conflicts"]}
    assert "family" in why["B-503"] and "library" in why["B-501"]


def test_repeated_numbers_are_added_once(O):
    tid = requests.get(f"{BASE}/masters/projects/{SID2}/towers", headers=O).json()["towers"][0]["id"]
    r = requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": OWNER3, "floor": "97", "numbers": "971, 971, 970-971"})
    assert r.status_code == 200, r.text
    fl = r.json()["flats"]
    assert sorted(f["label"] for f in fl) == ["B-970", "B-971"]
    for f in fl:
        assert requests.post(f"{BASE}/trash/delete/flat/{f['id']}", headers=O).status_code == 200
    fl9 = next(x for x in requests.get(f"{BASE}/towers/{tid}/floors", headers=O).json()["floors"] if x["label"] == "97")
    assert requests.post(f"{BASE}/trash/delete/floor/{fl9['id']}", headers=O).status_code == 200


def test_restore_needs_parent_and_free_code(O):
    tid = requests.get(f"{BASE}/masters/projects/{SID2}/towers", headers=O).json()["towers"][0]["id"]
    f = requests.post(f"{BASE}/towers/{tid}/flats", headers=O, json={"layout_id": OWNER3, "floor": "98", "numbers": "9801"}).json()["flats"][0]
    t1 = requests.post(f"{BASE}/trash/delete/flat/{f['id']}", headers=O).json()["trash_id"]
    floor = next(x for x in requests.get(f"{BASE}/towers/{tid}/floors", headers=O).json()["floors"] if x["label"] == "98")
    assert requests.post(f"{BASE}/trash/delete/floor/{floor['id']}", headers=O).status_code == 200
    r = requests.post(f"{BASE}/trash/restore/{t1}", headers=O)
    assert r.status_code == 409 and "floor first" in r.json()["error"]["message"]


def test_flat_type_with_film_links_refused(O):
    r = requests.post(f"{BASE}/trash/delete/flat_type/{OWNER3}", headers=O)
    assert r.status_code == 409 and "Used by" in r.json()["error"]["message"]


def test_duplicate_is_library_level(O):
    d = requests.post(f"{BASE}/flat-type-library/{OWNER3}/duplicate", headers=O, json={"code": "MAS1-DUPCHK", "name": "MAS1 dup check"}).json()
    try:
        assert d["first_used_in"].startswith("Duplicated from") and d["site_id"] is None
        assert requests.post(f"{BASE}/flat-type-library/{OWNER3}/duplicate", headers=O, json={"code": "MAS1-DUPCHK", "name": "x"}).status_code == 409
    finally:
        assert requests.post(f"{BASE}/trash/delete/flat_type/{d['id']}", headers=O).status_code == 200


def test_search_matches_any_project_and_bhk_normalised(O):
    d = requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": "MAS1 Proof"}).json()
    assert any(t["id"] == OWNER3 for t in d["flat_types"])
    assert all(" BHK" in b or "BHK" not in b for b in d["bhks"]) and "3BHK" not in d["bhks"]
