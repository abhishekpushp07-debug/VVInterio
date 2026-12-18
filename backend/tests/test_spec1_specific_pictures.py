# SPEC1 Specific pictures (T1 regression, public URL): upload/refusals, inheritance, dedupe, hide/restore, edit/bulk, archive, homes, rights; C1.19 CAT1 tags
import io
import json
import os
import uuid

import pytest
import requests
from PIL import Image

BASE = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
API = BASE.rstrip("/") + "/api"
PW = "VVstudio#2026"
ROOMS = [{"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]


def jpg(seed):
    b = io.BytesIO()
    Image.new("RGB", (64, 48), ((seed * 37) % 255, (seed * 91) % 255, (seed * 13) % 255)).save(b, "JPEG")
    return b.getvalue()


def sess(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return sess("owner@vvinterio.test")


@pytest.fixture(scope="module")
def cats(owner):
    return {t["name"]: t for t in owner.get(f"{API}/tags?group=categories").json()["groups"][0]["tags"]}


@pytest.fixture(scope="module")
def S(owner):
    r = owner.post(f"{API}/sim/societies", json={"name": f"tscheck-t1spec-{uuid.uuid4().hex[:6]}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    assert owner.post(f"{API}/sim/societies/{sid}/towers", json={"names": "T1-T2"}).status_code == 200
    tw = {t["code"]: t["id"] for t in owner.get(f"{API}/sim/societies/{sid}").json()["towers"]}
    fl = {}
    for code, tid in tw.items():
        for f in ("101", "201", "301"):
            r = owner.post(f"{API}/sim/towers/{tid}/flats", json={"code": f, "rooms": ROOMS})
            assert r.status_code == 200, r.text
            fl.setdefault(code, {})[f] = r.json()["id"]
    return {"sid": sid, "towers": tw, "flats": fl, "items": []}


def up(s, kind, pid, cid, files, **form):
    r = s.post(f"{API}/spec/{kind}/{pid}/photos", data={"category_id": cid, **form}, files=[("files", f) for f in files])
    assert r.status_code == 200, r.text
    return r.json()


def resolved(s, fid):
    r = s.get(f"{API}/spec/flats/{fid}/resolved")
    assert r.status_code == 200, r.text
    return {x["id"]: x for g in r.json()["groups"] for rr in g["rooms"] for x in rr["items"]}


# Upload: refusals, category required, room default, thumb
def test_upload_refusals_and_defaults(owner, cats, S):
    tid = S["towers"]["T1"]
    r = owner.post(f"{API}/spec/tower/{tid}/photos", data={"category_id": ""}, files=[("files", ("a.jpg", jpg(1), "image/jpeg"))])
    assert r.status_code == 400 and "Choose a category" in r.text
    big = b"\xff\xd8" + b"0" * (26 * 1024 * 1024)
    res = up(owner, "tower", tid, cats["Wardrobe"]["id"], [("a.jpg", jpg(101), "image/jpeg"), ("b.jpg", jpg(102), "image/jpeg"),
             ("n.txt", b"hi", "text/plain"), ("huge.jpg", big, "image/jpeg"), ("x.heic", b"\x00\x00\x00 ftypheic", "image/heic")])
    assert len(res["items"]) == 2
    why = {x["name"]: x["reason"] for x in res["refused"]}
    assert set(why) == {"n.txt", "huge.jpg", "x.heic"}
    assert "HEIC" in why["x.heic"] and "JPG" in why["x.heic"] and "25 MB" in why["huge.jpg"]
    for it in res["items"]:
        assert it["room_id"] == cats["Wardrobe"]["rooms"][0] and it["private"] is False and it["shown_in"] == 3
        assert owner.get(BASE.rstrip("/") + it["thumb"]).status_code == 200
    S["items"] += [x["id"] for x in res["items"]]
    S["tower_items"] = [x["id"] for x in res["items"]]


def test_upload_validation(owner, cats, S):
    tid = S["towers"]["T1"]
    f = [("files", ("a.jpg", jpg(5), "image/jpeg"))]
    assert owner.post(f"{API}/spec/tower/{tid}/photos", data={"category_id": cats["Bed"]["id"], "level": "gold"}, files=f).status_code == 400
    assert owner.post(f"{API}/spec/tower/nope/photos", data={"category_id": cats["Bed"]["id"]}, files=f).status_code == 404
    assert owner.post(f"{API}/spec/tower/{tid}/photos", data={"category_id": cats["Bed"]["id"], "room_id": "bad-room"}, files=f).status_code == 400
    r = owner.post(f"{API}/spec/tower/{tid}/photos", data={"category_id": cats["Bed"]["id"], "caption": "x" * 201}, files=f)
    assert r.status_code in (400, 422)


# Inheritance + dedupe + labels
def test_inheritance(owner, cats, S):
    fc = cats["False ceiling"]["id"]
    pi = up(owner, "project", S["sid"], fc, [("p.jpg", jpg(120), "image/jpeg")])["items"][0]["id"]
    same = jpg(130)
    dt = up(owner, "tower", S["towers"]["T1"], fc, [("s.jpg", same, "image/jpeg")])["items"][0]["id"]
    f201 = S["flats"]["T1"]["201"]
    df = up(owner, "flat", f201, fc, [("s.jpg", same, "image/jpeg")])["items"][0]["id"]
    S["items"] += [pi, dt, df]
    S.update(project_item=pi, dup_tower=dt, dup_flat=df)
    for code, flats in S["flats"].items():
        for fcode, fid in flats.items():
            got = resolved(owner, fid)
            assert pi in got and got[pi]["from"].startswith("From project tscheck-t1spec")
            for t in S["tower_items"]:
                assert (t in got) == (code == "T1")
                if code == "T1":
                    assert got[t]["from"] == "From tower T1"
            if fid == f201:
                assert df in got and dt not in got and got[df]["from"] == "From this flat"
            elif code == "T1":
                assert dt in got and df not in got
    assert owner.get(f"{API}/spec/items/{pi}/flats").json()["total"] == 6


# Hide / restore + scope
def test_hide_restore(owner, S):
    it = S["tower_items"][0]
    f101, f201 = S["flats"]["T1"]["101"], S["flats"]["T1"]["201"]
    r = owner.post(f"{API}/spec/items/{it}/hide", json={"flats": [f101, f201], "hidden": True})
    assert r.status_code == 200
    d = r.json()
    assert d["total"] == 3 and d["shown_in"] == 1
    marks = {f["code"]: f["hidden"] for t in d["towers"] for f in t["flats"]}
    assert marks == {"101": True, "201": True, "301": False}
    assert it not in resolved(owner, f101) and it in resolved(owner, S["flats"]["T1"]["301"])
    assert owner.post(f"{API}/spec/items/{it}/hide", json={"flats": [S["flats"]["T2"]["101"]]}).status_code == 400
    assert owner.post(f"{API}/spec/items/{it}/hide", json={"flats": [f101, f201], "hidden": False}).json()["shown_in"] == 3
    assert it in resolved(owner, f101)
    assert owner.get(f"{API}/spec/items/{it}/flats").json()["shown_in"] == 3


# Probe: hiding the tower copy of a photo that the project also has — does the same photo come back via the project?
def test_hide_dedupe_leak_probe(owner, cats, S):
    same = jpg(140)
    fc = cats["Lighting"]["id"]
    p = up(owner, "project", S["sid"], fc, [("l.jpg", same, "image/jpeg")])["items"][0]["id"]
    t = up(owner, "tower", S["towers"]["T1"], fc, [("l.jpg", same, "image/jpeg")])["items"][0]["id"]
    S["items"] += [p, t]
    f = S["flats"]["T1"]["301"]
    got = resolved(owner, f)
    assert t in got and p not in got  # tower wins
    owner.post(f"{API}/spec/items/{t}/hide", json={"flats": [f]})
    got = resolved(owner, f)
    S["leak"] = p in got
    assert not S["leak"]  # a hide hides the photo in that flat (iteration_84)
    flat = owner.get(f"{API}/spec/flat/{f}").json()
    assert next(x for x in flat["inherited"] if x["id"] == t)["hidden"] is True and p not in [x["id"] for x in flat["inherited"]]


# Edit / bulk / archive / restore
def test_edit_bulk_archive(owner, cats, S):
    it = S["tower_items"][0]
    bed = cats["Bed"]
    r = owner.patch(f"{API}/spec/items/{it}", json={"category_id": bed["id"], "level": "luxe", "caption": "TEST cap", "private": True})
    assert r.status_code == 200
    x = r.json()
    assert x["category"] == "Bed" and x["room_id"] == bed["rooms"][0] and x["level_label"] == "Luxe" and x["private"] is True
    got = resolved(owner, S["flats"]["T1"]["301"])[it]
    assert got["category"] == "Bed" and got["caption"] == "TEST cap"
    r = owner.post(f"{API}/spec/items/bulk", json={"ids": S["tower_items"], "category_id": cats["Wardrobe"]["id"], "level": "modern"})
    assert r.status_code == 200 and all(i["category"] == "Wardrobe" and i["level"] == "modern" for i in r.json()["items"])
    assert owner.post(f"{API}/spec/items/{it}/restore").status_code == 409
    assert owner.post(f"{API}/spec/items/{it}/archive").status_code == 200
    assert it not in resolved(owner, S["flats"]["T1"]["301"])
    pl = owner.get(f"{API}/spec/tower/{S['towers']['T1']}").json()
    assert it in [a["id"] for a in pl["archived"]] and it not in [a["id"] for a in pl["items"]]
    assert owner.post(f"{API}/spec/items/{it}/restore").status_code == 200
    assert it in resolved(owner, S["flats"]["T1"]["301"])


def test_bulk_bad_id_atomicity_probe(owner, cats, S):
    it = S["tower_items"][1]
    r = owner.post(f"{API}/spec/items/bulk", json={"ids": [it, "sp-doesnotexist"], "level": "minimal"})
    lvl = next(x for x in owner.get(f"{API}/spec/tower/{S['towers']['T1']}").json()["items"] if x["id"] == it)["level"]
    print("BULK bad id status", r.status_code, "first item level now", lvl)
    assert r.status_code == 404 and lvl != "minimal"  # nothing written when an id is bad (iteration_84)
    assert owner.post(f"{API}/spec/items/{it}/archive").status_code == 200
    assert owner.patch(f"{API}/spec/items/{it}", json={"caption": "x"}).status_code == 409
    assert owner.post(f"{API}/spec/items/{it}/hide", json={"flats": [S["flats"]["T1"]["101"]]}).status_code == 409
    assert owner.post("/".join([API, "spec/items/bulk"]), json={"ids": [it], "level": "luxe"}).status_code == 404
    assert owner.post(f"{API}/spec/items/{it}/restore").status_code == 200


# Flat page payload: inherited list
def test_flat_page_inherited(owner, S):
    d = owner.get(f"{API}/spec/flat/{S['flats']['T1']['201']}").json()
    assert all(x["place_kind"] != "flat" for x in d["inherited"]) and S["dup_flat"] in [x["id"] for x in d["items"]]


# Independent homes
def test_personal_homes(owner, cats):
    homes = owner.get(f"{API}/sim/societies/personal-homes").json()["towers"]
    tid = homes[0]["id"]
    bed = cats["Bed"]["id"]
    f = [("files", ("a.jpg", jpg(150), "image/jpeg"))]
    assert owner.post(f"{API}/spec/tower/{tid}/photos", data={"category_id": bed}, files=f).status_code == 400
    assert owner.post(f"{API}/spec/project/personal-homes/photos", data={"category_id": bed}, files=f).status_code == 400
    r = owner.post(f"{API}/sim/towers/{tid}/flats", json={"code": f"tscheck-home-{uuid.uuid4().hex[:4]}", "rooms": ROOMS})
    assert r.status_code == 200, r.text
    h = r.json()["id"]
    it = up(owner, "flat", h, bed, [("h.jpg", jpg(151), "image/jpeg")])["items"][0]
    got = resolved(owner, h)
    assert list(got) == [it["id"]] and got[it["id"]]["from"] == "From this home"
    others = [x["id"] for x in owner.get(f"{API}/sim/towers/{tid}").json()["flats"] if x["id"] != h][:2]
    assert all(it["id"] not in resolved(owner, o) for o in others)
    owner.post(f"{API}/spec/items/{it['id']}/archive")


# Rights
@pytest.mark.parametrize("email", ["consultant@vvinterio.test", "frontdesk@vvinterio.test"])
def test_rights_readonly(email, cats, S):
    s = sess(email)
    fid = S["flats"]["T1"]["101"]
    it = S["tower_items"][1]
    f = [("files", ("d.jpg", jpg(9), "image/jpeg"))]
    assert s.post(f"{API}/spec/flat/{fid}/photos", data={"category_id": cats["Bed"]["id"]}, files=f).status_code == 403
    assert s.patch(f"{API}/spec/items/{it}", json={"caption": "x"}).status_code == 403
    assert s.post(f"{API}/spec/items/{it}/hide", json={"flats": [fid]}).status_code == 403
    assert s.post(f"{API}/spec/items/{it}/archive").status_code == 403
    assert s.post(f"{API}/spec/items/bulk", json={"ids": [it], "level": "luxe"}).status_code == 403
    g = s.get(f"{API}/spec/tower/{S['towers']['T1']}")
    assert g.status_code == 200 and g.json()["can_edit"] is False
    assert s.get(f"{API}/spec/flats/{fid}/resolved").status_code == 200


def test_designer_can_write_and_signed_out(cats, S):
    d = sess("designer@vvinterio.test")
    fid = S["flats"]["T2"]["301"]
    r = up(d, "flat", fid, cats["Bed"]["id"], [("d.jpg", jpg(160), "image/jpeg")])
    S["items"].append(r["items"][0]["id"])
    assert d.patch(f"{API}/spec/items/{r['items'][0]['id']}", json={"caption": "TEST d"}).status_code == 200
    assert requests.post(f"{API}/spec/flat/{fid}/photos", data={"category_id": cats["Bed"]["id"]}, files=[("files", ("d.jpg", jpg(1), "image/jpeg"))]).status_code == 401
    assert requests.get(f"{API}/spec/flats/{fid}/resolved").status_code == 401


# C1.19 CAT1 tags
def test_cat1_c119(owner, cats):
    assert owner.get(f"{API}/tags/unmapped").json() == []
    ig = owner.get(f"{API}/tags/ignored").json()
    reasons = [x["reason"] for x in ig]
    assert len(ig) == 22 and reasons.count("Ignored: internal design ids") == 15
    media = {x["value"] for x in ig if x["reason"].startswith("Ignored: media types")}
    assert media == {"picture", "pano", "document", "film", "model", "plan", "walkthrough"}
    for n in ("Coffee table", "Chair", "Console", "Ottoman", "Bench", "Bedside table", "Bath vanity", "Bath mirror", "Soft furnishing"):
        assert n in cats
    rooms = [t["name"] for t in owner.get(f"{API}/tags?group=rooms").json()["groups"][0]["tags"]]
    assert "Studio" in rooms


def test_guard():
    g = json.load(open("/app/memory/product/spec1/guard.json"))
    assert g["changed"] == [] and len(g["collections"]) == 24


def test_cleanup_archive(owner, S):
    for i in S["items"]:
        owner.post(f"{API}/spec/items/{i}/archive")
    print("ARCHIVED", len(S["items"]), "SOCIETY", S["sid"])
