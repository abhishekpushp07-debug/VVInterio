# FM2 REQ-915 room warning (iteration 56): kitchen card on a bedroom warns; ceiling/tv_wall/wardrobe_wall/dining exemptions;
# the 26 real curated choices show zero warnings. Read-only (GET /library only).
import json
import os

import pytest
import requests
from dotenv import dotenv_values

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values(os.path.join(os.path.dirname(__file__), "..", ".env"))["SEED_STAFF_PASSWORD"]
CHOICES = json.load(open("/app/test_reports/fm2/curation_choices.json"))


@pytest.fixture(scope="module")
def OH():
    r = requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": PW})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def lib(OH, **p):
    r = requests.get(f"{BASE}/fm2/library", headers=OH, params=p, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["cards"]


def room_w(cards):
    return [w for c in cards for w in c["warnings"] if w.startswith("Picture is of")]


def test_kitchen_card_on_bedroom_warns(OH):
    cards = lib(OH, option="own-bed1-beds-2", room="kitchen")
    assert cards
    for c in cards:
        rw = [w for w in c["warnings"] if w.startswith("Picture is of")]
        assert rw and rw[0].startswith("Picture is of a Kitchen") and rw[0].endswith("this option is for a bedroom"), c["warnings"]
    print(cards[0]["warnings"])


def test_bedroom_card_on_bedroom_no_room_warning(OH):
    assert not room_w(lib(OH, option="own-bed1-beds-2", room="bedroom"))
    assert not room_w(lib(OH, option="own-bed1-beds-2", room="master_bedroom"))


def test_ceiling_closeups_on_false_ceiling_no_room_warning(OH):
    for oid in ("own-bed1-falseceiling-1", "own-living-falseceiling-1", "own-master-falseceiling-1"):
        cards = lib(OH, option=oid, room="ceiling")
        if not cards:
            continue
        assert not room_w(cards), (oid, room_w(cards))


def test_ceiling_closeup_on_beds_does_warn(OH):
    cards = lib(OH, option="own-bed1-beds-2", room="ceiling")
    assert cards and all(room_w([c]) for c in cards)


def test_tv_wardrobe_walls_on_storage_no_room_warning(OH):
    for rc in ("tv_wall", "wardrobe_wall"):
        for oid in ("own-living-storage-4", "own-bed1-storage-1"):
            cards = lib(OH, option=oid, room=rc)
            assert not room_w(cards), (oid, rc, room_w(cards))


def test_dining_on_living_and_dining_no_warning_but_bedroom_warns(OH):
    cards = lib(OH, option="own-living-sofa-1", room="dining")
    assert cards and not room_w(cards)
    assert all(room_w([c]) for c in lib(OH, option="own-bed1-beds-2", room="dining"))


def test_curated_25_zero_warnings(OH):
    assert len(CHOICES) == 25  # FM2 Owner review removed 4 curated choices (test_reports/fm2/curation_rejected_by_owner.json); kitchen-2 + bed1-beds-1 replaced, the 2 wooden-slat ceilings stay sketches → 25 choices / 53 pictures
    bad = []
    for x in CHOICES:
        found = None
        for page in range(0, 20):
            r = requests.get(f"{BASE}/fm2/library", headers=OH, params={"option": x["oid"], "room": x["card"]["room"], "page": page}).json()
            found = next((c for c in r["cards"] if c["id"] == x["picture_id"]), None)
            if found or not r["more"]:
                break
        assert found, x
        if found["warnings"]:
            bad.append((x["oid"], found["warnings"]))
    assert not bad, bad
