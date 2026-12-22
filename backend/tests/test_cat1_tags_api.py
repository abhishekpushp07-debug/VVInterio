# CAT1 categories & tags — independent regression (T1). Uses only tscheck- tags; archives them; removes tag_usage kind=tscheck rows it inserted.
import os
import uuid

import pytest
import requests
from pymongo import MongoClient
SERIAL = "cat1"  # REL3: shares the tag order / history with other modules (conftest.serial_shared_state)

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
BASE_URL = BASE_URL.rstrip("/") + "/api"
ENV = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l and not l.startswith("#"))
DB = MongoClient(ENV["MONGO_URL"].strip('"'))[ENV["DB_NAME"].strip('"')]
PW = "VVstudio#2026"
RUN = uuid.uuid4().hex[:6]
CREATED = []


def sess(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def o():
    return sess("owner@vvinterio.test")


@pytest.fixture(scope="module")
def d():
    return sess("designer@vvinterio.test")


@pytest.fixture(scope="module")
def c():
    return sess("consultant@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    s = sess("owner@vvinterio.test")
    for tid in reversed(CREATED):  # categories before the rooms they use (room delete is 409 while used)
        t = DB.tags.find_one({"id": tid}, {"_id": 0, "archived_at": 1})
        if t and not t.get("archived_at"):
            s.post(f"{BASE_URL}/tags/{tid}/delete", json={"untag": True})
    DB.tag_usage.delete_many({"kind": "tscheck", "ref_id": {"$regex": f"^tscheck-{RUN}"}})


def rooms_of(s):
    return s.get(f"{BASE_URL}/tags?group=rooms").json()["groups"][0]["tags"]


def add(o, name, group="categories", rooms=None):
    body = {"group": group, "name": f"tscheck-{name} {RUN}"}
    if group == "categories":
        body["rooms"] = rooms or [rooms_of(o)[0]["id"]]
    r = o.post(f"{BASE_URL}/tags", json=body)
    assert r.status_code == 200, r.text
    CREATED.append(r.json()["id"])
    return r.json()


def usage(tid, n, tag="u"):
    DB.tag_usage.insert_many([{"kind": "tscheck", "ref_id": f"tscheck-{RUN}-{tag}-{i}", "field": "category", "value": "x", "tag_id": tid} for i in range(n)])


# Read: groups, order, seed categories, rights
def test_read_groups_and_rights(o, d, c):
    assert requests.get(f"{BASE_URL}/tags").status_code == 401
    g = o.get(f"{BASE_URL}/tags").json()["groups"]
    assert [x["id"] for x in g] == ["categories", "rooms", "styles", "materials", "colours"]
    assert d.get(f"{BASE_URL}/tags").status_code == 200
    cats = {t["name"]: t for t in g[0]["tags"]}
    for n in ["Bed", "Wardrobe", "False ceiling", "TV unit", "Kitchen", "Study", "Pooja", "Dining", "Sofa", "Crockery", "Shoe rack", "Dresser", "Lighting", "Wall panel", "Flooring", "Curtains", "Decor"]:
        assert n in cats and len(cats[n]["rooms"]) >= 1
    assert any(t["fit_room"] for t in g[1]["tags"])
    e = o.get(f"{BASE_URL}/tags/export").json()
    assert "Bed" in e["categories_by_room"]["Master bedroom"]


# Every write is Owner-only
def test_write_rights(o, d, c):
    a = add(o, "Rights")
    rid = rooms_of(o)[0]["id"]
    calls = [("post", "/tags", {"group": "categories", "name": "tscheck-x", "rooms": [rid]}), ("patch", f"/tags/{a['id']}", {"name": "tscheck-y"}),
             ("post", "/tags/reorder", {"group": "categories", "ids": []}), ("post", f"/tags/{a['id']}/delete", {"untag": True}),
             ("post", f"/tags/{a['id']}/merge", {"into": a["id"]}), ("post", "/tags/history/xyz/undo", {}), ("post", "/tags/migrate", {})]
    for m, p, b in calls:
        assert getattr(requests, m)(f"{BASE_URL}{p}", json=b).status_code == 401, p
        assert getattr(d, m)(f"{BASE_URL}{p}", json=b).status_code == 403, p
        assert getattr(c, m)(f"{BASE_URL}{p}", json=b).status_code == 403, p


# Add validation and rename keeps id + alias
def test_add_validation_rename_alias(o):
    a = add(o, "Hammock")
    rid = rooms_of(o)[0]["id"]
    assert o.post(f"{BASE_URL}/tags", json={"group": "categories", "name": a["name"].upper(), "rooms": [rid]}).status_code == 409
    assert o.post(f"{BASE_URL}/tags", json={"group": "categories", "name": f"tscheck-none {RUN}", "rooms": []}).status_code == 400
    assert o.post(f"{BASE_URL}/tags", json={"group": "categories", "name": f"tscheck-bad {RUN}", "rooms": ["tg-roo-nope"]}).status_code == 400
    assert o.post(f"{BASE_URL}/tags", json={"group": "nope", "name": "tscheck-x"}).status_code == 400
    r = o.patch(f"{BASE_URL}/tags/{a['id']}", json={"name": f"tscheck-Hammock seat {RUN}"}).json()
    assert r["id"] == a["id"] and f"tscheck hammock {RUN}" in r["aliases"]
    # old name is now an alias -> adding it as a new tag is a duplicate
    assert o.post(f"{BASE_URL}/tags", json={"group": "categories", "name": a["name"], "rooms": [rid]}).status_code == 409
    found = o.get(f"{BASE_URL}/tags", params={"q": a["name"]}).json()["groups"]
    assert [t["id"] for g in found for t in g["tags"]] == [a["id"]]
    # undo rename
    h = next(h for h in o.get(f"{BASE_URL}/tags/history?tag_id={a['id']}").json() if h["action"] == "rename")
    assert h["by"] and h["at"] and h["before"]["name"] == a["name"] and h["after"]["name"].startswith("tscheck-Hammock seat")
    assert o.post(f"{BASE_URL}/tags/history/{h['id']}/undo").status_code == 200
    t = next(t for t in o.get(f"{BASE_URL}/tags?group=categories").json()["groups"][0]["tags"] if t["id"] == a["id"])
    assert t["name"] == a["name"]
    assert o.post(f"{BASE_URL}/tags/history/{h['id']}/undo").status_code == 409  # cannot undo twice


# Delete: in use 409, cross-group move 400, untag + undo restores usage
def test_delete_untag_and_undo(o):
    a, b = add(o, "Del A"), add(o, "Del B")
    usage(a["id"], 2, "del")
    x = o.post(f"{BASE_URL}/tags/{a['id']}/delete", json={})
    assert x.status_code == 409 and "2 pictures use" in x.json()["error"]["message"]
    other = rooms_of(o)[-1]["id"]
    assert o.post(f"{BASE_URL}/tags/{a['id']}/delete", json={"move_to": other}).status_code == 400
    r = o.post(f"{BASE_URL}/tags/{a['id']}/delete", json={"untag": True}).json()
    assert r["moved"] == 2 and o.get(f"{BASE_URL}/tags/{a['id']}/usage").json()["count"] == 0
    assert o.post(f"{BASE_URL}/tags/{a['id']}/delete", json={"untag": True}).status_code == 409  # already deleted
    h = next(h for h in o.get(f"{BASE_URL}/tags/history?tag_id={a['id']}").json() if h["action"] == "delete")
    assert o.post(f"{BASE_URL}/tags/history/{h['id']}/undo").json()["action"] == "delete"
    assert o.get(f"{BASE_URL}/tags/{a['id']}/usage").json()["count"] == 2
    fit = next(t for t in rooms_of(o) if t["fit_room"])
    x = o.post(f"{BASE_URL}/tags/{fit['id']}/delete", json={"untag": True})
    assert x.status_code == 409 and x.json()["error"]["message"] == "This room is used for fitting designs. Rename it instead."
    assert o.post(f"{BASE_URL}/tags/{fit['id']}/merge", json={"into": rooms_of(o)[-1]["id"]}).status_code == 409


# Merge then undo merge: usage back, alias pulled from kept tag
def test_merge_and_undo(o):
    a, b = add(o, "Mrg A"), add(o, "Mrg B")
    usage(a["id"], 4, "mrg")
    m = o.post(f"{BASE_URL}/tags/{a['id']}/merge", json={"into": b["id"]}).json()
    assert m["moved"] == 4 and o.get(f"{BASE_URL}/tags/{b['id']}/usage").json()["count"] == 4
    found = o.get(f"{BASE_URL}/tags", params={"q": a["name"]}).json()["groups"]
    assert [t["id"] for g in found for t in g["tags"]] == [b["id"]]
    h = next(h for h in o.get(f"{BASE_URL}/tags/history?tag_id={a['id']}").json() if h["action"] == "merge")
    assert o.post(f"{BASE_URL}/tags/history/{h['id']}/undo").status_code == 200
    assert o.get(f"{BASE_URL}/tags/{a['id']}/usage").json()["count"] == 4 and o.get(f"{BASE_URL}/tags/{b['id']}/usage").json()["count"] == 0
    kept = next(t for t in o.get(f"{BASE_URL}/tags?group=categories").json()["groups"][0]["tags"] if t["id"] == b["id"])
    assert all(RUN not in x or "mrg b" in x for x in kept["aliases"])


# Probe: undo of a delete when a same-name tag was added meanwhile -> duplicate names in a group
def test_undo_delete_name_collision(o):
    a = add(o, "Clash")
    o.post(f"{BASE_URL}/tags/{a['id']}/delete", json={})
    b = add(o, "Clash")  # same name again, allowed since a is archived
    h = next(h for h in o.get(f"{BASE_URL}/tags/history?tag_id={a['id']}").json() if h["action"] == "delete")
    r = o.post(f"{BASE_URL}/tags/history/{h['id']}/undo")
    live = [t for t in o.get(f"{BASE_URL}/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == a["name"]]
    assert r.status_code == 409 or len(live) == 1, f"duplicate live names after undo: {[t['id'] for t in live]}"


# Probe: deleting a non-fit room used by a category leaves a dangling room id in the category / export
def test_delete_room_used_by_category(o):
    room = add(o, "Loft", group="rooms")
    cat = add(o, "Loft bed", rooms=[room["id"]])
    r = o.post(f"{BASE_URL}/tags/{room['id']}/delete", json={})
    ex = o.get(f"{BASE_URL}/tags/export").json()["categories_by_room"]
    assert room["id"] not in ex, f"delete={r.status_code}; export has raw room id key {room['id']} -> {ex.get(room['id'])}"


# Reorder validation and undo
def test_reorder_validation(o):
    assert o.post(f"{BASE_URL}/tags/reorder", json={"group": "categories", "ids": ["x"]}).status_code == 400


# Migration, unmapped, usage, tags_of
def test_migration_and_unmapped(o):
    import json
    r = json.load(open("/app/memory/product/cat1/migration_report.json"))
    assert r["guard"]["changed"] == [] and len(r["guard"]["collections"]) == 16 and 75000 < r["usage_rows"] < 90000  # C1.17: + items, asset_cards; + coverage links
    assert all(set(u["fields"]) <= {"items.family", "asset_cards.card.kind"} for u in o.get(f"{BASE_URL}/tags/unmapped").json())  # C1.17: item families / media kinds only
    ig = o.get(f"{BASE_URL}/tags/ignored").json()
    ig = [u for u in ig if u["reason"] == "Ignored: internal design ids"]  # C1.19: media types listed separately
    assert len(ig) == 15 and all(set(u["fields"]) <= {"fit_cards.style", "pictures.style_tags"} for u in ig)
    bed = next(t for t in o.get(f"{BASE_URL}/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == "Bed")
    u = o.get(f"{BASE_URL}/tags/{bed['id']}/usage").json()
    assert u["count"] > 0
    ex = u["examples"][0]
    labels = o.get(f"{BASE_URL}/tags/of/{ex['kind']}/{ex['ref_id']}").json()
    assert any(x["id"] == bed["id"] and x["name"] == "Bed" for x in labels)
    assert o.get(f"{BASE_URL}/tags/tg-nope/usage").status_code == 404


# Live lists in gallery & cards/rooms
def test_live_lists(o, d):
    g = o.get(f"{BASE_URL}/inspiration/boards?per=1").json()
    assert set(g["counts"]["room"]) == {x["value"] for x in g["live"]["room"]}
    assert set(g["counts"]["style"]) == {x["value"] for x in g["live"]["style"]}
    orders = [x["order"] for x in g["live"]["room"]]
    assert orders == sorted(orders)
    m = o.get(f"{BASE_URL}/cards/rooms").json()
    assert {x["value"] for x in m["live"]["board_rooms"]} == set(m["board_rooms"])
    assert {x["value"] for x in m["live"]["picture_rooms"]} == {x["id"] for x in m["picture_rooms"]}
