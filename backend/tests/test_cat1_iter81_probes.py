# CAT1 iteration_81 probes (T1): room merge/undo exactness, rename-undo aliases, history paging. tscheck- data only, archived after.
import pytest

from test_cat1_tags_api import BASE_URL, CREATED, DB, RUN, add, rooms_of, sess, cleanup  # noqa: F401  (cleanup is the autouse fixture)
SERIAL = "cat1"  # REL3: shares the tag order / history with other modules (conftest.serial_shared_state)


@pytest.fixture(scope="module")
def o():
    return sess("owner@vvinterio.test")


def hist(o, tid, action):
    return next(h for h in o.get(f"{BASE_URL}/tags/history?tag_id={tid}").json() if h["action"] == action)


# Room merge into another tscheck room, then undo: categories.rooms should be exactly as before
def test_room_merge_undo_restores_exact_rooms(o):
    loft, keep = add(o, "PLoft", group="rooms"), add(o, "PKeep", group="rooms")
    cat = add(o, "PLoft bed", rooms=[loft["id"]])
    d = o.post(f"{BASE_URL}/tags/{loft['id']}/delete", json={})
    assert d.status_code == 409 and "1 categories use this room" in d.json()["error"]["message"]
    m = o.post(f"{BASE_URL}/tags/{loft['id']}/merge", json={"into": keep["id"]})
    assert m.status_code == 200
    assert DB.tags.find_one({"id": cat["id"]})["rooms"] == [keep["id"]]
    ex = o.get(f"{BASE_URL}/tags/export").json()["categories_by_room"]
    assert loft["id"] not in ex and loft["name"] not in ex and cat["name"] in ex[keep["name"]]
    assert o.post(f"{BASE_URL}/tags/history/{hist(o, loft['id'], 'merge')['id']}/undo").status_code == 200
    rooms = DB.tags.find_one({"id": cat["id"]})["rooms"]
    assert loft["id"] in rooms
    assert rooms == [loft["id"]], f"after undo of merge category rooms = {rooms}; kept room left behind"


# Rename twice, undo newest then older: aliases never contain own name; older-first is 409
def test_rename_undo_chain(o):
    a = add(o, "PRen", group="styles")
    n1, n2 = f"tscheck-PRen one {RUN}", f"tscheck-PRen two {RUN}"
    o.patch(f"{BASE_URL}/tags/{a['id']}", json={"name": n1})
    o.patch(f"{BASE_URL}/tags/{a['id']}", json={"name": n2})
    rs = [h for h in o.get(f"{BASE_URL}/tags/history?tag_id={a['id']}").json() if h["action"] == "rename"]
    r = o.post(f"{BASE_URL}/tags/history/{rs[-1]['id']}/undo")
    assert r.status_code == 409 and r.json()["error"]["message"] == "Undo the newer change to this tag first"
    assert o.post(f"{BASE_URL}/tags/history/{rs[0]['id']}/undo").status_code == 200
    assert o.post(f"{BASE_URL}/tags/history/{rs[-1]['id']}/undo").status_code == 200
    t = DB.tags.find_one({"id": a["id"]})
    assert t["name"] == a["name"] and "tscheck pren " + RUN not in t["aliases"]
    und = [h for h in o.get(f"{BASE_URL}/tags/history?tag_id={a['id']}").json() if h["action"] == "undo"]
    assert und and und[0]["after"]["action"] == "rename" and und[0]["can_undo"] is False


# Merge undo works even though the merged name sits as alias on the kept tag
def test_merge_undo_alias_not_clash(o):
    a, b = add(o, "PMa", group="materials"), add(o, "PMb", group="materials")
    assert o.post(f"{BASE_URL}/tags/{a['id']}/merge", json={"into": b["id"]}).status_code == 200
    assert o.post(f"{BASE_URL}/tags/history/{hist(o, a['id'], 'merge')['id']}/undo").status_code == 200
    assert DB.tags.find_one({"id": a["id"]})["archived_at"] is None and DB.tags.find_one({"id": b["id"]})["aliases"] == []


# History paging
def test_history_paging(o):
    p = o.get(f"{BASE_URL}/tags/history?limit=5").json()
    q = o.get(f"{BASE_URL}/tags/history?skip=2&limit=3").json()
    assert len(p) == 5 and [x["id"] for x in q] == [x["id"] for x in p[2:5]]
    assert len(o.get(f"{BASE_URL}/tags/history?limit=100000").json()) <= 500
