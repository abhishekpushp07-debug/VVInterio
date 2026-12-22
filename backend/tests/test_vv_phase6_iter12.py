# Cycle 6 iteration 12: extra edge cases for InDesign / Customise / WoA (penthouse draft, stale 409, retained, carry-over, share, report, regex search)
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
GM, AR = "dcd379aacebe", "5c38b20e89f9"
CREATED = []


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


def mk(tok, name, mobile, label, site, brief="Warm wood, calm linen"):
    u = db.units.find_one({"label": label, "site_id": site})
    s, f = call("POST", "/families", {"name": name, "mobile": mobile, "unit_id": u["id"], "brief": brief}, tok["consultant"])
    assert s == 200, f
    CREATED.append(f["id"])
    return f


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for fid in CREATED:
        db.projects.delete_one({"id": fid, "kind": "family"})


def ver(tok, fid):
    return call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]["version"]


def op(tok, fid, body):
    return call("PATCH", f"/families/{fid}/selection", {"version": ver(tok, fid), **body}, tok["consultant"])


@pytest.fixture(scope="module")
def fam(tok):
    f = mk(tok, "TEST Twelve", "94" + SFX + "121", "C-1102", GM)
    liv = next(r for r in f["flats"][0]["rooms"] if r["area_type"] == "living")
    call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": f["flats"][0]["unit_id"], "room_id": liv["room_id"], "retained": "Sofa"}, tok["consultant"])
    return {**f, "living": liv["room_id"]}


# JRN-219 penthouse draft style
def test_penthouse_champagne_preparing(tok):
    f = mk(tok, "TEST PH", "94" + SFX + "122", "A-1801", GM)
    s, d = call("GET", f"/families/{f['id']}/indesign?theme=royal", token=tok["consultant"])
    assert s == 200
    # QA1 (stale after HOT1 JRN-531): a design not prepared for this flat is hidden instead of greyed out
    cm = next(x["id"] for c in call("GET", "/indesign-styles", token=tok["consultant"])[1]["categories"] for x in c["styles"] if x["name"] == "Champagne Mist")
    assert all(x["prepared"] for x in d["styles"]) and cm not in {x["style_id"] for x in d["styles"]}
    s, r = op(tok, f["id"], {"op": "choose", "style_id": cm})
    assert s == 400 and "prepared" in str(r).lower()


# JRN-240 stale write
def test_stale_version_409(tok, fam):
    v = ver(tok, fam["id"])
    s, _ = call("PATCH", f"/families/{fam['id']}/selection", {"version": v, "op": "react", "style_id": "minimal-1", "value": "love"}, tok["consultant"])
    assert s == 200
    s, r = call("PATCH", f"/families/{fam['id']}/selection", {"version": v, "op": "react", "style_id": "minimal-2", "value": "no"}, tok["consultant"])
    assert s == 409 and "Updated on another device" in str(r)
    d = call("GET", f"/families/{fam['id']}/indesign?theme=minimal", token=tok["consultant"])[1]
    assert next(x for x in d["styles"] if x["style_id"] == "minimal-1")["reaction"] == "love"
    assert next(x for x in d["styles"] if x["style_id"] == "minimal-2")["reaction"] is None


# JRN-222 4th compare rejected
def test_compare_max3(tok, fam):
    for sid in ("minimal-1", "minimal-2", "modern-1", "minimal-3"):  # ID3 REQ-697: up to 4
        assert op(tok, fam["id"], {"op": "compare", "style_id": sid, "value": "on"})[0] == 200
    s, r = op(tok, fam["id"], {"op": "compare", "style_id": "minimal-4", "value": "on"})
    assert s == 400 and "Compare up to 4" in str(r)
    c = call("GET", f"/families/{fam['id']}/indesign/compare", token=tok["consultant"])[1]
    assert len(c["styles"]) == 4 and c["rooms"]


# JRN-233 retained slot cannot be swapped; JRN-241 carry-over
def test_retained_and_carry(tok, fam):
    assert op(tok, fam["id"], {"op": "choose", "style_id": "minimal-1"})[0] == 200
    cu = call("GET", f"/families/{fam['id']}/customise", token=tok["consultant"])[1]
    liv = next(r for r in cu["rooms"] if r["room_id"] == fam["living"])
    ret = [l for l in liv["lines"] if l["retained"]]
    assert ret, "Sofa slot should be retained"
    s, r = op(tok, fam["id"], {"op": "swap", "room_id": fam["living"], "slot_id": ret[0]["slot_id"], "item_key": ret[0]["item"]["key"]})
    assert s == 400 and "retained" in str(r).lower()
    swapped = 0
    for room in cu["rooms"]:
        for l in room["lines"]:
            if l["retained"] or swapped >= 2:
                continue
            alts = call("GET", f"/families/{fam['id']}/customise/alternatives?room_id={room['room_id']}&slot_id={l['slot_id']}", token=tok["consultant"])[1]
            alt = next((i for i in alts["items"] if i["key"] != (l["item"] or {}).get("key")), None)
            if alt and op(tok, fam["id"], {"op": "swap", "room_id": room["room_id"], "slot_id": l["slot_id"], "item_key": alt["key"]})[0] == 200:
                swapped += 1
    assert swapped == 2
    s, r = op(tok, fam["id"], {"op": "choose", "style_id": "royal-2"})
    assert s == 200
    cu2 = call("GET", f"/families/{fam['id']}/customise", token=tok["consultant"])[1]
    kept = sum(1 for room in cu2["rooms"] for l in room["lines"] if l["changed"])
    assert kept + len(cu2["dropped"]) == 2


# JRN-236 alternatives empty search
def test_alt_empty_message(tok, fam):
    cu = call("GET", f"/families/{fam['id']}/customise", token=tok["consultant"])[1]
    room = cu["rooms"][0]
    l = room["lines"][0]
    d = call("GET", f"/families/{fam['id']}/customise/alternatives?room_id={room['room_id']}&slot_id={l['slot_id']}&q=zzqqxx", token=tok["consultant"])[1]
    assert d["count"] == 0 and d["message"] == "No matching items"


# JRN-242 isolation across families
def test_second_family_isolated(tok, fam):
    cu = call("GET", f"/families/{fam['id']}/customise", token=tok["consultant"])[1]
    key = cu["rooms"][0]["lines"][0]["item"]["key"]
    assert op(tok, fam["id"], {"op": "fav_add", "item_key": key, "room_id": cu["rooms"][0]["room_id"]})[0] == 200
    f2 = mk(tok, "TEST Aranya", "94" + SFX + "123", "A-502", AR)
    fv = call("GET", f"/families/{f2['id']}/favourites", token=tok["consultant"])[1]
    assert fv["count"] == 0
    assert call("GET", f"/families/{f2['id']}/customise", token=tok["consultant"])[1]["chosen"] is None


# JRN-250 share link public + revoke
def test_share_public_and_revoke(tok, fam):
    s, sh = call("POST", f"/families/{fam['id']}/favourites/share", {}, tok["consultant"])
    assert s == 200
    s, p = call("GET", f"/public/favourites/{sh['token']}")
    assert s == 200 and p["count"] >= 1
    txt = str(p).lower()
    assert "price" not in txt and "version" not in txt and "item_key" not in txt
    call("DELETE", f"/families/{fam['id']}/favourites/share/{sh['token']}", token=tok["consultant"])
    s, p = call("GET", f"/public/favourites/{sh['token']}")
    assert s == 410 and "expired" in str(p).lower()


# JRN-253 report owner only
def test_report_roles(tok):
    assert call("GET", "/woa/report/most-favourited", token=tok["owner"])[0] == 200
    assert call("GET", "/woa/report/most-favourited", token=tok["consultant"])[0] == 403


# JRN-243 level filter + regex-safe search
def test_woa_level_and_search(tok):
    d = call("GET", "/woa/items?level=royal&limit=200", token=tok["consultant"])[1]
    assert d["count"] > 0 and all("royal" in i["approved_themes"] for i in d["items"])
    s, _ = call("GET", "/woa/items?q=" + urllib.parse.quote("sofa("), token=tok["consultant"])
    assert s in (200,), f"special-char search returned {s}"
    ps = call("GET", "/woa/items?public_safe=true&limit=200", token=tok["consultant"])[1]  # REL3: the Owner has since made some pictures public, so not 0
    assert all(i.get("public_safe", True) for i in ps["items"])


# JRN-223 notes not on public TV state
def test_menu_counts(tok):
    m = call("GET", "/woa/menu", token=tok["consultant"])[1]
    assert {e["key"] for e in m["entries"]} == {"rooms", "categories", "moodboards", "films"}
    assert next(e for e in m["entries"] if e["key"] == "moodboards")["count"] >= 60
    assert all(r["count"] > 0 for r in m["rooms"])
