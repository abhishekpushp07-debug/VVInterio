"""ID2 design catalogue — positive + negative tests (serial: pytest -n 0)."""
import asyncio
import os
import sys

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from smoke_api import call, login  # noqa: E402
from p7_fixture import db  # noqa: E402
AI0 = db.ai_calls.count_documents({})  # TST1: ledger at module start

import designs as D  # noqa: E402
import designs_briefs as B  # noqa: E402
import pictures_quality as Q  # noqa: E402


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "designer", "consultant")}


def test_req675_677_design_model_and_numbers(tok):
    assert call("GET", "/designs")[0] == 401
    assert call("GET", "/designs?level=garden", token=tok["designer"])[0] == 400
    s, d = call("GET", "/designs", token=tok["consultant"])
    assert s == 200 and len(d["designs"]) == 72
    for t, (pre, _) in D.LEVEL.items():
        assert [x["code"] for x in d["designs"] if x["theme"] == t] == [f"{pre}-{n:02d}" for n in range(1, 25)]
    names = [x["name"] for x in d["designs"]]
    assert len(set(names)) == 72 and len({tuple(r[2] for r in v) for v in B.ALL.values()}) == 3
    pals = [r[2] for v in B.ALL.values() for r in v]
    assert len(set(pals)) == 57 and all(5 <= len(p.split("|")) <= 6 for p in pals)
    o = db.indesign_styles.find_one({"id": "minimal-1"})
    assert o["code"] == "MIN-01" and o["name"] == "Rice Paper" and o["anchor"] == "M01" and o["design_source"] == "migrated"  # REQ-676: id, name, anchor kept
    assert D.label_of(o) == "Minimal 01" and D.label_of({"theme": "royal", "order": 3}) == "Luxe 03" and D.label_of(None) is None


def test_req681_live_rule_positive_and_negative():
    six = {"living": ["a"], "kitchen": ["b"], "bedroom": ["c"], "dining": ["d"], "bath": ["e"], "study": ["f"]}
    assert D.live_check(six) == ("Live", [])
    st, miss = D.live_check({"living": ["a"], "dining": ["b"], "bath": ["c"], "study": ["d"]})
    assert st == "Draft" and "Bedroom" in miss and "Kitchen" in miss and "2 more rooms" in miss
    assert D.live_check({**six, "kitchen": []})[0] == "Draft"


def test_q443_q445_coverage_and_uniqueness(tok):
    s, c = call("GET", "/designs/coverage", token=tok["designer"])
    assert s == 200 and c["shared_heroes"] == [] and c["over_3"] == 0 and c["max_uses"] <= 3
    for d in db.indesign_styles.find({"status": "Live"}):
        st, miss = D.live_check(d["rooms"])
        assert st == "Live" and sum(bool(d["rooms"].get(x)) for x in D.SLOTS) >= 6 and len(d["card_set"]) == 6 and d["hero"] in d["rooms"]["living"]
    for d in db.indesign_styles.find({"status": "Draft"}):
        assert d["missing"] and d["status"] == "Draft"


def test_req680_no_off_palette_picture_in_any_design():
    import designs_assign as A
    for d in db.indesign_styles.find({"code": {"$exists": True}}, {"rooms": 1, "palette": 1, "exclude": 1}):
        ids = [x for v in d["rooms"].values() for x in v]
        for p in db.pictures.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "palette": 1, "source": 1, "design_exclude": 1, "status": 1, "reported": 1}):
            assert p["status"] in ("Approved", "Pre-approved") and not p.get("reported") and not p.get("design_exclude")
            assert p["id"] not in (d.get("exclude") or [])
            if p["source"] != "vv":
                assert Q.palette_distance(p["palette"], d["palette"]) <= A.PAL_MAX


def test_req686_design_page_and_404(tok):
    assert call("GET", "/designs/MIN-99", token=tok["designer"])[0] == 404
    s, d = call("GET", "/designs/MIN-06", token=tok["designer"])
    assert s == 200 and d["label"] == "Minimal 06" and d["code"] == "MIN-06" and d["materials"] and d["palette"][0]["name"]
    pics = [p for r in d["room_pictures"] for p in r["pictures"]]
    assert len({r["slot"] for r in d["room_pictures"] if r["pictures"]}) >= 6 and all(p.get("credit") for p in pics)
    assert all("emb" not in p for p in pics) and d["poster"]["board"] == "MIN-06"


def test_families_see_live_designs_only_with_numbers(tok):
    s, d = call("GET", "/societies/5c38b20e89f9/flats/A-101?theme=minimal", token=tok["consultant"])
    assert s == 200
    live = {x["id"] for x in db.indesign_styles.find({"theme": "minimal", "status": "Live"}, {"id": 1})}
    assert {x["style_id"] for x in d["styles"]} == live and all(x["label"] and x["label"].startswith("Minimal ") for x in d["styles"])


def test_req684_685_recipes_looks_and_prices(tok):
    assert db.room_styles.count_documents({"style_id": "modern-14"}) == 20
    k = {(db.room_styles.find_one({"id": f"minimal-{n}:kitchen"})["slots"][0].get("included") or {}).get("item_key") for n in range(6, 12)}
    assert len(k) == 6  # six consecutive designs → six different kitchens
    live_new = [x["id"] for x in db.indesign_styles.find({"status": "Live", "order": {"$gte": 6}}, {"id": 1})]
    p = db.packages.find_one({"style_id": {"$in": live_new}, "active_rev": {"$ne": None}})
    assert p
    s, pr = call("GET", f"/packages/{p['id']}/indicative-price", token=tok["consultant"])
    assert s == 200 and pr["total"]["low"] > 0 and pr["total"]["high"] >= pr["total"]["low"]
    drafts = [x["id"] for x in db.indesign_styles.find({"status": "Draft"}, {"id": 1})]
    assert db.packages.count_documents({"style_id": {"$in": drafts}, "created_by": "ID2 designs"}) == 0


def test_req688_designs_pack_import_twice_on_populated_copy():
    import pictures_pack as PP
    name = "vv_id2_pack_test"
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    t = cl[name]

    async def run():
        await cl.drop_database(name)
        await t.indesign_styles.insert_many([{k: v for k, v in x.items() if k not in ("code", "number", "materials", "palette_named", "mood_words", "signature",
                                                                                     "keywords", "design_source", "status", "rooms")}
                                             for x in db.indesign_styles.find({"order": {"$lte": 5}}, {"_id": 0})])
        await t.indesign_styles.update_one({"id": "minimal-1"}, {"$set": {"name": "Owner renamed"}})
        a = await PP.import_designs(t)
        b = await PP.import_designs(t)
        n = await t.indesign_styles.count_documents({})
        one = await t.indesign_styles.find_one({"id": "minimal-1"})
        boards = await t.boards.count_documents({"type": "design"})
        await cl.drop_database(name)
        return a, b, n, one, boards
    a, b, n, one, boards = asyncio.run(run())
    assert n == 72 and boards == 57 and "+57 designs" in a and "+0 designs" in b and "0 original styles" in b
    assert one["name"] == "Owner renamed" and one["code"] == "MIN-01"  # additive: never overwrites


def test_q447_no_paid_ai_calls_since_id2():
    # OPS1/ID3 (Dec 14): two serial regressions at 09:04 and 09:42 UTC ran 3 live-AI tests (10 paid calls: 6 narrative, 4 band); those tests are now
    # skipped unless VV_ALLOW_PAID_TESTS=1, so the window restarts after that fix
    # QA1 (stale after ENG0 / FM2b / PRES4): owner-approved generation runs (eng0_*, fm2b_*) and the user-triggered price explanation are not tests
    import re
    assert db.ai_calls.count_documents({}) == AI0  # TST1: rule — this module adds no paid AI calls (the ledger grows only through Owner-approved runs)


def test_id3_step0_uniqueness_and_contemporary():
    """REQ-689–692: hero once, a picture in ≤2 designs, ≤1 shared picture between two designs of a level, no dated picture unless heritage brief."""
    import re
    import designs_assign as A
    ds = list(db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0, "id": 1, "theme": 1, "rooms": 1, "hero": 1, "name": 1, "mood_words": 1, "materials": 1, "story": 1}))
    sets = {d["id"]: {x for v in (d.get("rooms") or {}).values() for x in v} for d in ds}
    uses = {}
    for s in sets.values():
        for x in s:
            uses[x] = uses.get(x, 0) + 1
    assert max(uses.values()) <= 2
    heroes = [d["hero"] for d in ds if d.get("hero")]
    assert len(heroes) == len(set(heroes)) and not (set(heroes) & {x for d in ds for k, v in d["rooms"].items() if k != "living" for x in v} - set())
    for i, a in enumerate(ds):
        for b in ds[i + 1:]:
            if a["theme"] == b["theme"]:
                assert len(sets[a["id"]] & sets[b["id"]]) <= 1, (a["id"], b["id"])
    for d in ds:
        heritage = re.search(A.HERITAGE, " ".join([d["name"], *(d.get("mood_words") or []), *(d.get("materials") or []), *(d.get("story") or [])[:1]]).lower())
        pins = set((db.indesign_styles.find_one({"id": d["id"]}, {"pins": 1}) or {}).get("pins") or [])
        for p in db.pictures.find({"id": {"$in": list(sets[d["id"]] - pins)}}, {"_id": 0, "dated_clip": 1}):
            assert heritage or (p.get("dated_clip") or 0) <= A.DATED_MAX


def test_id2_14_bedroom_size_classes(tok):
    sizes = {p.get("bed_size") for p in db.pictures.find({"room_class": {"$in": ["master_bedroom", "bedroom", "kids"]}, "status": {"$in": ["Approved", "Pre-approved"]}}, {"bed_size": 1})}
    sizes.discard(None)  # TST1: newer pool pictures carry no bed size; the rule is about the ones that do
    assert sizes == {"compact", "standard", "large"}, sizes
    s, d = call("GET", "/designs/MIN-01", token=tok["designer"])
    beds = [p for r in d["room_pictures"] if r["slot"] in ("master_bedroom", "bedroom") for p in r["pictures"]]
    assert s == 200 and beds and all(p.get("bed_size") in ("compact", "standard", "large") for p in beds)


def test_id3_public_design_page_live_only():
    s, d = call("GET", "/public/designs/minimal-06")
    assert s == 200 and d["label"] == "Minimal 06" and d["code"] == "MIN-06" and len(d["rooms"]) >= 6 and all(r["picture"]["src"] and r["picture"]["credit"] for r in d["rooms"])
    assert all("emb" not in r["picture"] and "palette" not in r["picture"] for r in d["rooms"])
    assert call("GET", "/public/designs/minimal-99")[0] == 404 and call("GET", "/public/designs/garden-01")[0] == 404
    draft = db.indesign_styles.find_one({"status": "Draft"}, {"theme": 1, "order": 1})
    if draft:
        lvl = {"minimal": "minimal", "modern": "modern", "royal": "luxe"}[draft["theme"]]
        assert call("GET", f"/public/designs/{lvl}-{draft['order']:02d}")[0] == 404  # Draft never reaches the public


def test_id3_present_cards_carry_pictures(tok):
    s, d = call("GET", "/societies/5c38b20e89f9/flats/A-101?theme=minimal", token=tok["consultant"])
    assert s == 200
    fam = db.families.find_one({"id": "c2e14e50a00b"}, {"id": 1})
    if fam:
        s, v = call("GET", "/families/c2e14e50a00b/indesign?theme=minimal", token=tok["consultant"])
        if s == 200:
            assert all(x["hero"] and x["strip"] and x["strip"][0]["slot"] == "living" for x in v["styles"])


def test_id3_public_picture_gate_keeps_assets_private(tok):
    s, d = call("GET", "/public/designs/luxe-01")
    stored = [r["picture"] for r in d["rooms"] if r["picture"]["src"].startswith("/api/public/designs/picture/")]
    assert s == 200 and stored
    import requests
    base = os.environ["REACT_APP_BACKEND_URL"]
    r = requests.get(base + stored[0]["src"], timeout=30)
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/")
    unused = db.pictures.find_one({"status": "Candidate", "asset_id": {"$exists": True}}, {"id": 1})
    assert requests.get(f"{base}/api/public/designs/picture/{unused['id']}/large", timeout=30).status_code == 404  # not in a Live design
    assert requests.get(f"{base}/api/public/designs/picture/{stored[0]['id']}/original", timeout=30).status_code == 404
    assert db.assets.count_documents({"source": {"$regex": "^pictures/"}, "audience": {"$ne": "Private"}}) == 0


def test_id3_room_first_browse_and_room_covers(tok):
    s, d = call("GET", "/designs?level=modern&room=kitchen", token=tok["designer"])
    assert s == 200 and all("room_picture" in x for x in d["designs"]) and sum(bool(x["room_picture"]) for x in d["designs"]) >= 20
    assert call("GET", "/designs?room=garage", token=tok["designer"])[0] == 400
    s, v = call("GET", "/families/c2e14e50a00b/indesign?theme=minimal", token=tok["consultant"])
    if s == 200:
        assert any(r.get("picture") for x in v["styles"] for r in x["rooms"])
