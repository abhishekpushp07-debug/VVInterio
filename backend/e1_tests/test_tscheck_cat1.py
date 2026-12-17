# CAT1 acceptance (C1.1+): the live tag list — read-only checks plus tscheck- tags the test creates and archives
import httpx

from conftest import BASE, client_for
from fm2_helpers import DB


def test_c11_groups_seed_and_rights():
    assert httpx.get(f"{BASE}/tags").status_code == 401
    o, d = client_for("owner@vvinterio.test"), client_for("designer@vvinterio.test")
    g = o.get("/tags").json()["groups"]
    assert [x["id"] for x in g] == ["categories", "rooms", "styles", "materials", "colours"]
    cats = {t["name"]: t for t in g[0]["tags"]}
    rooms = {t["id"]: t for t in g[1]["tags"]}
    for n in ("Bed", "Wardrobe", "False ceiling", "TV unit", "Kitchen", "Study", "Pooja", "Dining", "Sofa", "Crockery", "Shoe rack", "Dresser", "Lighting", "Wall panel", "Flooring", "Curtains", "Decor"):
        assert n in cats and cats[n]["rooms"] and set(cats[n]["rooms"]) <= set(rooms), n
    assert {t["name"] for t in rooms.values() if t["fit_room"]} >= {"Living", "Master bedroom", "Kitchen", "Dining", "Bath", "Kids room"}
    assert all(t["id"].startswith("tg-") for x in g for t in x["tags"]) and len(g[2]["tags"]) >= 40 and len(g[3]["tags"]) >= 18 and len(g[4]["tags"]) >= 60
    assert d.get("/tags?group=rooms").json()["groups"][0]["id"] == "rooms"  # the Designer reads
    e = o.get("/tags/export").json()
    assert "Bed" in e["categories_by_room"]["Master bedroom"] and e["optionTypes"] and e["seed"].endswith("vv_option_types.json")
    assert DB.tags.count_documents({}) == len({t["id"] for t in DB.tags.find({}, {"id": 1})})  # stable ids, no duplicates after re-seeds


def test_c12_c14_owner_writes_delete_merge_history_undo():
    import uuid
    o, d, c = client_for("owner@vvinterio.test"), client_for("designer@vvinterio.test"), client_for("consultant@vvinterio.test")
    run = uuid.uuid4().hex[:6]
    rooms = [t["id"] for t in o.get("/tags?group=rooms").json()["groups"][0]["tags"]]
    body = {"group": "categories", "name": f"tscheck-Swing {run}", "rooms": rooms[:1]}
    assert httpx.post(f"{BASE}/tags", json=body).status_code == 401
    assert d.post("/tags", json=body).status_code == 403 and c.post("/tags", json=body).status_code == 403
    assert o.post("/tags", json={**body, "rooms": []}).status_code == 400  # a category needs a room
    a = o.post("/tags", json=body).json()
    assert o.post("/tags", json={**body, "name": body["name"].upper()}).status_code == 409  # unique in the group
    b = o.post("/tags", json={**body, "name": f"tscheck-Jhula {run}"}).json()
    r = o.patch(f"/tags/{a['id']}", json={"name": f"tscheck-Swing seat {run}", "name_hi": "झूला"}).json()
    assert r["id"] == a["id"] and r["name"] == f"tscheck-Swing seat {run}"  # stable id, new label
    DB.tag_usage.insert_many([{"kind": "tscheck", "ref_id": f"tscheck-{run}-{i}", "field": "category", "value": "swing", "tag_id": a["id"]} for i in range(3)])
    x = o.post(f"/tags/{a['id']}/delete", json={})
    assert x.status_code == 409 and "3 pictures" in x.json()["error"]["message"]
    assert o.post(f"/tags/{a['id']}/delete", json={"move_to": b["id"]}).json()["moved"] == 3
    assert o.get(f"/tags/{b['id']}/usage").json()["count"] == 3
    h = next(h for h in o.get(f"/tags/history?tag_id={a['id']}").json() if h["action"] == "delete")
    assert h["can_undo"] and h["moved"] == 3 and h["before"]["name"] == f"tscheck-Swing seat {run}"
    assert d.post(f"/tags/history/{h['id']}/undo").status_code == 403
    assert o.post(f"/tags/history/{h['id']}/undo").json()["action"] == "delete"
    assert o.get(f"/tags/{a['id']}/usage").json()["count"] == 3 and DB.tags.find_one({"id": a["id"]})["archived_at"] is None
    m = o.post(f"/tags/{a['id']}/merge", json={"into": b["id"]}).json()
    assert m["moved"] == 3 and f"tscheck swing seat {run}" in m["aliases_added"]
    found = o.get(f"/tags?q=swing seat {run}").json()["groups"]
    assert [t["id"] for g in found for t in g["tags"]] == [b["id"]]  # the old name finds the kept tag
    fit = next(t for t in o.get("/tags?group=rooms").json()["groups"][0]["tags"] if t["fit_room"])
    x = o.post(f"/tags/{fit['id']}/delete", json={"untag": True})
    assert x.status_code == 409 and "fit engine" in x.json()["error"]["message"]
    cats = [t["id"] for t in o.get("/tags?group=categories").json()["groups"][0]["tags"]]
    o.post("/tags/reorder", json={"group": "categories", "ids": [b["id"]] + [i for i in cats if i != b["id"]]})
    assert o.get("/tags?group=categories").json()["groups"][0]["tags"][0]["id"] == b["id"]
    hr = next(h for h in o.get("/tags/history").json() if h["action"] == "reorder")
    o.post(f"/tags/history/{hr['id']}/undo")
    assert [t["id"] for t in o.get("/tags?group=categories").json()["groups"][0]["tags"]] == cats
    o.post(f"/tags/{b['id']}/delete", json={"untag": True})  # tidy: the tscheck tags end archived, usage rows removed
    DB.tag_usage.delete_many({"kind": "tscheck"})


def test_c15_migration_no_loss_guard_and_live_labels():
    import json
    r = json.load(open("/app/memory/product/cat1/migration_report.json"))
    assert r["guard"]["changed"] == [] and r["usage_rows"] > 70000  # no existing document written
    assert all(u["fields"] == ["fit_cards.style"] for u in r["unmapped"]) and r["unmapped_values"] == len(r["unmapped"])  # the Owner's unmapped list
    o = client_for("owner@vvinterio.test")
    un = o.get("/tags/unmapped").json()
    assert {(u["group"], u["value"]) for u in un} == {(u["group"], u["value"]) for u in r["unmapped"]}
    bed = next(t for t in o.get("/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == "Bed")
    u = o.get(f"/tags/{bed['id']}/usage").json()
    assert u["count"] > 0 and u["examples"]
    ex = u["examples"][0]
    labels = o.get(f"/tags/of/{ex['kind']}/{ex['ref_id']}").json()
    assert any(x["id"] == bed["id"] and x["name"] == "Bed" for x in labels)
    fc = DB.fit_cards.find_one({"id": ex["ref_id"]}, {"_id": 0}) if ex["kind"] == "fit_card" else None
    assert fc is None or "tag_id" not in json.dumps(fc)  # the card itself carries no tag ids


def test_c16_live_order_in_gallery_and_move_to():
    import uuid
    o = client_for("owner@vvinterio.test")
    g = o.get("/inspiration/boards?per=1").json()
    assert isinstance(g["counts"]["room"], dict) and set(g["counts"]["room"]) == {r["value"] for r in g["live"]["room"]}  # strings unchanged, live adds order + names
    m = o.get("/cards/rooms").json()
    assert m["board_rooms"][:2] == ["Living room", "Master bedroom"] and {r["value"] for r in m["live"]["board_rooms"]} == set(m["board_rooms"])
    rooms = o.get("/tags?group=rooms").json()["groups"][0]["tags"]
    kit = next(t for t in rooms if t["name"] == "Kitchen")
    o.post("/tags/reorder", json={"group": "rooms", "ids": [kit["id"]] + [t["id"] for t in rooms if t["id"] != kit["id"]]})
    new = f"Kitchen tscheck-{uuid.uuid4().hex[:4]}"
    o.patch(f"/tags/{kit['id']}", json={"name": new})
    try:
        m2 = o.get("/cards/rooms").json()
        assert m2["live"]["board_rooms"][0] == {**m2["live"]["board_rooms"][0], "value": "Kitchen", "name": new}
        assert m2["board_rooms"] == m["board_rooms"]  # the string list is byte-compatible
        g2 = o.get("/inspiration/boards?per=1").json()
        assert g2["live"]["room"][0]["value"] == "Kitchen" and g2["live"]["room"][0]["name"] == new and g2["counts"] == g["counts"]
    finally:
        for h in o.get(f"/tags/history?tag_id={kit['id']}").json():
            if h["action"] == "rename" and h["can_undo"] and h["after"]["name"] == new:
                o.post(f"/tags/history/{h['id']}/undo")
        hr = next(h for h in o.get("/tags/history").json() if h["action"] == "reorder" and h["can_undo"] and h["group"] == "rooms")
        o.post(f"/tags/history/{hr['id']}/undo")
    assert [t["id"] for t in o.get("/tags?group=rooms").json()["groups"][0]["tags"]] == [t["id"] for t in rooms]
