import re
import time

import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
from smoke_api import call, login
from p7_fixture import db

LV = ("minimal", "modern", "royal")


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def test_step0a_room_shot_is_edit_of_product_with_match_check():
    new = list(db.concepts.find({"images.method": "edit of product shot", "status": {"$ne": "generating"}}, {"_id": 0}))
    assert len(new) >= 2
    for c in new:
        room = c["images"][-1]
        assert room["kind"] == "room" and "pass" in room["match"]
        if not room["match"]["pass"]:
            assert c["status"] != "approved" and c.get("hold")


def test_x909_audit_every_non_supplied_asset_has_template_fields():
    srcs = ("freepack", "cc0", "editorial", "concept", "discovery")
    for a in db.assets.find({"source": {"$in": srcs}}, {"_id": 0, "review": 1, "audience": 1}):
        r = a.get("review") or {}
        assert all(r.get(k) for k in ("provider", "licence", "landingURL", "authorisationEvidence", "permittedUses")), a
        if r.get("state") == "Unreviewed":
            assert a["audience"] == "Private"


def test_x921_concept_items_level_only(tok):
    it = db.items.find_one({"source": "concept"}, {"_id": 0})
    lv = it["approved_themes"][0]
    other = next(x for x in LV if x not in it["approved_themes"])
    s, r = call("GET", f"/library/items?theme={lv}&family={it['family']}&page_size=60", token=tok["consultant"])
    assert s == 200 and it["key"] in [x["key"] for x in r["items"]]
    s, r = call("GET", f"/library/items?theme={other}&family={it['family']}&page_size=60", token=tok["consultant"])
    assert it["key"] not in [x["key"] for x in r["items"]]
    rejected = db.concepts.find_one({"status": "rejected"}, {"id": 1})
    if rejected:
        assert not db.items.find_one({"concept_id": rejected["id"]})


def test_x922_check_fit_planning_only(tok):
    it = db.items.find_one({"source": "concept", "dimension_text": {"$ne": ""}}, {"_id": 0, "key": 1})
    s, r = call("POST", "/growth/check-fit", {"key": it["key"], "room_l_ft": 12, "room_w_ft": 10}, token=tok["consultant"])
    assert s == 200 and r["label"] == "Planning only" and r["verdict"] in ("Fits", "Tight", "Does not fit")
    bed = db.items.find_one({"family": "beds"}, {"_id": 0, "key": 1})
    s, r = call("POST", "/growth/check-fit", {"key": bed["key"], "room_l_ft": 7, "room_w_ft": 6}, token=tok["consultant"])
    assert s == 200 and "bed sizing" in r["basis"] and r["verdict"] != "Fits"
    assert call("POST", "/growth/check-fit", {"key": "nope:1", "room_l_ft": 10, "room_w_ft": 8}, token=tok["consultant"])[0] == 404
    assert call("POST", "/growth/check-fit", {"key": it["key"], "room_l_ft": 0, "room_w_ft": 8}, token=tok["consultant"])[0] == 422


def test_x920_five_distinct_kitchens_per_level():
    for lv in LV:
        keys = [next(s for s in db.room_styles.find_one({"id": f"{lv}-{n}:kitchen"})["slots"] if s["id"] == "kitchen")["included"]["item_key"] for n in range(1, 6)]
        assert len(set(keys)) == 5, (lv, keys)
        assert all(db.items.find_one({"key": k, "approved_themes": lv}) for k in keys)
        assert db.items.count_documents({"family": "kitchenrun", "approved_themes": lv}) >= 5


def test_x920_looks_updated_through_publish_flow_not_mutated():
    for lv in LV:
        # QA1 (stale after later flat-type clean-ups): fewer than the original 50 flat types remain — every look that was published again stays active at rev ≥ 2
        ids = db.package_revs.distinct("package_id", {"style_id": f"{lv}-5", "rev": 1, "status": "superseded"})
        live = set(db.packages.distinct("id", {"id": {"$in": ids}}))
        new = db.package_revs.count_documents({"style_id": f"{lv}-5", "status": "active", "rev": {"$gte": 2}, "package_id": {"$in": list(live)}})
        assert new == len(live) >= 30, (lv, new, len(live))
    assert "activated" in open("/app/backend/logs_kitchen_activation.jsonl").read()


def test_x919_wave1_plan_and_caps(tok):
    w = db.growth_waves.find_one({"name": "Wave 1"}, {"_id": 0})
    assert w["cap"] == 1536 and sum(p[2] for p in w["plan"]) == 1536 and w["concurrency"] <= 6
    assert {p[1] for p in w["plan"]} <= set(LV)
    s, r = call("GET", "/growth/settings", token=tok["owner"])
    assert s == 200 and r["daily_image_cap"] == 3500
    assert call("POST", "/growth/waves", {"name": "x", "families": ["sofas"], "level": "modern", "per_family": 1}, token=tok["consultant"])[0] == 403


def test_x923_approved_pass_count_once_guard():
    sigs = [c["signature"] for c in db.concepts.find({"status": "approved"}, {"signature": 1})]
    assert len(sigs) == len(set(sigs))
    for c in db.concepts.find({"status": "approved", "approved_by": "Studio pre-approval"}, {"vision": 1, "approval_label": 1}):
        assert c["vision"]["pass"] and c["approval_label"] == "Pre-approved — designer may reject"


def test_q398_library_48_grid_fast(tok):
    t = time.time()
    s, r = call("GET", "/library/items?page_size=48", token=tok["consultant"])
    assert s == 200 and len(r["items"]) == 48 and time.time() - t < 2.5
    assert "approved_themes_1" in db.items.index_information()


def test_iter21_fixes_checkfit_bed_detection_and_generating_guard(tok):
    s, r = call("POST", "/growth/check-fit", {"key": "bedside:23", "room_l_ft": 12, "room_w_ft": 10}, token=tok["consultant"])
    assert s == 400 or "bed sizing" not in r.get("basis", "")
    s, r = call("POST", "/growth/check-fit", {"key": "beds:01", "room_l_ft": 14, "room_w_ft": 12}, token=tok["consultant"])
    assert s == 200 and "king" in r["basis"]
    g = db.concepts.find_one({"status": "generating"}, {"id": 1, "level": 1})
    if g:
        assert call("PATCH", f"/growth/concepts/{g['id']}", {"level": g["level"], "approved": True}, token=tok["designer"])[0] in (409, 404)
    for w in db.growth_waves.find({"families": ["kitchenrun"]}, {"cap": 1}):
        assert w["cap"] == 2
