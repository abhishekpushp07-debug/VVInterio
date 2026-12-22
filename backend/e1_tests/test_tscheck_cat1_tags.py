# CAT1 categories & tags — one test per acceptance criterion
import json
import httpx
from cat1_helpers import BASE, uid, cats, rooms, room_id, add_cat, usage, drop_usage, archive
SERIAL = "tags"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)


def test_jrn940_page_groups(owner):
    g = owner.get("/tags").json()["groups"]
    assert [x["id"] for x in g] == ["categories", "rooms", "styles", "materials", "colours"]
    byname = {t["name"]: t for t in g[0]["tags"]}
    for n in ["Bed", "Wardrobe", "False ceiling", "TV unit", "Kitchen"]:
        assert n in byname and byname[n]["rooms"], n
    assert owner.get(f"/tags/{byname['Bed']['id']}/usage").json()["count"] > 0


def test_jrn941_942_add_and_validation(owner):
    s = uid()
    t = add_cat(owner, f"tscheck Bar unit {s}", ("Living", "Dining"))
    try:
        assert any(x["id"] == t["id"] for x in cats(owner))
        dup = owner.post("/tags", json={"group": "categories", "name": f"TSCHECK bar unit {s}", "rooms": [room_id(owner, "Living")]})
        assert dup.status_code == 409 and dup.json()["error"]["message"]
        nor = owner.post("/tags", json={"group": "categories", "name": f"tscheck Norooms {s}", "rooms": []})
        assert nor.status_code == 400 and nor.json()["error"]["message"]
        live = owner.get("/inspiration/boards?per=1").json()["live"]
        assert t["name"] in json.dumps(live), "new category not in gallery live filter lists"
    finally:
        archive(owner, t["id"])


def test_jrn943_rename_keeps_id_alias(owner):
    s = uid()
    t = add_cat(owner, f"tscheck Bar unit {s}")
    try:
        r = owner.patch(f"/tags/{t['id']}", json={"name": f"tscheck Home bar {s}"})
        assert r.status_code == 200 and r.json()["id"] == t["id"]
        assert any("bar unit" in a for a in r.json()["aliases"]), r.json()["aliases"]
        assert f"tscheck Home bar {s}" in json.dumps(owner.get("/inspiration/boards?per=1").json()["live"])
    finally:
        archive(owner, t["id"])


def test_jrn944_delete_move_undo(owner):
    s = uid()
    t = add_cat(owner, f"tscheck Del {s}")
    wid = next(x["id"] for x in cats(owner) if x["name"] == "Wardrobe")
    usage(t["id"], 3, f"del{s}")
    try:
        before = owner.get(f"/tags/{wid}/usage").json()["count"]
        r = owner.post(f"/tags/{t['id']}/delete", json={"move_to": wid})
        assert r.status_code == 200 and r.json()["moved"] == 3, r.text
        assert owner.get(f"/tags/{wid}/usage").json()["count"] == before + 3
        h = next(h for h in owner.get(f"/tags/history?tag_id={t['id']}").json() if h["action"] == "delete")
        assert owner.post(f"/tags/history/{h['id']}/undo").status_code == 200
        assert owner.get(f"/tags/{t['id']}/usage").json()["count"] == 3
        assert owner.get(f"/tags/{wid}/usage").json()["count"] == before
    finally:
        drop_usage(f"del{s}")
        archive(owner, t["id"])


def test_jrn945_merge(owner):
    s = uid()
    a, b = add_cat(owner, f"tscheck MA {s}"), add_cat(owner, f"tscheck MB {s}")
    usage(a["id"], 2, f"mrg{s}")
    try:
        r = owner.post(f"/tags/{a['id']}/merge", json={"into": b["id"]})
        assert r.status_code == 200 and r.json()["moved"] == 2
        assert owner.get(f"/tags/{b['id']}/usage").json()["count"] == 2
        found = owner.get("/tags", params={"q": a["name"]}).json()["groups"]
        assert [t["id"] for g in found for t in g["tags"]] == [b["id"]]
    finally:
        drop_usage(f"mrg{s}")
        archive(owner, b["id"])


def test_jrn946_protected_room(owner):
    k = next(t for t in rooms(owner) if t["name"] == "Kitchen")
    r = owner.post(f"/tags/{k['id']}/delete", json={"untag": True})
    assert r.status_code == 409, r.text
    assert r.json()["error"]["message"] == "This room is used for fitting designs. Rename it instead.", r.json()["error"]["message"]


def test_jrn947_949_migration_and_order(owner):
    rep = json.load(open("/app/memory/product/cat1/migration_report.json"))
    assert rep["guard"]["changed"] == [] and rep["unmapped_values"] == len(owner.get("/tags/unmapped").json())
    s = uid()
    t = add_cat(owner, f"tscheck Order {s}")
    orig = [x["id"] for x in cats(owner)]
    try:
        new = [t["id"]] + [i for i in orig if i != t["id"]]
        assert owner.post("/tags/reorder", json={"group": "categories", "ids": new}).status_code == 200
        assert cats(owner)[0]["id"] == t["id"]
    finally:
        owner.post("/tags/reorder", json={"group": "categories", "ids": orig})
        archive(owner, t["id"])
    assert [x["id"] for x in cats(owner)] == [i for i in orig if i != t["id"]]


def test_jrn948_rights(owner, designer, consultant):
    assert httpx.get(f"{BASE}/tags").status_code == 401
    assert designer.get("/tags").status_code == 200
    rid = room_id(owner, "Living")
    body = {"group": "categories", "name": f"tscheck-r {uid()}", "rooms": [rid]}
    assert designer.post("/tags", json=body).status_code == 403
    assert consultant.post("/tags", json=body).status_code == 403
    assert consultant.get("/tags").status_code == 403
