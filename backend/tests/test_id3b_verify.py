"""ID3 finish — verification of the pockets closed in this session: Luxe refill gates (JRN-466), Draft / missing public pages (JRN-470),
analytics DEMO exclusion (JRN-473), Luxe posters from stored copies only (JRN-474), hearts never public (JRN-467). Positive + negative each."""
import itertools
import re
import sys

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login

LOCAL = "http://localhost:8001/api"
REFILLED = ["LUX-07", "LUX-13", "LUX-21", "LUX-22"]


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


@pytest.fixture(scope="module")
def db():
    from p7_fixture import db
    return db


def test_jrn466_all_designs_live_and_picture_gates(db):
    import designs_assign as A
    ds = list(db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0, "code": 1, "theme": 1, "status": 1, "rooms": 1, "name": 1, "mood_words": 1, "materials": 1, "story": 1}))
    assert {t: sum(d["status"] == "Live" for d in ds if d["theme"] == t) for t in ("minimal", "modern", "royal")} == {"minimal": 24, "modern": 24, "royal": 24}
    sets = {d["code"]: {x for v in d["rooms"].values() for x in v} for d in ds}
    uses = {}
    for s in sets.values():
        for x in s:
            uses[x] = uses.get(x, 0) + 1
    assert max(uses.values()) <= A.MAX_USES
    heroes = [d["rooms"]["living"][0] for d in ds if d["rooms"].get("living")]
    assert len(heroes) == len(set(heroes)) == 72
    for a, b in itertools.combinations(ds, 2):
        if a["theme"] == b["theme"]:
            assert len(sets[a["code"]] & sets[b["code"]]) <= 1, (a["code"], b["code"])
    dated = {p["id"] for p in db.pictures.find({"id": {"$in": list(uses)}, "dated_clip": {"$gt": A.DATED_MAX}}, {"id": 1})}
    for d in ds:
        heritage = re.search(A.HERITAGE, " ".join([d["name"], *(d.get("mood_words") or []), *(d.get("materials") or []), *(d.get("story") or [])[:1]]).lower())
        assert heritage or not (sets[d["code"]] & dated), d["code"]
    for code in REFILLED:
        d = next(x for x in ds if x["code"] == code)
        assert len(d["rooms"]) >= 6 and d["rooms"].get("living") and d["rooms"].get("kitchen") and (d["rooms"].get("bedroom") or d["rooms"].get("master_bedroom"))
        assert not db.pictures.find_one({"id": {"$in": list(sets[code])}, "status": {"$nin": ["Approved", "Pre-approved"]}})  # every picture is approved


def test_jrn470_draft_and_missing_design_not_public(db, tok):
    assert call("GET", "/public/designs/luxe-07")[0] == 200
    d = db.indesign_styles.find_one({"code": "LUX-07"}, {"_id": 0, "rooms": 1})
    only = [x for v in d["rooms"].values() for x in v if db.indesign_styles.count_documents({"status": "Live", "$or": [{f"rooms.{s}": x} for s in d["rooms"]]}) == 1
            and db.pictures.find_one({"id": x, "asset_id": {"$exists": True}}, {"_id": 1})]
    db.indesign_styles.update_one({"code": "LUX-07"}, {"$set": {"status": "Draft"}})
    try:
        assert call("GET", "/public/designs/luxe-07")[0] == 404
        assert requests.post(f"{LOCAL}/public/designs/luxe-07/view", json={}, timeout=30).status_code == 404
        if only:
            assert requests.get(f"{LOCAL}/public/designs/picture/{only[0]}/card", timeout=30).status_code == 404  # no Draft picture leaks
    finally:
        db.indesign_styles.update_one({"code": "LUX-07"}, {"$set": {"status": "Live"}})
    assert call("GET", "/public/designs/luxe-07")[0] == 200
    for bad in ("minimal-99", "luxe-00", "garden-01", "minimal-6x"):
        assert call("GET", f"/public/designs/{bad}")[0] == 404


def test_jrn473_analytics_demo_excluded_by_default(db, tok):
    fam = db.projects.find_one({"kind": "family", "archived": {"$ne": True}, "demo": {"$ne": True}}, {"_id": 0, "id": 1})
    st = db.indesign_styles.find_one({"code": "MIN-11"}, {"_id": 0, "id": 1, "rooms": 1})
    pid = st["rooms"]["living"][0]

    def row(demo):
        r = call("GET", f"/designs/analytics?days=1&include_demo={'true' if demo else 'false'}", token=tok["owner"])[1]
        return next((x for x in r["designs"] if x["design_id"] == st["id"]), {"views": 0, "picture_views": 0}), r["include_demo"]
    (r0, inc0), (r0d, inc1) = row(False), row(True)
    assert inc0 is False and inc1 is True
    db.projects.update_one({"id": fam["id"]}, {"$set": {"demo": True}})
    try:
        assert call("POST", "/designs/events", {"design_id": st["id"], "kind": "open", "family_id": fam["id"]}, token=tok["consultant"])[0] == 200
        assert call("POST", "/designs/events", {"design_id": st["id"], "picture_id": pid, "kind": "picture", "family_id": fam["id"]}, token=tok["consultant"])[0] == 200
    finally:
        db.projects.update_one({"id": fam["id"]}, {"$unset": {"demo": ""}})
    (r1, _), (r1d, _) = row(False), row(True)
    assert r1["views"] == r0["views"] and r1["picture_views"] == r0["picture_views"]  # DEMO family events are not counted by default
    assert r1d["views"] == r0d["views"] + 1 and r1d["picture_views"] == r0d["picture_views"] + 1
    assert call("POST", "/designs/events", {"design_id": st["id"], "kind": "open", "family_id": fam["id"]}, token=tok["consultant"])[0] == 200  # a real family counts
    assert row(False)[0]["views"] == r0["views"] + 1
    assert call("GET", "/designs/analytics?include_demo=maybe", token=tok["owner"])[0] == 422


def test_jrn474_luxe_posters_stored_only(db, tok):
    bs = {b["code"]: b for b in call("GET", "/posters/boards", token=tok["designer"])[1]["boards"]}
    for code in ("LUX-07", "LUX-21", "LUX-22"):
        b = bs[code]
        assert b["status"] == "Ready" and b["latest"] and not b["latest"].get("outdated")
        refs = [v.split(":")[1] for v in b["latest"]["used"].values()]
        assert refs and not db.pictures.find_one({"id": {"$in": refs}, "source": "unsplash"})
        assert set(refs) <= set(db.boards.find_one({"code": code}, {"poster_stored": 1})["poster_stored"])
    if bs["LUX-13"]["status"] != "Ready":  # too few stored copies: hidden, never baked from Unsplash
        assert bs["LUX-13"]["status"] == "Needs images" and bs["LUX-13"]["latest"] is None
        assert call("GET", "/designs/LUX-13", token=tok["designer"])[1]["poster"]["render"] is None


def test_jrn467_hearts_never_public():
    for slug in ("minimal-06", "luxe-07", "luxe-22"):
        t = requests.get(f"{LOCAL}/public/designs/{slug}", timeout=30).text
        assert "pic_reactions" not in t and '"reaction"' not in t


def test_jrn467_picture_marks_are_per_design(tok):
    fam = "c2e14e50a00b"

    def view(theme):
        return call("GET", f"/families/{fam}/indesign?theme={theme}", token=tok["consultant"])[1]
    pair = None
    for theme in ("minimal", "modern", "royal"):
        v = view(theme)
        seen = {}
        for s in v["styles"]:
            for x in s.get("strip") or []:
                if x["picture"]["id"] in seen and seen[x["picture"]["id"]] != s["style_id"]:
                    pair = (theme, x["picture"]["id"], seen[x["picture"]["id"]], s["style_id"])
                seen.setdefault(x["picture"]["id"], s["style_id"])
        if pair:
            break
    assert pair, "no shared picture between two designs' strips"
    theme, pid, a, b = pair
    body = lambda val: {"op": "react_pic", "style_id": a, "target_id": pid, "value": val, "version": view(theme)["version"]}  # noqa: E731
    assert call("PATCH", f"/families/{fam}/selection", body("love"), token=tok["consultant"])[0] == 200
    try:
        v = {s["style_id"]: s for s in view(theme)["styles"]}
        assert v[a]["pic_reactions"].get(pid) == "love" and pid not in v[b]["pic_reactions"]  # the mark stays on the design it was given to
    finally:
        assert call("PATCH", f"/families/{fam}/selection", body(None), token=tok["consultant"])[0] == 200
    assert pid not in {s["style_id"]: s for s in view(theme)["styles"]}[a]["pic_reactions"]
