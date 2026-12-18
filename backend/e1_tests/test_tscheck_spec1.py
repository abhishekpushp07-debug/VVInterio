# SPEC1 Specific pictures: upload + refusals, rights, inheritance (2 towers × 3 flats), dedupe, hide/restore, edit/bulk, archive/restore, personal homes
import uuid

import pytest
from conftest import client_for
from spec1_helpers import cat, jpg, resolved_ids, room, society, up


@pytest.fixture(scope="module")
def S(owner):
    return society(owner, uuid.uuid4().hex[:6])


def test_upload_many_category_required_room_default_and_refusals(owner, S):
    wardrobe = cat(owner, "Wardrobe")
    tid = S["towers"]["T1"]
    r = owner.post(f"/spec/tower/{tid}/photos", data={"category_id": ""}, files=[("files", ("a.jpg", jpg(1), "image/jpeg"))])
    assert r.status_code == 400 and "category" in r.text.lower()
    big = b"\xff\xd8" + b"0" * (26 * 1024 * 1024)
    res = up(owner, "tower", tid, wardrobe["id"], [("a.jpg", jpg(1), "image/jpeg"), ("b.jpg", jpg(2), "image/jpeg"), ("c.png", jpg(3), "image/png"),
                                                    ("notes.txt", b"hello", "text/plain"), ("huge.jpg", big, "image/jpeg"), ("x.heic", b"\x00\x00\x00 ftypheic", "image/heic")])
    assert len(res["items"]) == 3, res
    why = {x["name"]: x["reason"] for x in res["refused"]}
    assert "not a photo" in why["notes.txt"] and "25 MB" in why["huge.jpg"] and "HEIC" in why["x.heic"] and "JPG" in why["x.heic"]
    first_room = wardrobe["rooms"][0]
    for it in res["items"]:
        assert it["category_id"] == wardrobe["id"] and it["room_id"] == first_room and it["level"] == "any" and it["private"] is False and it["shown_in"] == 3
        assert owner.get(it["thumb"].replace("/api", "", 1)).status_code == 200  # object storage thumbnail
    S["tower_items"] = [x["id"] for x in res["items"]]


def test_rights(owner, designer, consultant, S):
    fid = S["flats"]["T1"]["101"]
    fd = client_for("frontdesk@vvinterio.test")
    bed = cat(owner, "Bed")["id"]
    f = [("files", ("d.jpg", jpg(9), "image/jpeg"))]
    assert consultant.post(f"/spec/flat/{fid}/photos", data={"category_id": bed}, files=f).status_code == 403
    assert fd.post(f"/spec/flat/{fid}/photos", data={"category_id": bed}, files=f).status_code == 403
    import httpx
    assert httpx.post(f"{owner.base_url}spec/flat/{fid}/photos", data={"category_id": bed}, files=f).status_code == 401
    for c in (consultant, fd):
        assert c.get(f"/spec/flat/{fid}").status_code == 200 and c.get(f"/spec/flats/{fid}/resolved").status_code == 200
        assert c.patch(f"/spec/items/{S['tower_items'][0]}", json={"caption": "x"}).status_code == 403
        assert c.post(f"/spec/items/{S['tower_items'][0]}/hide", json={"flats": [fid]}).status_code == 403
        assert c.post(f"/spec/items/{S['tower_items'][0]}/archive").status_code == 403
    r = up(designer, "flat", fid, bed, [("d.jpg", jpg(9), "image/jpeg")])
    assert len(r["items"]) == 1
    S["flat_item"] = r["items"][0]["id"]


def test_inheritance_dedupe_labels(owner, S):
    ceiling = cat(owner, "False ceiling")["id"]
    S["project_item"] = up(owner, "project", S["sid"], ceiling, [("p.jpg", jpg(20), "image/jpeg")])["items"][0]["id"]
    t1, t2 = S["towers"]["T1"], S["towers"]["T2"]
    same = jpg(30)
    S["dup_tower"] = up(owner, "tower", t1, ceiling, [("s.jpg", same, "image/jpeg")])["items"][0]["id"]
    f201 = S["flats"]["T1"]["201"]
    S["dup_flat"] = up(owner, "flat", f201, ceiling, [("s.jpg", same, "image/jpeg")])["items"][0]["id"]
    mismatches = 0
    for code, flats in S["flats"].items():
        for fc, fid in flats.items():
            got = resolved_ids(owner, fid)
            want = {S["project_item"]} | (set(S["tower_items"]) | {S["dup_tower"]} if code == "T1" else set())
            want |= {S["flat_item"]} if fid == S["flats"]["T1"]["101"] else set()
            if fid == f201:
                want = (want - {S["dup_tower"]}) | {S["dup_flat"]}
            mismatches += got.keys() != want
            assert got[S["project_item"]]["from"].startswith("From project tscheck-spec1-")
    assert mismatches == 0  # Q-1361
    r201 = resolved_ids(owner, f201)
    assert r201[S["dup_flat"]]["from"] == "From this flat" and S["dup_tower"] not in r201
    assert resolved_ids(owner, S["flats"]["T1"]["301"])[S["tower_items"][0]]["from"] == "From tower T1"
    assert S["tower_items"][0] not in resolved_ids(owner, S["flats"]["T2"]["101"])
    g = owner.get(f"/spec/flats/{S['flats']['T1']['101']}/resolved").json()
    assert g["count"] == 6 and [x["category"] for x in g["groups"]] == sorted([x["category"] for x in g["groups"]], key=lambda n: cat(owner, n)["order"])
    assert all(r["room"] and r["items"] for x in g["groups"] for r in x["rooms"])


def test_hide_from_flats_and_restore(owner, S):
    iid, t1 = S["tower_items"][0], S["flats"]["T1"]
    r = owner.post(f"/spec/items/{iid}/hide", json={"flats": [t1["101"], t1["201"]]})
    assert r.status_code == 200 and r.json()["shown_in"] == 1 and r.json()["total"] == 3
    marks = {f["code"]: f["hidden"] for g in r.json()["towers"] for f in g["flats"]}
    assert marks == {"101": True, "201": True, "301": False}
    assert iid not in resolved_ids(owner, t1["101"]) and iid not in resolved_ids(owner, t1["201"]) and iid in resolved_ids(owner, t1["301"])
    flat = owner.get(f"/spec/flat/{t1['101']}").json()
    assert next(x for x in flat["inherited"] if x["id"] == iid)["hidden"] is True
    assert owner.post(f"/spec/items/{iid}/hide", json={"flats": [S["flats"]["T2"]["101"]]}).status_code == 400  # not in this tower
    r = owner.post(f"/spec/items/{iid}/hide", json={"flats": [t1["101"]], "hidden": False})
    assert r.json()["shown_in"] == 2 and iid in resolved_ids(owner, t1["101"])
    p = owner.get(f"/spec/items/{S['project_item']}/flats").json()
    assert p["total"] == 6 and [g["tower"] for g in p["towers"]] == ["Tower T1", "Tower T2"]


def test_edit_bulk_private(owner, S):
    bed, kids = cat(owner, "Bed")["id"], room(owner, "Kids room")["id"]
    iid = S["tower_items"][1]
    r = owner.patch(f"/spec/items/{iid}", json={"category_id": bed, "room_id": kids, "caption": "tscheck caption", "level": "luxe", "private": True})
    assert r.status_code == 200 and r.json()["category"] == "Bed" and r.json()["room"] == "Kids room" and r.json()["private"] is True
    x = resolved_ids(owner, S["flats"]["T1"]["301"])[iid]
    assert (x["category"], x["room"], x["level_label"], x["caption"]) == ("Bed", "Kids room", "Luxe", "tscheck caption")
    assert owner.patch(f"/spec/items/{iid}", json={"level": "gold"}).status_code == 400
    sofa = cat(owner, "Sofa")
    r = owner.post("/spec/items/bulk", json={"ids": S["tower_items"], "category_id": sofa["id"], "level": "modern"})
    assert r.status_code == 200 and all(i["category_id"] == sofa["id"] and i["room_id"] == sofa["rooms"][0] and i["level"] == "modern" for i in r.json()["items"])


def test_archive_restore(owner, S):
    iid = S["project_item"]
    assert owner.post(f"/spec/items/{iid}/archive").status_code == 200
    assert all(iid not in resolved_ids(owner, f) for fl in S["flats"].values() for f in fl.values())
    page = owner.get(f"/spec/project/{S['sid']}").json()
    assert iid in [x["id"] for x in page["archived"]] and iid not in [x["id"] for x in page["items"]]
    assert owner.post(f"/spec/items/{iid}/restore").status_code == 200
    assert all(iid in resolved_ids(owner, f) for fl in S["flats"].values() for f in fl.values())
    assert owner.post(f"/spec/items/{iid}/restore").status_code == 409


def test_personal_home_only_itself(owner):
    homes = owner.get("/sim/societies/personal-homes").json()["towers"]
    tid = homes[0]["id"]
    bed = cat(owner, "Bed")["id"]
    assert owner.post(f"/spec/tower/{tid}/photos", data={"category_id": bed}, files=[("files", ("a.jpg", jpg(5), "image/jpeg"))]).status_code == 400
    r = owner.post(f"/sim/towers/{tid}/flats", json={"code": f"tscheck-home-{uuid.uuid4().hex[:4]}", "rooms": [{"tab": "master", "name": "Master bedroom", "L": 12, "W": 12}]})
    assert r.status_code == 200, r.text
    h1 = r.json()["id"]
    item = up(owner, "flat", h1, bed, [("h.jpg", jpg(6), "image/jpeg")])["items"][0]
    got = resolved_ids(owner, h1)
    assert list(got) == [item["id"]] and got[item["id"]]["from"] == "From this home"
    others = [f["id"] for f in owner.get(f"/sim/towers/{tid}").json()["flats"] if f["id"] != h1][:3]
    assert all(item["id"] not in resolved_ids(owner, f) for f in others)
    owner.post(f"/spec/items/{item['id']}/archive")


def test_guard_report():
    import json
    g = json.load(open("/app/memory/product/spec1/guard.json"))
    assert g["changed"] == [] and {"films", "film_links", "tour_links", "plan_files", "present_sessions", "fit_layouts", "fit_cards", "units", "placements"} <= set(g["collections"])
    assert list(g["resolved_counts"].values()) == [4, 4, 4, 1, 1, 1]  # T1: 3 tower + project + flat 101's own, one hidden from 101; T2: the project item
