# HJ1: Home Jewels pipeline rules + review roles. Tiny local images only — never AI, never an external source.
import io
import os
import sys
import uuid

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from fm2_helpers import DB  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import hj1  # noqa: E402


def img(w, h, flat=False):
    im = Image.new("RGB", (w, h), (180, 140, 90))
    if not flat:
        d = ImageDraw.Draw(im)
        for i in range(0, w, 200):
            d.rectangle([i, 0, i + 100, h], fill=(240, 230, 210))
    return im


def test_prefilter_size_words_and_flat():
    assert hj1.prefilter(img(1000, 700)) == "small"
    assert hj1.prefilter(img(1600, 1100), "woman holding a vase") == "prefilter"
    assert hj1.prefilter(img(1600, 1100), "hotel lobby chandelier") == "prefilter"
    assert hj1.prefilter(img(1600, 1100, flat=True)) == "prefilter"
    assert hj1.prefilter(img(3000, 1100)) == "prefilter"  # panorama
    assert hj1.prefilter(img(1600, 1100), "brass urli with flowers") is None


def test_verdict_reasons():
    ok = {"decor_item": True, "hero_fully_visible": True, "category_match": True, "sharp": True, "fit": 8, "beauty": 8}
    assert hj1.verdict(ok) is None
    for k, why in (("people", "people"), ("deity_or_statue", "deity"), ("text_logo_watermark", "text"), ("commercial_space", "commercial"), ("outdoor", "outdoor"), ("cgi_or_warped", "cgi"), ("dark_or_cluttered", "look"), ("abstract_or_macro", "abstract"), ("mockup", "mockup")):
        assert hj1.verdict({**ok, k: True}) == why
    assert hj1.verdict({**ok, "decor_item": False}) == "no_item"
    assert hj1.verdict({**ok, "category_match": False}) == "wrong_category"
    assert hj1.verdict({**ok, "fit": 4}) == "fit"
    assert hj1.verdict({**ok, "sharp": False}) == "beauty"
    assert set(hj1.REASONS) >= {"small", "duplicate", "prefilter", "people", "deity", "text", "commercial", "outdoor", "cgi", "no_item", "fit", "beauty"}


def test_categories_and_roles_and_undo():
    o, d, c = client_for("owner@vvinterio.test"), client_for("designer@vvinterio.test"), client_for("consultant@vvinterio.test")
    cats = o.get("/hj/categories").json()["categories"]
    live = {x["key"] for x in cats if not x["excluded"]}
    assert len(live) >= 20 and {"jhoomar", "vases", "planters"} <= live
    assert {x["key"]: x["excluded"] for x in cats}["shoe_racks"].startswith("PROD1")  # clashes are shown as Excluded
    assert c.get("/hj/categories").status_code == 403 and c.get("/hj/items").status_code == 403 and d.get("/hj/items").status_code == 200
    assert not {"sofa", "wardrobe", "tv_unit"} & {x["key"] for x in cats}
    iid = "tscheck-hj-" + uuid.uuid4().hex[:8]
    DB.hj_items.insert_one({"id": iid, "category": "vases", "status": "ready", "title": "tscheck vase", "score": 0})
    try:
        assert c.post("/hj/items/review", json={"ids": [iid], "action": "hold"}).status_code == 403
        assert d.post("/hj/items/review", json={"ids": [iid], "action": "approve"}).status_code == 403
        r = d.post("/hj/items/review", json={"ids": [iid], "action": "hold"}).json()
        assert r["updated"] == 1 and DB.hj_items.find_one({"id": iid})["status"] == "held" and r["message"].startswith("1 picture ")
        assert d.post(f"/hj/undo/{r['undo']}").json()["restored"] == 1 and DB.hj_items.find_one({"id": iid})["status"] == "ready"
        assert o.post("/hj/items/review", json={"ids": [iid], "action": "approve"}).json()["updated"] == 1
        assert c.post("/hj/run").status_code == 403 and d.post("/hj/run").status_code == 403
        assert o.get("/hj/run").json()["cap_inr"] == 1000
    finally:
        DB.hj_items.delete_one({"id": iid})
        DB.hj_undo.delete_many({"before.id": iid})


def test_no_ai_call_when_switch_off_or_cap_reached(monkeypatch):
    import asyncio
    import paid_ai
    import pytest
    from core import AppError

    async def off(_):
        return False

    async def on(_):
        return True

    async def full():
        return 1000.0
    monkeypatch.setattr(paid_ai, "is_on", off)
    with pytest.raises(AppError) as e:
        asyncio.run(hj1.judge(b"", "Vases"))
    assert e.value.status == 423
    monkeypatch.setattr(paid_ai, "is_on", on)
    monkeypatch.setattr(hj1, "spent", full)
    with pytest.raises(AppError) as e:
        asyncio.run(hj1.judge(b"", "Vases"))
    assert e.value.status == 423 and "cap" in e.value.message


def test_home_jewels_stay_out_of_client_surfaces():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    users = [f for f in os.listdir(here) if f.endswith(".py") and f not in ("hj1.py", "hj2.py", "hj2_bundle.py", "hj2b.py", "hj3.py", "fresh1.py", "roomplan.py", "sto3.py", "lib1.py", "hj4.py", "hj5.py", "live1.py") and "hj_items" in open(os.path.join(here, f)).read()]
    assert users == []  # roomplan (SEL1) reads APPROVED only; sto3 = Owner-only Supabase cleanup; lib1 = Studio image library; hj4 / hj5 = Studio upload + collector; live1 = Owner Live setup count. Otherwise only Studio (hj1/hj2), the production bundle (+ its Owner panel hj2b), Fresh start's Kept count and HJ3's approved-only store read hj_items
    src = open(os.path.join(here, "hj3.py")).read()
    assert src.count("db.hj_items.find(") == 1 and '{"status": "approved"' in src  # HJ3: families, TV and share only ever see APPROVED jewels
