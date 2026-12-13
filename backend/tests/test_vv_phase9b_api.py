# Cycle 9B supplementary API checks (read-only; no waves, no image generation)
import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
from smoke_api import call, login
from p7_fixture import db

LV = ("minimal", "modern", "royal")


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


# X9.22 bench spec note + bed basis via public API
def test_check_fit_bench_note(tok):
    s, r = call("POST", "/growth/check-fit", {"key": "benches:vv-bench-01", "room_l_ft": 10, "room_w_ft": 8}, token=tok["consultant"])
    print(r)
    assert s == 200 and r["label"] == "Planning only" and r.get("note") and "Measure" in r["note"]


def test_check_fit_bed_large_room_fits(tok):
    s, r = call("POST", "/growth/check-fit", {"key": "beds:01", "room_l_ft": 14, "room_w_ft": 12}, token=tok["consultant"])
    print(r)
    assert s == 200 and "bed sizing" in r["basis"] and r["verdict"] == "Fits"


def test_check_fit_validation(tok):
    for body in ({"key": "beds:01", "room_l_ft": -1, "room_w_ft": 8}, {"key": "beds:01", "room_l_ft": 61, "room_w_ft": 8}, {"key": "beds:01"}):
        assert call("POST", "/growth/check-fit", body, token=tok["consultant"])[0] == 422
    assert call("POST", "/growth/check-fit", {"key": "beds:01", "room_l_ft": 10, "room_w_ft": 8})[0] == 401


# X9.21 level-only for every concept item, WoA royal
def test_concepts_level_only_all_levels(tok):
    fams = {i["family"] for i in db.items.find({"source": "concept"}, {"family": 1})}
    for fam in list(fams)[:6]:
        for lv in LV:
            s, r = call("GET", f"/library/items?theme={lv}&family={fam}&page_size=60", token=tok["consultant"])
            assert s == 200
            for x in r["items"]:
                if x["key"].startswith("concept-"):
                    doc = db.items.find_one({"key": x["key"]}, {"approved_themes": 1})
                    assert lv in doc["approved_themes"], (lv, x["key"])


def test_woa_royal(tok):
    s, r = call("GET", "/woa/items?level=royal", token=tok["consultant"])
    assert s == 200
    for x in r["items"]:
        if x["key"].startswith("concept-"):
            assert "royal" in db.items.find_one({"key": x["key"]}, {"approved_themes": 1})["approved_themes"]
    s, r = call("GET", "/woa/items?level=royal&page=1", token=tok["consultant"])
    assert s == 200


# X9.23 wave reports
def test_waves_and_dashboard_reports(tok):
    s, r = call("GET", "/growth/waves", token=tok["owner"])
    assert s == 200
    w1 = next(w for w in r["waves"] if w.get("name") == "Wave 1")
    assert w1["status"] in ("running", "paused", "done")
    for w in r["waves"]:
        assert set(("generated", "approved", "review", "rejected", "duplicates", "images")) <= set(w["report"])
    s, d = call("GET", "/growth/dashboard", token=tok["owner"])
    assert s == 200 and all("report" in w for w in d["waves"])
    assert isinstance(d["images_generated"], int) and isinstance(d["duplicates_caught"], int)
