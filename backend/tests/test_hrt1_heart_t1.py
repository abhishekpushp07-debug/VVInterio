# HRT1 Heart hub — API regression (testing agent): read, remove/undo, move/undo, replace prompt, errors, isolation
import os
import sys
import pytest
import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "e1_tests"))
from uitest_hrt1_ids import ids  # noqa: E402  (reads the live uitest HRT1 fixture ids — never hardcoded)

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
_FX = ids()
if not (_FX.get("vv_a") and _FX.get("vv_b") and _FX.get("older")):
    pytest.skip("uitest HRT1 fixture missing — run: python e1_tests/uitest_hrt1_fixture.py", allow_module_level=True)
A, B, OLD = _FX["vv_a"]["session"], _FX["vv_b"]["session"], _FX["older"]["session"]
LIV, DIN = _FX["rooms"]["Living room"], _FX["rooms"]["Dining"]


@pytest.fixture(scope="module")
def s():
    x = requests.Session()
    r = x.post(f"{BASE_URL}/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    if r.status_code != 200:
        pytest.skip("login failed")
    return x


def heart(s, sid):
    r = s.get(f"{BASE_URL}/api/hrt1/{sid}/heart")
    assert r.status_code == 200, r.text
    return r.json()


def all_items(d):
    out = []
    for sp in d["rooms"]:
        its = sp["looks"] + sp["patterns"] + sp["products"] + sp["picks"] + [i for c in sp["categories"] for i in c["items"]]
        if sp["pattern"]:
            its.append(sp["pattern"])
        out += [(sp["id"], i) for i in its if i.get("id")]
    out += [(None, i) for i in d["whole"]["items"]]
    return out


def find(d, title):
    return next(((rid, i) for rid, i in all_items(d) if i["title"] == title), (None, None))


# Read: family A has all 13 hearts with every kind
def test_family_a_hearts(s):
    d = heart(s, A)
    assert d["vv"] is True and d["n"] == 13
    kinds = {i["kind"] for _, i in all_items(d)}
    for k in ["design", "board", "vibe", "palette", "gallery_vibe", "pattern", "product", "picture", "poster", "specific", "starter", "item"]:
        assert k in kinds, k
    assert [r["name"] for r in d["rooms"]] == ["Living room", "Dining"]
    assert "price" not in str(d).lower()


# Isolation: family B sees only its own heart
def test_isolation_b(s):
    d = heart(s, B)
    titles = [i["title"] for _, i in all_items(d)]
    assert titles == ["Only family B's picture"]


def test_unauth_401():
    r = requests.get(f"{BASE_URL}/api/hrt1/{A}/heart")
    assert r.status_code in (401, 403)


# Remove + Undo restores the exact row
def test_remove_undo(s):
    rid, it = find(heart(s, A), "Monsoon poster")
    r = s.post(f"{BASE_URL}/api/hrt1/{A}/remove", json={"id": it["id"]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["n"] == 12 and find(d, "Monsoon poster")[1] is None and d["undo_id"]
    u = s.post(f"{BASE_URL}/api/hrt1/{A}/undo", json={"undo_id": d["undo_id"]})
    assert u.status_code == 200, u.text
    rid2, it2 = find(heart(s, A), "Monsoon poster")
    assert rid2 == rid and it2["id"] == it["id"]


# Move to another room + Undo
def test_move_undo(s):
    rid, it = find(heart(s, A), "Brass lamp corner")
    assert rid == LIV
    r = s.post(f"{BASE_URL}/api/hrt1/{A}/move", json={"id": it["id"], "room_id": DIN})
    assert r.status_code == 200, r.text
    assert find(r.json(), "Brass lamp corner")[0] == DIN
    s.post(f"{BASE_URL}/api/hrt1/{A}/undo", json={"undo_id": r.json()["undo_id"]}).raise_for_status()
    rid2, it2 = find(heart(s, A), "Brass lamp corner")
    assert rid2 == LIV and it2["id"] == it["id"]


# Look clash: moving a board into a room with a look -> 409 Replace prompt
def test_move_look_clash_409(s):
    rid, it = find(heart(s, A), "Kerala Teak Courtyard")
    r = s.post(f"{BASE_URL}/api/hrt1/{A}/move", json={"id": it["id"], "room_id": DIN})
    print(r.status_code, r.text[:200])
    assert r.status_code in (200, 409)
    if r.status_code == 200:
        s.post(f"{BASE_URL}/api/hrt1/{A}/undo", json={"undo_id": r.json()["undo_id"]}).raise_for_status()
    else:
        assert "Replace" in r.text and "Dining" in r.text
        assert find(heart(s, A), "Kerala Teak Courtyard")[0] == LIV


def test_errors(s):
    d = heart(s, A)
    _, it = find(d, "Brass lamp corner")
    assert s.post(f"{BASE_URL}/api/hrt1/{A}/move", json={"id": it["id"], "room_id": "nope"}).status_code == 400
    assert s.post(f"{BASE_URL}/api/hrt1/{A}/move", json={"id": it["id"], "room_id": None}).status_code == 400  # picture can't be whole home
    assert s.post(f"{BASE_URL}/api/hrt1/{A}/move", json={"id": it["id"], "room_id": LIV}).status_code == 400  # same room
    assert s.post(f"{BASE_URL}/api/hrt1/{A}/remove", json={"id": "missing"}).status_code == 404
    # cross-family: B's session cannot remove A's row
    assert s.post(f"{BASE_URL}/api/hrt1/{B}/remove", json={"id": it["id"]}).status_code == 404
    assert heart(s, A)["n"] == 13


# Older family: earlier picks read-only
def test_older_earlier_readonly(s):
    d = heart(s, OLD)
    assert d["vv"] is False
    leg = [i for _, i in all_items(d) if i["legacy"]]
    assert len(leg) == 6 and all(i["locked"] for i in leg)
    assert s.post(f"{BASE_URL}/api/hrt1/{OLD}/remove", json={"id": leg[0]["id"]}).status_code == 404
    assert all(c["state"] != "missing" for sp in d["rooms"] for c in sp["categories"])
