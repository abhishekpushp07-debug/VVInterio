# MBR5 acceptance (read-only; never toggles paid switches, never decides boards, never generates)
import json

import pytest

from conftest import client_for
from fm2_helpers import DB

REJECTED = {"MB-428", "MB-404"}
FIXED_OUT = {"MB-512", "MB-190", "MB-506",  # M5.7a: rejected after root's full-resolution check (iteration_61)
             "MB-383", "MB-407", "MB-427", "MB-448", "MB-449", "MB-459", "MB-483",  # M5.7c: own full-res re-review, no clean recompose
             "MB-474", "MB-123"}  # M5.7g: tester full-res check (iteration_77)
FIXED_OUT_SHIPPED = {"MB-216"}  # M5.7h: shipped in v8, so its row stays and a guarded fix hides it


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_qa1_blocks_mbr5_calls():
    import asyncio
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import mbr3_ai
    from core import AppError
    with pytest.raises(AppError) as e:
        asyncio.run(mbr3_ai.guard("mbr5"))
    assert e.value.status == 423


def test_shared_cap_2100_and_spend(o):
    s = o.get("/mb23/held").json()["mbr3"]
    assert s["cap_inr"] == 2100 and s["spent_inr"] == 1983.52 <= 2100 and s["images"] == 322
    assert s["phases"]["mbr5"] == {"spent_inr": 511.28, "calls": 83, "images": 83}
    assert round(sum(x["spent_inr"] for x in s["phases"].values()), 2) == s["spent_inr"]
    assert DB.ai_calls.count_documents({"kind": "mbr5_image"}) == 83


def test_switch_off(o):
    sw = o.get("/paid-ai").json()["switches"]
    assert sw["mbr3"] is False and sw["mbr4"] is False and sw["mbr5"] is False


def test_review_rounds_and_rejects(o):
    r = o.get("/mb23/review", params={"phase": "MBR5"}).json()
    assert r["rounds"] == [{"round": 1, "approved": 0, "rejected": 1}, {"round": 2, "approved": 3, "rejected": 1}, {"round": 3, "approved": 0, "rejected": 3}, {"round": 4, "approved": 5, "rejected": 7}, {"round": 5, "approved": 0, "rejected": 2}, {"round": 6, "approved": 1, "rejected": 0}]
    for c in REJECTED | FIXED_OUT:
        b = DB.boards.find_one({"code": c}, {"mb23_status": 1, "hidden": 1, "mb23_review": 1})
        assert b["mb23_status"] == "rejected" and b["hidden"] is True and b["mb23_review"]["reason"], c


def test_mbr5_boards_in_meeting_and_gallery(o):
    bs = {b["code"] for b in DB.boards.find({"mbr5": "rescued", "mb23_status": "approved"}, {"code": 1})}
    moved = DB.boards.count_documents({"mbr5": "rescued", "mbr6": {"$regex": "^held"}})  # MBR6: held for a truth fix
    assert len(bs) + moved == 9  # M5.7g: MB-474, MB-123 rejected; 21 approved in M5.3, 3 rejected in M5.7a, 7 more in M5.7c (6 recomposed and re-approved in round 4)
    lib = {x["code"] for x in o.get("/families/1741ed7d2279/posters").json()["posters"] if x.get("collection") == "Board library"}
    g = set(o.get("/inspiration/boards", params={"per": 1}).json()["order"])
    assert bs <= lib and bs <= g and not (lib | g) & (REJECTED | FIXED_OUT)
    for c in ("MB-348", "MB-392"):  # recomposed twice; the pictures blocked in M5.7c are not in the live renders
        r = DB.poster_renders.find_one({"id": DB.boards.find_one({"code": c})["mb23_credit_render"]}, {"used": 1})
        assert not {v.split(":", 1)[1] for v in r["used"].values()} & {"c7d0d71c51fb", "f01aceec8ec1", "9e3264c1c7a8", "10bed0275679"}, c
    for b in DB.boards.find({"code": {"$in": list(bs)}}, {"code": 1, "mb23_credits": 1}):
        ai = [c for c in b["mb23_credits"] if c.get("source") == "AI (Gemini)"]
        assert all(c["name"] in ("AI-made picture · VV Interio", "AI-made for VV Interio") for c in ai), b["code"]  # MBR6 may place VIBE AI photos


def test_pack_v13_add_only():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import prod_pack
    p = prod_pack.read_pack()
    assert p["version"] >= 13 and [f["code"] for f in p["fixes"]][:1] == ["MB-002"]
    d = json.load(open("/app/memory/product/mbr5/pack_diff_v12_v13.json"))
    assert d.pop("swaps_same") and d.pop("fixes_same") and all(v["removed"] == 0 == v["changed"] for v in d.values()) and d["boards"]["added"] == 21
    g = json.load(open("/app/memory/product/mbr2/guard_diff_mbr5_before_mbr5_after.json"))
    assert g["approved"] == 0 == g["non_library"] and g["approved_now"] == 436
    assert json.load(open("/app/memory/product/mbr5/pack_swap_proof.json"))["ok"]



def test_title1_arch_titles_clear_and_swapped():
    M = "/app/memory/product/mbr5"
    before, after = json.load(open(f"{M}/title_before.json")), json.load(open(f"{M}/title_applied.json"))
    assert len(before["overlap_or_touch_lt8px"]) == 154 and after["overlap_or_touch_lt8px"] == [] == after["overflow"] and min(r["gap_px"] for r in after["rows"]) >= 24
    d = json.load(open(f"{M}/title_diff.json"))
    assert d["ok"] == 154 == len(d["rows"]) and d["keep_old"] == [] and all(r["outside_bbox"] is None for r in d["rows"])
    live = 0
    for r in d["rows"]:
        b = DB.boards.find_one({"code": r["code"]}, {"mb23_status": 1, "mb23_credit_render": 1, "mbr6": 1})
        if b.get("mbr6"):  # MBR6 truth sweep re-rendered or held it later
            live += 1
            continue
        if b["mb23_status"] == "approved" and b["mb23_credit_render"] == r["new"]:
            live += 1
            assert DB.poster_renders.find_one({"id": r["old"]})["title1_replaced_by"] == r["new"]
    assert live >= 140  # 154 swapped; boards rejected / recomposed later in M5.7c moved on
    import posters_templates as PT
    assert "overlap" in PT.FIT_JS


def test_mb474_renamed():
    b = DB.boards.find_one({"code": "MB-474"}, {"name": 1, "name_was": 1, "mb23_credit_render": 1, "mb23_status": 1})
    assert b["name"] == "Goan Coastal Dining" and b["name_was"] == "Goan Coastal Porch" and b["mb23_credit_render"] == "MB-474-v2-washi-t1"
    assert b["mb23_status"] == "rejected"  # M5.7g: the tester found a house-museum r1; no clean recompose


def test_pack_v14_proofs_and_guard():
    import prod_pack
    p = prod_pack.read_pack()
    assert p["version"] >= 15 and [f["code"] for f in p["fixes"]] == ["MB-002"] + prod_pack.FIX_V15
    pr = json.load(open("/app/memory/product/mbr5/pack_proof_v15.json"))  # M5.7h: v15 supersedes the v14 proof
    assert pr["ok"] and pr["swap_boards"] == 345 == pr["upgrade"]["on_new"] and pr["title1_swaps"] == 134 and pr["rejected_m57_in_pack"] == []
    assert all(v["removed"] == 0 == v["changed"] for v in pr["v8_to_v14"].values())  # key name kept: the current pack against shipped v8
    assert pr["fresh_after_second"] == pr["fresh"] and pr["owner_edited_MB-001"]["still_old_render"] and pr["owner_edited_MB-240"] == "Owner kept porch"
    fx = pr["upgrade_fix_boards"]
    assert fx["MB-216"][2] == "rejected" and fx["MB-216"][3] and all(v[1] == "Goan Coastal Porch" and v[4] and v[0] != v[1] for c, v in fx.items() if c != "MB-216")
    codes = {b["code"] for b in p["collections"]["boards"]}
    assert not codes & (REJECTED | FIXED_OUT)
    for name in ("guard_m57.json", "guard_m57h.json"):
        g = json.load(open(f"/app/memory/product/mbr5/{name}"))
        assert g["approved"]["non_target"] == [] == g["approved_renders"]["non_target"] and g["ai_calls_same"] and g["non_target_real"] == 0


def test_m57h_repeats_and_retitles():
    r = json.load(open("/app/memory/product/mbr5/repeats_m57h.json"))
    assert len(r["3d_render_25f9dce1331b"]) <= 3 and r["mbr5_pictures_max"] <= 3 and r["mbr5_pictures_over_3"] == {}
    assert DB.pictures.find_one({"id": "c1dd55cefecc"})["status"] == "Rejected"
    b = DB.boards.find_one({"code": "MB-216"}, {"mb23_status": 1, "hidden": 1, "poster_pool": 1})
    assert b["mb23_status"] == "rejected" and b["hidden"] is True and "c1dd55cefecc" not in (b.get("poster_pool") or [])
    m = DB.boards.find_one({"code": "MB-432"}, {"mb23_status": 1, "mb23_credit_render": 1, "mbr6": 1})
    used = DB.poster_renders.find_one({"id": m["mb23_credit_render"]})["used"].values()
    assert (m["mb23_status"] == "approved" or str(m.get("mbr6")).startswith("held")) and "picture:a2353d68efe3" not in used  # MBR6 may hold it
    d = json.load(open("/app/memory/product/mbr5/retitle_m57h.json"))
    assert d["ok"] == 8 == len(d["rows"]) and all(x["outside_bbox"] is None for x in d["rows"])
    for x in d["rows"]:
        b = DB.boards.find_one({"code": x["code"]}, {"name": 1, "name_was": 1, "mb23_credit_render": 1, "mbr6": 1})
        assert b["name"] == x["name"] != "Goan Coastal Porch" == b["name_was"] and (b["mb23_credit_render"] == x["new"] or b.get("mbr6"))  # MBR6 re-rendered later
