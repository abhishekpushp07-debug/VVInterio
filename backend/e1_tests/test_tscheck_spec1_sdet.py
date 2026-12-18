# SDET SPEC1 — independent checks per acceptance criterion
import uuid

import httpx
import pytest
from conftest import client_for
from spec1_helpers import cat, jpg, resolved_ids, room, society, up


@pytest.fixture(scope="module")
def S(owner):
    return society(owner, "sdet-" + uuid.uuid4().hex[:6])


def test_jrn960_961_tower_upload_inheritance(owner, S):
    w = cat(owner, "Wardrobe")
    res = up(owner, "tower", S["towers"]["T1"], w["id"], [(f"{i}.jpg", jpg(100 + i), "image/jpeg") for i in range(3)])
    assert len(res["items"]) == 3 and all(x["shown_in"] == 3 and x["private"] is False for x in res["items"])
    S["t"] = [x["id"] for x in res["items"]]
    for fid in S["flats"]["T1"].values():
        got = resolved_ids(owner, fid)
        assert all(got[i]["from"] == "From tower T1" and got[i]["category"] == "Wardrobe" for i in S["t"])
    for fid in S["flats"]["T2"].values():
        assert not set(S["t"]) & set(resolved_ids(owner, fid))


def test_jrn962_963_project_and_dedupe(owner, S):
    fc = cat(owner, "False ceiling")["id"]
    p = up(owner, "project", S["sid"], fc, [("p.jpg", jpg(200), "image/jpeg")])["items"][0]["id"]
    S["p"] = p
    for fl in S["flats"].values():
        for fid in fl.values():
            assert resolved_ids(owner, fid)[p]["from"].startswith("From project")
    same = jpg(201)
    dt = up(owner, "tower", S["towers"]["T1"], fc, [("s.jpg", same, "image/jpeg")])["items"][0]["id"]
    f = S["flats"]["T1"]["301"]
    df = up(owner, "flat", f, fc, [("s.jpg", same, "image/jpeg")])["items"][0]["id"]
    got = resolved_ids(owner, f)
    assert dt not in got and got[df]["from"] == "From this flat"


def test_jrn964_965_hide_restore_no_project_leak(owner, S):
    t1 = S["flats"]["T1"]
    same = jpg(300)
    bed = cat(owner, "Bed")["id"]
    ti = up(owner, "tower", S["towers"]["T1"], bed, [("h.jpg", same, "image/jpeg")])["items"][0]["id"]
    r = owner.post(f"/spec/items/{ti}/hide", json={"flats": [t1["101"], t1["201"]]})
    assert r.status_code == 200 and r.json()["shown_in"] == 1
    pi = up(owner, "project", S["sid"], bed, [("h.jpg", same, "image/jpeg")])["items"][0]["id"]
    for code in ("101", "201"):
        got = resolved_ids(owner, t1[code])
        assert ti not in got and pi not in got, f"identical project copy reappeared in hidden flat {code}"
    assert ti in resolved_ids(owner, t1["301"]) or pi in resolved_ids(owner, t1["301"])
    assert pi in resolved_ids(owner, S["flats"]["T2"]["101"])
    owner.post(f"/spec/items/{ti}/hide", json={"flats": [t1["101"]], "hidden": False})
    got = resolved_ids(owner, t1["101"])
    assert ti in got or pi in got


def test_jrn966_968_edit_archive(owner, S):
    iid = S["t"][0]
    r = owner.patch(f"/spec/items/{iid}", json={"category_id": cat(owner, "Bed")["id"], "room_id": room(owner, "Kids room")["id"]})
    assert r.status_code == 200
    for fid in S["flats"]["T1"].values():
        x = resolved_ids(owner, fid)[iid]
        assert (x["category"], x["room"]) == ("Bed", "Kids room")
    assert owner.post(f"/spec/items/{iid}/archive").status_code == 200
    assert all(iid not in resolved_ids(owner, f) for f in S["flats"]["T1"].values())
    assert owner.post(f"/spec/items/{iid}/restore").status_code == 200
    assert all(iid in resolved_ids(owner, f) for f in S["flats"]["T1"].values())


def test_jrn967_bad_files(owner, S):
    res = up(owner, "flat", S["flats"]["T2"]["201"], cat(owner, "Bed")["id"], [
        ("ok.jpg", jpg(400), "image/jpeg"), ("n.txt", b"hi", "text/plain"),
        ("big.jpg", b"\xff\xd8" + b"0" * (26 * 1024 * 1024), "image/jpeg"), ("i.heic", b"\x00\x00\x00 ftypheic", "image/heic")])
    assert len(res["items"]) == 1
    why = {x["name"]: x["reason"] for x in res["refused"]}
    assert set(why) == {"n.txt", "big.jpg", "i.heic"} and "JPG" in why["i.heic"], why


def test_jrn969_independent_home(owner):
    tid = owner.get("/sim/societies/personal-homes").json()["towers"][0]["id"]
    h = owner.post(f"/sim/towers/{tid}/flats", json={"code": f"tscheck-home-{uuid.uuid4().hex[:4]}", "rooms": [{"tab": "master", "name": "Master bedroom", "L": 12, "W": 12}]}).json()["id"]
    it = up(owner, "flat", h, cat(owner, "Bed")["id"], [("h.jpg", jpg(500), "image/jpeg")])["items"][0]["id"]
    assert resolved_ids(owner, h)[it]["from"] == "From this home"
    others = [f["id"] for f in owner.get(f"/sim/towers/{tid}").json()["flats"] if f["id"] != h][:3]
    assert all(it not in resolved_ids(owner, f) for f in others)


def test_jrn970_rights(owner, consultant, S):
    fid = S["flats"]["T1"]["101"]
    fd = client_for("frontdesk@vvinterio.test")
    f = [("files", ("d.jpg", jpg(600), "image/jpeg"))]
    bed = cat(owner, "Bed")["id"]
    for c in (consultant, fd):
        assert c.post(f"/spec/flat/{fid}/photos", data={"category_id": bed}, files=f).status_code == 403
        assert c.patch(f"/spec/items/{S['t'][1]}", json={"caption": "x"}).status_code == 403
        assert c.get(f"/spec/flats/{fid}/resolved").status_code == 200
    assert httpx.get(f"{owner.base_url}spec/flats/{fid}/resolved").status_code == 401
