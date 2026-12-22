# CAT1 acceptance (C1.1+): the live tag list — read-only checks plus tscheck- tags the test creates and archives
import re

import httpx

from conftest import BASE, client_for
from fm2_helpers import DB
SERIAL = "tags"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)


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
    assert x.status_code == 409 and x.json()["error"]["message"] == "This room is used for fitting designs. Rename it instead."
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
    assert r["unmapped_values"] == len(r["unmapped"]) and all(set(u["fields"]) <= {"items.family", "asset_cards.card.kind"} for u in r["unmapped"])  # C1.17: only item families / media kinds with no category; never hidden
    ig = r["ignored"]
    assert ig["list"] == "Ignored: internal design ids" and len(ig["values"]) == r["ignored_values"] == 22 and r["unmapped_values"] == 0
    dz = [u for u in ig["values"] if u["reason"] == "Ignored: internal design ids"]
    assert len(dz) == 15 and all(set(u["fields"]) <= {"fit_cards.style", "pictures.style_tags"} and re.match(r"^(minimal|modern|royal|general)-\d+$", u["value"]) for u in dz)
    assert {u["value"] for u in ig["values"] if u not in dz} == {"picture", "pano", "document", "film", "model", "plan", "walkthrough"}  # C1.19: media types  # C1.16: numbered design ids only
    o = client_for("owner@vvinterio.test")
    assert all(set(u["fields"]) <= {"items.family", "asset_cards.card.kind"} for u in o.get("/tags/unmapped").json())
    assert {u["value"] for u in o.get("/tags/ignored").json()} == {u["value"] for u in ig["values"]} >= {"modern-1", "royal-5"}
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


def test_c1_fixes_iteration_80():
    import uuid
    o = client_for("owner@vvinterio.test")
    run = uuid.uuid4().hex[:6]
    rooms = [t["id"] for t in o.get("/tags?group=rooms").json()["groups"][0]["tags"]]
    x = o.post("/tags", json={"group": "styles", "name": f"tscheck-Dup {run}"}).json()
    o.post(f"/tags/{x['id']}/delete", json={})
    y = o.post("/tags", json={"group": "styles", "name": f"tscheck-Dup {run}"}).json()
    h = next(h for h in o.get(f"/tags/history?tag_id={x['id']}").json() if h["action"] == "delete")
    assert o.post(f"/tags/history/{h['id']}/undo").status_code == 409  # the name is taken again → no two live tags of one name
    loft = o.post("/tags", json={"group": "rooms", "name": f"tscheck-Loft {run}"}).json()
    cat = o.post("/tags", json={"group": "categories", "name": f"tscheck-Loft bed {run}", "rooms": [loft["id"], rooms[0]]}).json()
    r = o.post(f"/tags/{loft['id']}/delete", json={})
    assert r.status_code == 409 and "categories use this room" in r.json()["error"]["message"]
    keep = o.post("/tags", json={"group": "rooms", "name": f"tscheck-Attic {run}"}).json()  # merge into a tscheck room: real tags never touched
    m = o.post(f"/tags/{loft['id']}/merge", json={"into": keep["id"]}).json()
    assert m["into"] == keep["id"] and set(DB.tags.find_one({"id": cat["id"]})["rooms"]) == {rooms[0], keep["id"]}
    assert not any(k.startswith("tg-roo-tscheck") for k in o.get("/tags/export").json()["categories_by_room"])
    hm = next(h for h in o.get(f"/tags/history?tag_id={loft['id']}").json() if h["action"] == "merge")
    o.post(f"/tags/history/{hm['id']}/undo")
    assert set(DB.tags.find_one({"id": cat["id"]})["rooms"]) == {loft["id"], rooms[0]}  # exact restore
    z = o.post("/tags", json={"group": "styles", "name": f"tscheck-Ham {run}"}).json()
    o.patch(f"/tags/{z['id']}", json={"name": f"tscheck-Ham x {run}"})
    o.patch(f"/tags/{z['id']}", json={"name": f"tscheck-Ham y {run}"})
    first = [h for h in o.get(f"/tags/history?tag_id={z['id']}").json() if h["action"] == "rename"][-1]
    assert o.post(f"/tags/history/{first['id']}/undo").status_code == 409  # newer change first
    last = [h for h in o.get(f"/tags/history?tag_id={z['id']}").json() if h["action"] == "rename"][0]
    o.post(f"/tags/history/{last['id']}/undo")
    t = DB.tags.find_one({"id": z["id"]})
    assert t["name"] == f"tscheck-Ham x {run}" and f"tscheck ham x {run}" not in t["aliases"]
    assert len(o.get("/tags/history?limit=2").json()) == 2 and o.get("/tags/history?skip=1&limit=1").json()[0]["id"] == o.get("/tags/history?limit=2").json()[1]["id"]
    for tid in (y["id"], z["id"], cat["id"]):
        o.post(f"/tags/{tid}/delete", json={"untag": True})
    o.post(f"/tags/{loft['id']}/delete", json={"untag": True})
    o.post(f"/tags/{keep['id']}/delete", json={"untag": True})


def test_c113_usage_counts_and_pictures():
    o = client_for("owner@vvinterio.test")
    c = o.get("/tags/counts").json()
    fc = next(t for t in o.get("/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == "False ceiling")
    assert c[fc["id"]] == DB.tag_usage.count_documents({"tag_id": fc["id"]}) > 0
    u = o.get(f"/tags/{fc['id']}/usage?limit=60").json()
    pics = [x for x in u["examples"] if x["kind"] == "picture"]
    assert u["count"] == c[fc["id"]] and pics and sum(1 for x in pics if x.get("thumb_url")) >= len(pics) // 2


def test_c114_category_filter_and_move_to_category():
    import time
    import uuid
    o, c = client_for("owner@vvinterio.test"), client_for("consultant@vvinterio.test")
    run = uuid.uuid4().hex[:6]
    rooms = [t["id"] for t in o.get("/tags?group=rooms").json()["groups"][0]["tags"]]
    t = o.post("/tags", json={"group": "categories", "name": f"tscheck-Swing {run}", "rooms": rooms[:1]}).json()
    g = o.get("/inspiration/boards?per=1").json()
    assert any(x["value"] == t["id"] and x["name"] == t["name"] for x in g["live"]["category"])  # a new tag is offered at once
    manual = {u["ref_id"] for u in DB.tag_usage.find({"tag_id_seed": "manual"}, {"ref_id": 1})}  # never touch a picture the Owner has set
    b, pid = next((b, x["picture_id"]) for b in DB.boards.find({"mb23": True, "mb23_status": "approved"}, {"code": 1, "mb23_credits": 1})
                  for x in b.get("mb23_credits") or [] if x.get("picture_id") and x["picture_id"] not in manual)
    assert c.post("/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": t["id"]}).status_code == 403
    before = DB.pictures.find_one({"id": pid}, {"_id": 0})
    try:
        assert t["id"] in o.post("/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": t["id"]}).json()["categories"]
        assert DB.pictures.find_one({"id": pid}, {"_id": 0}) == before  # only the tag link is written
        t0 = time.time()
        r = o.get(f"/inspiration/boards?category={t['id']}&per=120").json()
        assert b["code"] in r["order"] and r["counts"]["category"][t["id"]] >= 1 and time.time() - t0 < 5
        o.patch(f"/tags/{t['id']}", json={"name": f"tscheck-Swing seat {run}"})
        assert next(x for x in o.get("/inspiration/boards?per=1").json()["live"]["category"] if x["value"] == t["id"])["name"] == f"tscheck-Swing seat {run}"
        assert any(x["id"] == t["id"] and x["name"] == f"tscheck-Swing seat {run}" for x in o.get(f"/tags/of/picture/{pid}").json())
    finally:
        o.post("/tags/assign", json={"kind": "picture", "ref_id": pid, "tag_id": None})
        o.post(f"/tags/{t['id']}/delete", json={"untag": True})
    assert b["code"] not in o.get(f"/inspiration/boards?category={t['id']}&per=120").json()["order"]



def test_c116_named_fit_styles_are_style_tags():
    o = client_for("owner@vvinterio.test")
    st = {t["name"]: t for t in o.get("/tags?group=styles").json()["groups"][0]["tags"]}
    for sl, name in {"sage-stone": "Sage & Stone", "neutral-minimal": "Neutral Minimalism", "monochrome": "Modern Monochrome", "indian-contemporary": "Contemporary Indian",
                     "new-deco": "Luxury New Deco", "indo-boho": "Indo Boho", "chettinad": "Chettinad Heritage"}.items():
        assert sl.replace("-", " ") in st[name]["aliases"], sl
        assert DB.tag_usage.count_documents({"kind": "fit_card", "field": "style", "value": sl, "tag_id": st[name]["id"]}) > 0, sl



def test_c117_category_coverage_from_item_data():
    import json
    r = json.load(open("/app/memory/product/cat1/migration_report.json"))
    assert r["guard"]["changed"] == [] and {"items", "asset_cards", "fit_cards", "pictures", "fit_cur", "present_sessions"} <= set(r["guard"]["collections"])
    cov = r["category_coverage"]
    assert cov["Bed"]["fit_card.presence"] > 0 and cov["Bed"]["item.family"] > 0 and cov["Wardrobe"]["picture.presence (fit card)"] > 0
    assert r["boards_with_category"]["with_any"] >= 300 and len([n for n in r["boards_with_category"]["facet"].values() if n >= 50]) >= 5
    un = {u["value"] for u in r["unmapped"]}
    assert not un  # C1.19: every family mapped (studio/balcony → rooms)
    for c in ("Coffee table", "Chair", "Console", "Ottoman", "Bench", "Bedside table", "Bath vanity", "Bath mirror", "Soft furnishing"):
        assert cov[c]["item.family"] > 0, c
    o = client_for("owner@vvinterio.test")
    g = o.get("/inspiration/boards?per=1").json()
    names = {x["value"]: x["name"] for x in g["live"]["category"]}
    meaningful = {names[k]: v for k, v in g["counts"]["category"].items() if v >= max(10, g["total"] // 20)}  # TST1: ≥5 % of the live gallery
    assert len(meaningful) >= 5 and {"Crockery", "Sofa", "Wardrobe"} <= set(meaningful), meaningful
    wid = next(k for k, v in names.items() if v == "Wardrobe")
    assert o.get(f"/inspiration/boards?category={wid}&per=1").json()["total"] == g["counts"]["category"][wid]
