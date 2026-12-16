# Cycle 6 iteration 13: retest of iteration-12 fixes (regex search, undo lock after style switch, item favourite state, fits scope, revoke 404, similar filter, roles 403, apply_rooms, TV paired)
import os
import time
import urllib.parse
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
from smoke_api import call, login

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
SFX = str(int(time.time()) % 100000).zfill(5)
GM = "dcd379aacebe"
CREATED = []


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "publisher", "estimator")}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for fid in CREATED:
        db.present_sessions.delete_many({"family_id": fid})
        db.projects.delete_one({"id": fid, "kind": "family"})


def mk(tok, name, mobile, label="C-1102", site=GM):
    u = db.units.find_one({"label": label, "site_id": site})
    s, f = call("POST", "/families", {"name": name, "mobile": mobile, "unit_id": u["id"], "brief": "Warm wood"}, tok["consultant"])
    assert s == 200, f
    CREATED.append(f["id"])
    return f


def ver(tok, fid):
    return call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]["version"]


def op(tok, fid, body):
    return call("PATCH", f"/families/{fid}/selection", {"version": ver(tok, fid), **body}, tok["consultant"])


@pytest.fixture(scope="module")
def fam(tok):
    return mk(tok, "TEST Thirteen", "93" + SFX + "131")


# WoA search regex special chars
@pytest.mark.parametrize("q", ["sofa(", "[", "*", "a+?", "\\"])
def test_search_special_chars(tok, q):
    s, d = call("GET", "/woa/items?q=" + urllib.parse.quote(q), token=tok["consultant"])
    assert s == 200, d
    assert isinstance(d["count"], int)


def test_search_literal_match(tok):
    s, d = call("GET", "/woa/items?q=sofa", token=tok["consultant"])
    assert s == 200 and d["count"] > 0


# Undo last after switching style -> Nothing to undo
def test_undo_locked_after_style_switch(tok, fam):
    fid = fam["id"]
    assert op(tok, fid, {"op": "choose", "style_id": "minimal-1"})[0] == 200
    cu = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    done = False
    for room in cu["rooms"]:
        for l in room["lines"]:
            if l["retained"] or done:
                continue
            alts = call("GET", f"/families/{fid}/customise/alternatives?room_id={room['room_id']}&slot_id={l['slot_id']}", token=tok["consultant"])[1]
            alt = next((i for i in alts["items"] if i["key"] != (l["item"] or {}).get("key")), None)
            if alt and op(tok, fid, {"op": "swap", "room_id": room["room_id"], "slot_id": l["slot_id"], "item_key": alt["key"]})[0] == 200:
                assert op(tok, fid, {"op": "restore", "room_id": room["room_id"], "slot_id": l["slot_id"]})[0] == 200
                done = True
    assert done
    assert op(tok, fid, {"op": "choose", "style_id": "modern-1"})[0] == 200
    before = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    s, r = op(tok, fid, {"op": "undo_last"})
    assert s == 400 and "Nothing to undo" in str(r)
    after = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    keys = lambda c: sorted((l["slot_id"], (l["item"] or {}).get("key")) for r in c["rooms"] for l in r["lines"])  # noqa: E731
    assert keys(before) == keys(after)


# Item detail favourite state (family + guest)
def test_item_favourite_state_family(tok, fam):
    fid = fam["id"]
    key = db.items.find_one({"status": {"$ne": "draft"}, "approved_themes": {"$ne": []}, "category_retired": {"$ne": True}}, {"key": 1})["key"]
    path = f"/woa/items/{urllib.parse.quote(key)}?family_id={fid}"
    assert call("GET", path, token=tok["consultant"])[1]["favourite"] is False
    assert op(tok, fid, {"op": "fav_add", "item_key": key})[0] == 200
    assert call("GET", path, token=tok["consultant"])[1]["favourite"] is True
    g = call("GET", "/woa/items?family_id=" + fid + "&limit=2000", token=tok["consultant"])[1]
    assert any(i["key"] == key and i["favourite"] for i in g["items"]) or g["count"] > 2000


def test_item_favourite_state_guest(tok):
    key = db.items.find_one({"status": {"$ne": "draft"}, "approved_themes": {"$ne": []}}, {"key": 1}, skip=5)["key"]
    t = tok["owner"]
    path = f"/woa/items/{urllib.parse.quote(key)}"
    start = call("GET", path, token=t)[1]["favourite"]
    on = call("POST", "/woa/guest", {"item_key": key}, t)[1]["favourite"]
    assert call("GET", path, token=t)[1]["favourite"] is on and on != start
    call("POST", "/woa/guest", {"item_key": key}, t)  # restore
    assert call("GET", path, token=t)[1]["favourite"] is start


# Fits only for in-scope rooms (balcony deferred)
def test_fits_excludes_deferred_balcony(tok):
    f = mk(tok, "TEST Fits", "93" + SFX + "132")
    bal = next((r for r in f["flats"][0]["rooms"] if r["area_type"] == "balcony"), None)
    if not bal:
        pytest.skip("no balcony")
    assert op(tok, f["id"], {"op": "choose", "style_id": "minimal-1"})[0] == 200
    d1 = call("GET", f"/woa/items?category=balcony&family_id={f['id']}&limit=500", token=tok["consultant"])[1]
    call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": f["flats"][0]["unit_id"], "room_id": bal["room_id"], "scope": "deferred"}, tok["consultant"])
    d2 = call("GET", f"/woa/items?category=balcony&family_id={f['id']}&limit=500", token=tok["consultant"])[1]
    print("fits before", sum(i["fits"] for i in d1["items"]), "after", sum(i["fits"] for i in d2["items"]))
    assert d2["count"] > 0 and not any(i["fits"] for i in d2["items"])


# Share revoke unknown token
def test_revoke_unknown_404(tok, fam):
    s, r = call("DELETE", f"/families/{fam['id']}/favourites/share/nope-{SFX}", token=tok["consultant"])
    assert s == 404


# Similar excludes draft/retired
def test_similar_excludes_draft_retired(tok):
    bad = {x["key"] for x in db.items.find({"$or": [{"status": "draft"}, {"category_retired": True}]}, {"key": 1})}
    fams = {x["family"] for x in db.items.find({"key": {"$in": list(bad)}}, {"family": 1})}
    checked = 0
    for fa in list(fams)[:6]:
        it = db.items.find_one({"family": fa, "key": {"$in": list(bad)}, "approved_themes": {"$ne": []}}, {"key": 1})
        if not it:
            continue
        s, d = call("GET", f"/woa/items/{urllib.parse.quote(it['key'])}", token=tok["consultant"])
        assert s == 200
        assert not ({x["key"] for x in d["similar"]} & bad)
        checked += 1
    print("families checked", checked)


# Roles: family_id 403 for publisher / estimator
@pytest.mark.parametrize("role", ["publisher", "estimator"])
def test_family_id_forbidden(tok, fam, role):
    key = db.items.find_one({"status": {"$ne": "draft"}, "approved_themes": {"$ne": []}}, {"key": 1})["key"]
    assert call("GET", f"/woa/items?family_id={fam['id']}", token=tok[role])[0] == 403
    assert call("GET", f"/woa/items/{urllib.parse.quote(key)}?family_id={fam['id']}", token=tok[role])[0] == 403
    assert call("GET", "/woa/items", token=tok[role])[0] == 200


# apply_rooms validates each room's alternatives
def test_apply_rooms_rejects_unapproved(tok, fam):
    fid = fam["id"]
    cu = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    theme = cu["chosen"]["theme"] if cu.get("chosen") else "modern"
    room = next(r for r in cu["rooms"] if r["lines"])
    l = next(x for x in room["lines"] if not x["retained"])
    fam_code = db.items.find_one({"key": l["item"]["key"]}, {"family": 1})["family"] if l.get("item") else None
    # QA1 (stale after PRES3): every non-draft item is offered ("More from our library"), so the rejected case is a draft item
    bad = db.items.find_one({"family": fam_code, "status": "draft"}, {"key": 1}) if fam_code else None
    if not bad:
        pytest.skip("no unapproved item in that family")
    pv = op(tok, fid, {"op": "apply_rooms", "item_key": bad["key"]})[1]
    rooms = list({x["room_id"] for x in pv.get("rooms", [])})
    if not rooms:
        pytest.skip("no candidate rooms")
    s, r = op(tok, fid, {"op": "apply_rooms", "item_key": bad["key"], "rooms": rooms, "confirm": True})
    assert s == 400 and "approved" in str(r)


# TV claim sets tv_paired_at
def test_tv_paired_at(tok, fam):
    p = call("POST", f"/families/{fam['id']}/present", token=tok["consultant"])[1]
    before = call("GET", f"/present/{p['id']}", token=tok["consultant"])[1].get("tv_paired_at")
    code = call("POST", f"/present/{p['id']}/tv", token=tok["consultant"])[1]["code"]
    s, t = call("POST", "/public/tv/claim", {"code": code})
    assert s == 200 and t["token"]
    after = call("GET", f"/present/{p['id']}", token=tok["consultant"])[1].get("tv_paired_at")
    assert after and after != before
    call("POST", f"/present/{p['id']}/tv/end", token=tok["consultant"])
    assert call("GET", f"/public/tv/state?token={t['token']}")[0] == 410
    call("POST", f"/present/{p['id']}/end", token=tok["consultant"])
