import os
import time
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
import urllib.request
from smoke_api import A, call, login


def status(path):
    try:
        return urllib.request.urlopen(urllib.request.Request(A + path, headers={"User-Agent": "vv-smoke/1.0"}), timeout=30).status
    except urllib.error.HTTPError as e:
        return e.code

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
SFX = str(int(time.time()) % 100000).zfill(5)


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "publisher")}


def mk(tok, name, mobile, label="C-1102", site="dcd379aacebe", brief="Warm wood, calm linen and soft light"):
    u = db.units.find_one({"label": label, "site_id": site})
    s, f = call("POST", "/families", {"name": name, "mobile": mobile, "unit_id": u["id"], "brief": brief}, tok["consultant"])
    assert s == 200, f
    return f


@pytest.fixture(scope="module")
def fam(tok):
    f = mk(tok, "TEST Six", "93" + SFX + "111")
    liv = next(r for r in f["flats"][0]["rooms"] if r["area_type"] == "living")
    bal = next((r for r in f["flats"][0]["rooms"] if r["area_type"] == "balcony"), None)
    call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": f["flats"][0]["unit_id"], "room_id": liv["room_id"], "retained": "Sofa"}, tok["consultant"])
    if bal:
        call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": f["flats"][0]["unit_id"], "room_id": bal["room_id"], "scope": "deferred"}, tok["consultant"])
    yield {**f, "living": liv["room_id"], "balcony": bal and bal["room_id"]}
    db.projects.delete_one({"id": f["id"]})


def op(tok, fid, body, who="consultant"):
    v = call("GET", f"/families/{fid}/customise", token=tok[who])[1]["version"]
    return call("PATCH", f"/families/{fid}/selection", {"version": v, **body}, tok[who])


def test_indesign_styles_tour_and_why(tok, fam):
    s, d = call("GET", f"/families/{fam['id']}/indesign?theme=minimal", token=tok["consultant"])
    live = db.indesign_styles.count_documents({"theme": d["styles"][0]["theme"] if d.get("styles") and "theme" in d["styles"][0] else "minimal", "status": {"$ne": "Draft"}})
    assert s == 200 and len(d["styles"]) == live and d["flat_type"]["name"] == "3 BHK Type C"  # ID2: 24 numbered designs per level (was 5)
    st = d["styles"][0]
    names = [r["room_id"] for r in st["rooms"]]
    assert fam["living"] in names and (not fam["balcony"] or fam["balcony"] not in names)
    assert next(r for r in st["rooms"] if r["room_id"] == fam["living"])["retained"] == "Sofa"
    assert st["name"] in st["why"] and "linen" in st["why"].lower()


def test_reactions_compare_notes_choose_undo(tok, fam):
    fid = fam["id"]
    d = call("GET", f"/families/{fid}/indesign?theme=minimal", token=tok["consultant"])[1]
    ids = [s["style_id"] for s in d["styles"]]
    assert op(tok, fid, {"op": "react", "style_id": ids[0], "value": "love"})[0] == 200
    for i in ids[:4]:  # ID3 REQ-697: compare 2–4 designs (was 3)
        assert op(tok, fid, {"op": "compare", "style_id": i, "value": "on"})[0] == 200
    s, e = op(tok, fid, {"op": "compare", "style_id": ids[4], "value": "on"})
    assert s == 400 and e["error"]["message"] == "Compare up to 4 designs"
    assert len(call("GET", f"/families/{fid}/indesign/compare", token=tok["consultant"])[1]["styles"]) == 4
    op(tok, fid, {"op": "note", "style_id": ids[0], "note": "secretstaffnote"})
    s, r = op(tok, fid, {"op": "choose", "style_id": ids[0]})
    assert s == 200 and r["message"].startswith("Chose ") and "(Minimal)" in r["message"]
    op(tok, fid, {"op": "choose", "style_id": ids[1]})
    s, r = op(tok, fid, {"op": "undo_choose"})
    d = call("GET", f"/families/{fid}/indesign?theme=minimal", token=tok["consultant"])[1]
    assert d["chosen"]["style_id"] == ids[0] and d["chosen"]["rev"] >= 1 and len(d["history"]) == 3
    assert d["styles"][0]["reaction"] == "love" and d["styles"][0]["note"] == "secretstaffnote"
    tl = call("GET", f"/families/{fid}", token=tok["consultant"])[1]["timeline"]
    assert any(t["text"].startswith("Chose ") for t in tl)


def test_customise_swap_restore_extra_undo_conflict(tok, fam):
    fid = fam["id"]
    cz = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    assert cz["chosen"] and all(r["room_id"] != fam["balcony"] for r in cz["rooms"])
    liv = next(r for r in cz["rooms"] if r["room_id"] == fam["living"])
    ret = [l for l in liv["lines"] if l["retained"]]
    assert ret, "retained sofa line"
    assert op(tok, fid, {"op": "swap", "room_id": liv["room_id"], "slot_id": ret[0]["slot_id"], "item_key": "sofas:2"})[1]["error"]["message"].startswith("Yours (retained)")
    room = next(r for r in cz["rooms"] if any(not l["retained"] for l in r["lines"]))
    line = next(l for l in room["lines"] if not l["retained"])
    al = call("GET", f"/families/{fid}/customise/alternatives?room_id={room['room_id']}&slot_id={line['slot_id']}", token=tok["consultant"])[1]
    alt = next(i for i in al["items"] if i["key"] != line["item"]["key"])
    assert op(tok, fid, {"op": "swap", "room_id": room["room_id"], "slot_id": line["slot_id"], "item_key": alt["key"]})[0] == 200
    r2 = next(r for r in call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]["rooms"] if r["room_id"] == room["room_id"])
    assert r2["changes"] == 1 and next(l for l in r2["lines"] if l["key"] == line["key"])["changed"]
    assert op(tok, fid, {"op": "restore", "room_id": room["room_id"], "slot_id": line["slot_id"]})[0] == 200
    op(tok, fid, {"op": "extra_add", "room_id": room["room_id"], "item_key": alt["key"]})
    cz = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    ex = next(r for r in cz["rooms"] if r["room_id"] == room["room_id"])["extras"]
    assert len(ex) == 1 and cz["changes"][0]["kind"] == "Extra added"
    op(tok, fid, {"op": "undo_last"})
    cz = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    assert not next(r for r in cz["rooms"] if r["room_id"] == room["room_id"])["extras"]
    v = cz["version"]
    assert call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "fav_add", "item_key": alt["key"], "room_id": room["room_id"], "slot_id": line["slot_id"]}, tok["consultant"])[0] == 200
    s, e = call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "fav_add", "item_key": line["item"]["key"]}, tok["designer"])
    assert s == 409 and e["error"]["message"] == "Updated on another device — reload"


def test_favourites_final_share_and_isolation(tok, fam):
    fid = fam["id"]
    cz = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
    room = next(r for r in cz["rooms"] if any(l.get("favourites") for l in r["lines"]))
    line = next(l for l in room["lines"] if l.get("favourites"))
    al = call("GET", f"/families/{fid}/customise/alternatives?room_id={room['room_id']}&slot_id={line['slot_id']}", token=tok["consultant"])[1]
    other = next(i for i in al["items"] if i["key"] != line["favourites"][0]["item_key"])
    op(tok, fid, {"op": "fav_add", "item_key": other["key"], "room_id": room["room_id"], "slot_id": line["slot_id"]})
    favs = next(l for r in call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]["rooms"] for l in r["lines"] if l["key"] == line["key"])["favourites"]
    op(tok, fid, {"op": "fav_final", "target_id": favs[0]["id"]})
    op(tok, fid, {"op": "fav_final", "target_id": favs[1]["id"]})
    favs = next(l for r in call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]["rooms"] for l in r["lines"] if l["key"] == line["key"])["favourites"]
    assert [f["final"] for f in favs].count(True) == 1 and favs[1]["final"]
    fv = call("GET", f"/families/{fid}/favourites", token=tok["consultant"])[1]
    assert fv["count"] == 2 and fv["by_room"] and fv["by_category"]
    sh = call("POST", f"/families/{fid}/favourites/share", token=tok["consultant"])[1]
    s, pub = call("GET", f"/public/favourites/{sh['token']}")
    blob = str(pub)
    assert s == 200 and pub["count"] == 2 and "price" not in blob and "item_key" not in blob and "secretstaffnote" not in blob and "version" not in blob
    call("DELETE", f"/families/{fid}/favourites/share/{sh['token']}", token=tok["consultant"])
    assert call("GET", f"/public/favourites/{sh['token']}")[0] == 410
    g = mk(tok, "TEST Other", "94" + SFX + "222", label="A-502", site="5c38b20e89f9")
    try:
        o = call("GET", f"/families/{g['id']}/favourites", token=tok["consultant"])[1]
        assert o["count"] == 0 and call("GET", f"/families/{g['id']}/customise", token=tok["consultant"])[1]["chosen"] is None
    finally:
        db.projects.delete_one({"id": g["id"]})


def test_tv_privacy_and_follow(tok, fam):
    fid = fam["id"]
    p = call("POST", f"/families/{fid}/present", token=tok["consultant"])[1]
    code = call("POST", f"/present/{p['id']}/tv", token=tok["consultant"])[1]["code"]
    t = call("POST", "/public/tv/claim", {"code": code})[1]["token"]
    call("PATCH", f"/present/{p['id']}", {"chapter": "indesign", "show_prices": False, "focus": {"theme": "modern"}}, tok["consultant"])
    st = call("GET", f"/public/tv/state?token={t}")[1]
    blob = str(st)
    assert st["indesign"]["theme"] == "modern" and "secretstaffnote" not in blob and "'price'" not in blob and "reaction" not in blob and "why" not in blob
    call("PATCH", f"/present/{p['id']}", {"show_prices": True}, tok["consultant"])
    assert "'price'" not in str(call("GET", f"/public/tv/state?token={t}")[1])  # QA1 (stale after PRES4): prices never reach the TV, even when asked
    call("PATCH", f"/present/{p['id']}", {"chapter": "customise", "focus": {"room_id": fam["living"]}}, tok["consultant"])
    st = call("GET", f"/public/tv/state?token={t}")[1]
    assert st["customise"]["focus_room"] == fam["living"] and "note" not in str(st["customise"]) and "favourites" not in str(st["customise"])
    a = st["customise"]["rooms"][0]["lines"][0]["item"]["hero_asset"]
    assert status(f"/public/tv/media/{a}/card?token={t}") == 200
    assert status(f"/public/tv/media/{a}/card?token=bad") == 404
    call("POST", f"/present/{p['id']}/end", token=tok["consultant"])


def test_woa_menu_items_guest_report(tok, fam):
    m = call("GET", "/woa/menu", token=tok["consultant"])[1]
    assert [e["label"] for e in m["entries"]] == ["Shop by room", "Shop by category", "Mood boards & colours", "Inspiration & films"] and m["rooms"] and m["categories"]
    lux = call("GET", "/woa/items?level=royal&limit=200", token=tok["consultant"])[1]
    assert lux["count"] and all("royal" in i["approved_themes"] for i in lux["items"])
    ps = call("GET", "/woa/items?public_safe=true", token=tok["consultant"])[1]
    assert all(i["hero_asset"] for i in ps["items"])
    fits = call("GET", f"/woa/items?family_id={fam['id']}&limit=500", token=tok["consultant"])[1]["items"]
    assert any(i["fits"] for i in fits) and not all(i["fits"] for i in fits)
    k = lux["items"][0]["key"]
    d = call("GET", f"/woa/items/{k}", token=tok["designer"])[1]
    assert d["images"] and "similar" in d
    assert call("GET", "/woa/recent", token=tok["designer"])[1]["items"][0]["key"] == k
    call("POST", "/woa/guest", {"item_key": k}, tok["designer"])
    if not any(i["item_key"] == k for i in call("GET", "/woa/guest", token=tok["designer"])[1]["items"]):
        call("POST", "/woa/guest", {"item_key": k}, tok["designer"])
    r = call("POST", "/woa/guest/attach", {"family_id": fam["id"]}, tok["designer"])[1]
    assert r["moved"] >= 0 and not call("GET", "/woa/guest", token=tok["designer"])[1]["items"]
    assert k in str(call("GET", f"/families/{fam['id']}/favourites", token=tok["designer"])[1])
    assert call("GET", "/woa/report/most-favourited", token=tok["owner"])[0] == 200
    assert call("GET", "/woa/report/most-favourited", token=tok["consultant"])[0] == 403


def test_undo_last_does_not_cross_style_switch(tok):
    f = mk(tok, "TEST Undo", "92" + SFX + "333")
    fid = f["id"]
    try:
        op(tok, fid, {"op": "choose", "style_id": "minimal-1"})
        cz = call("GET", f"/families/{fid}/customise", token=tok["consultant"])[1]
        room = next(r for r in cz["rooms"] if any(not l["retained"] for l in r["lines"]))
        line = next(l for l in room["lines"] if not l["retained"])
        al = call("GET", f"/families/{fid}/customise/alternatives?room_id={room['room_id']}&slot_id={line['slot_id']}", token=tok["consultant"])[1]
        alt = next(i for i in al["items"] if i["key"] != line["item"]["key"])
        op(tok, fid, {"op": "swap", "room_id": room["room_id"], "slot_id": line["slot_id"], "item_key": alt["key"]})
        op(tok, fid, {"op": "restore", "room_id": room["room_id"], "slot_id": line["slot_id"]})
        op(tok, fid, {"op": "choose", "style_id": "modern-1"})
        s, e = op(tok, fid, {"op": "undo_last"})
        assert s == 400 and e["error"]["message"] == "Nothing to undo"
        assert call("GET", "/woa/items?q=sofa(", token=tok["consultant"])[0] == 200
    finally:
        db.projects.delete_one({"id": fid})
