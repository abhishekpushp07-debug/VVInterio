# Cycle 10a supplementary checks (testing agent): film manifests (all looks), film perms/edge cases, rights perms/validation
import json
import re
import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
from smoke_api import call, login
from p7_fixture import db

PRICE = re.compile(r"₹|\bgst\b|\bprice\b|\bmrp\b|\brs\.?\s?\d", re.I)


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "estimator")}


# Films: every active look (full scan) — 20–45 s, ordering, no prices
def test_all_active_looks_film_in_range(tok):
    bad = []
    # QA1 (stale after ID2 / HOT1): 72 designs × every flat type is now ~15,000 active looks (hours of calls) — check one look per design
    # (theme × style number) on real flat types, plus every look of one real flat type
    real = [x["id"] for x in db.layouts.find({"name": {"$not": {"$regex": "tscheck|^TEST", "$options": "i"}}}, {"id": 1})]
    seen, pkgs = set(), []
    for p in db.packages.find({"active_rev": {"$ne": None}, "layout_id": {"$in": real}}, {"_id": 0, "id": 1, "theme": 1, "style_no": 1, "layout_id": 1}).sort("id", 1):
        if (p["theme"], p["style_no"]) not in seen or p["layout_id"] == real[0]:
            seen.add((p["theme"], p["style_no"]))
            pkgs.append(p)
    assert len(seen) >= 72, len(seen)
    for p in pkgs:
        s, m = call("GET", f"/looks/{p['id']}/film", token=tok["consultant"])
        if s != 200 or not (20 <= m["total_s"] <= 45):
            bad.append((p["id"], s, m.get("total_s")))
            continue
        k = [x["kind"] for x in m["slides"]]
        if k[0] != "title" or k[-2:] != ["palette", "end"] or PRICE.search(json.dumps(m, ensure_ascii=False)):
            bad.append((p["id"], "order/price", k))
    print("looks scanned", len(pkgs))
    assert not bad, bad[:10]


# Films: role / validation
def test_studio_film_perms(tok):
    p = db.packages.find_one({"active_rev": {"$ne": None}}, {"_id": 0, "id": 1, "studio_film_id": 1})
    assert call("PATCH", f"/looks/{p['id']}/studio-film", {"film_id": None}, token=tok["consultant"])[0] == 403
    assert call("PATCH", f"/looks/{p['id']}/studio-film", {"film_id": "nope"}, token=tok["designer"])[0] == 404
    assert call("PATCH", "/looks/nope/studio-film", {"film_id": None}, token=tok["owner"])[0] == 404
    assert call("POST", "/looks/nope/film/render", token=tok["owner"])[0] == 404
    assert call("GET", "/looks/nope/film/mp4", token=tok["owner"])[0] == 404


def test_film_requires_auth():
    p = db.packages.find_one({"active_rev": {"$ne": None}}, {"_id": 0, "id": 1})
    assert call("GET", f"/looks/{p['id']}/film")[0] == 401


def test_present_film_role_and_pos_bounds(tok):
    s = db.present_sessions.find_one({"id": "4faacf461691"}, {"_id": 0, "id": 1})
    if not s:
        pytest.skip("live session missing")
    pkg = db.packages.find_one({"active_rev": {"$ne": None}}, {"_id": 0, "id": 1})["id"]
    assert call("POST", "/present/4faacf461691/film", {"package_id": pkg, "pos": 100}, token=tok["consultant"])[0] == 422
    assert call("POST", "/present/4faacf461691/film", {"package_id": None}, token=tok["estimator"])[0] == 403
    assert call("POST", "/present/nope/film", {"package_id": None}, token=tok["consultant"])[0] == 404


# Rights: perms + validation (no writes)
def test_rights_perms_and_validation(tok):
    for r in ("consultant", "designer"):
        assert call("GET", "/rights/images", token=tok[r])[0] == 403
        assert call("GET", "/rights/summary", token=tok[r])[0] == 403
        assert call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ["x"], "preview": True}, token=tok[r])[0] == 403
    assert call("GET", "/rights/images?audience=Bogus", token=tok["owner"])[0] == 400
    assert call("POST", "/rights/bulk", {"audience": "Bogus", "asset_ids": ["x"]}, token=tok["owner"])[0] == 400
    assert call("POST", "/rights/bulk", {"audience": "Public"}, token=tok["owner"])[0] == 400
    ed = db.assets.find_one({"source": "editorial"}, {"_id": 0, "id": 1})
    assert call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": [ed["id"]], "preview": True}, token=tok["owner"])[0] == 400
    s, d = call("GET", "/rights/images?page_size=5&audience=Private", token=tok["owner"])
    assert s == 200 and all(x["audience"] == "Private" and x["source"] in ("wholeflat", "ceiling", "upload") for x in d["items"])
    ids = [x["asset_id"] for x in d["items"][:3]]
    s, pv = call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ids, "preview": True}, token=tok["owner"])
    assert s == 200 and pv["would_change"] == len(set(ids))
    s, e = call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ids, "confirm_count": len(ids) + 1}, token=tok["owner"])
    assert s == 409
    assert all(db.assets.find_one({"id": i})["audience"] != "Public" for i in ids)


def test_rights_filters(tok):
    s, d = call("GET", "/rights/images?theme=royal&page_size=10", token=tok["owner"])
    assert s == 200 and all("royal" in x["themes"] for x in d["items"])
    fam = d["items"][0]["item_key"] if d["items"] else None
    it = db.items.find_one({"key": fam}, {"family": 1, "rooms": 1}) if fam else None
    if it:
        s, d2 = call("GET", f"/rights/images?family={it['family']}&page_size=10", token=tok["owner"])
        assert s == 200 and d2["total"] > 0
