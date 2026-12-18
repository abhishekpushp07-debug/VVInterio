"""VIBE2 tscheck: the vibe2 AI path can never spend under tests; switch is separate, default OFF; MBR cap untouched."""
import asyncio
import os
import sys

import pytest

sys.path.insert(0, "/app/backend")
__import__("dotenv").load_dotenv("/app/backend/.env")


def test_vibe2_switch_listed_and_off(owner):
    r = owner.get("/paid-ai")
    assert r.status_code == 200
    sw = r.json()["switches"]
    assert sw["vibe2"] is False
    assert not any(sw[k] for k in ("mbr3", "mbr4", "mbr5"))


def test_vibe2_guard_refuses_under_tests():
    import vibe2_ai as A
    from core import AppError
    assert os.environ.get("VV_TESTS") == "1"
    with pytest.raises(AppError) as e:
        asyncio.run(A.guard())
    assert "never made under tests" in str(e.value.detail if hasattr(e.value, "detail") else e.value)


def test_vibe2_cap_separate_from_mbr():
    import mbr3_ai
    import vibe2_ai as A
    assert A.CAP_INR == 1500.0 and A.KIND == "vibe2_image" and A.KIND not in mbr3_ai.KINDS.values()
    assert A.CREDIT["name"] == "AI-made for VV Interio"


def test_v27_apartment_truth_and_same_shoot():
    import vibe1_compose as V
    assert not V.apartment_ok({"title": "Villa living with garden view", "tags": []})
    assert V.apartment_ok({"title": "Living room, real estate listing", "tags": []})
    assert V.apartment_ok({"title": "AI-made living · Lake Blue", "kind": "ai"})
    a = {"credit": {"name": "x"}, "room_class": "living", "palette": [{"hex": "#DDD8D0", "w": 1}]}
    assert V.same_shoot(a, dict(a)) and not V.same_shoot(a, {**a, "room_class": "kitchen_l"})
    d = V.db()
    P = {p["id"]: p for p in d.pictures.find({}, V.FIELDS)}
    for b in d.vibe_boards.find({"status": "approved"}, {"rows": 1, "id": 1}):
        ps = [P[p["picture_id"]] for r in b["rows"] for p in r["pictures"] if p["picture_id"] in P]
        assert all(V.apartment_ok(p) for p in ps), b["id"]
        assert not any(V.same_shoot(x, y) for k, x in enumerate(ps) for y in ps[k + 1:]), b["id"]


def test_v28_variety_cap_all_pictures():
    from collections import Counter
    import vibe1_compose as V
    use, lead = Counter(), Counter()
    for b in V.db().vibe_boards.find({"status": "approved"}, {"rows": 1}):
        for r in b["rows"]:
            for i, p in enumerate(r["pictures"]):
                use[p["picture_id"]] += 1
                lead[p["picture_id"]] += i == 0
    assert max(use.values()) <= 6 and max(lead.values()) <= 3


def test_v25_one_teepee_kids_room_per_poster():
    import vibe1_compose as V
    a = {"room_class": "kids", "vibe2_prompt": "a kids room with a play teepee", "credit": {"name": "AI-made for VV Interio"}}
    assert V.same_shoot(a, dict(a)) and not V.same_shoot(a, {**a, "vibe2_prompt": "bunk bed"})


def test_v25_marked_twins_never_share_a_poster():
    import vibe1_compose as V
    assert V.same_shoot({"id": "a", "twins": ["b"]}, {"id": "b"}) and V.same_shoot({"id": "b"}, {"id": "a", "twins": ["b"]})


def test_v25_western_lofts_out_but_loft_beds_ok():
    import vibe1_compose as V
    assert not V.apartment_ok({"title": "living room, loft, factory windows", "tags": []})
    assert V.apartment_ok({"title": "kids room with a loft bed", "tags": []})


def test_bc1_two_strikes_drops_row_and_141_balcony_capped():
    import vibe1_compose as V
    from pymongo import MongoClient
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    vid = "VB-tscheck-strikes"
    d.vibe_boards.insert_one({"id": vid, "status": "composed", "rows": [{"room": "Living", "source": True, "pictures": [{"picture_id": "tsk-src"}]},
                                                                        {"room": "Dining", "source": False, "pictures": [{"picture_id": "tsk-a"}, {"picture_id": "tsk-b"}]}]})
    try:
        V.note_row_reject(d, "tsk-src", "t")  # the board's own source picture never counts
        V.note_row_reject(d, "tsk-a", "t")
        assert not d.vibe_row_drops.find_one({"vibe_id": vid})
        V.note_row_reject(d, "tsk-b", "t")
        assert d.vibe_row_drops.find_one({"vibe_id": vid, "room": "Dining", "source": False})
    finally:
        d.vibe_boards.delete_one({"id": vid}); d.vibe_row_rejects.delete_many({"vibe_id": vid}); d.vibe_row_drops.delete_many({"vibe_id": vid})
    b = d.vibe_boards.find_one({"id": "VB-MB-141"}, {"_id": 0, "rows": 1})
    assert [len(r["pictures"]) for r in b["rows"] if r["room"] == "Balcony"] == [1]
