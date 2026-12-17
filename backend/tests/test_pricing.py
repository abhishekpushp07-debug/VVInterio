"""Pure pricing-engine tests: the 6 Phase-3 reference scenarios recomputed from the starter rate book."""
import os
import sys
from decimal import ROUND_HALF_UP, Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import pytest  # noqa: E402

import pricing  # noqa: E402
from core import AppError  # noqa: E402
from importers.ceiling import parse  # noqa: E402

SRC = parse(next((p for p in (f"/app/.vv_local/vv_source/VV-Interio_False-Ceiling-Catalogue.html", f"/opt/vv_source/VV-Interio_False-Ceiling-Catalogue.html") if __import__("os").path.exists(p)), f"/opt/vv_source/VV-Interio_False-Ceiling-Catalogue.html"))
TL = pricing.STARTER["ceiling"]["tier_level"]
RB = pricing.starter_with_ceiling([{"key": f"falseceiling:{x['key']}", "code": x["key"], "title": x["title"], "family": x.get("family"), "tier": x["tier"],
                                    "level": TL[x["tier"]], "low": int(x["lo"]) * 100, "high": int(x["hi"]) * 100} for x in SRC["items"]])


def rnd(paise, city=100, cont=0, gst=False):
    x = Decimal(paise) * Decimal(city) / 100 * (1 + Decimal(cont) / 100) * (Decimal("1.18") if gst else 1)
    return int((x / 100000).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 100000)


def col(res, key):
    return next(c for c in res["levels"] if c["key"] == key)


def q(res, key, level="modern"):
    return next(x for x in col(res, level)["lines"] if x["key"] == key)


def test_s1_kitchen_l_shape_base_run():
    res = pricing.compute(RB, "kitchen", {"shape": "l", "walls": {"a": 10, "b": 8}})
    assert res["quantities"]["base_run_rft"] == 16 and res["quantities"]["corners"] == 1
    sh = RB["kitchen"]["shutter"]["minimal"]
    ct = RB["kitchen"]["countertop"]["minimal"]
    low = 16 * 2.75 * sh["low"] + 16 * 0.8 * 2.25 * sh["low"] + 16 * ct["low"]
    assert col(res, "minimal")["total"]["low"] == rnd(low)


def test_s2_kitchen_u_loft_tall_gst_contingency_city():
    inp = {"shape": "u", "walls": {"a": 10, "b": 8, "c": 8}, "loft": True, "tall_units": 1}
    base = pricing.compute(RB, "kitchen", inp)
    assert base["quantities"]["base_run_rft"] == 22 and base["quantities"]["corners"] == 2
    for lvl in pricing.LEVELS:
        sh, ct = RB["kitchen"]["shutter"][lvl], RB["kitchen"]["countertop"][lvl]
        for k in ("low", "high"):
            sub = (22 * 2.75 + 17.6 * 2.25 + 14) * sh[k] + 26.4 * sh[k] * 70 // 100 + 22 * ct[k]
            assert col(base, lvl)["total"][k] == rnd(sub)
    res = pricing.compute(RB, "kitchen", {**inp, "gst": True, "contingency": 10, "city": "mumbai"})
    assert col(res, "royal")["total"]["high"] == rnd(col(base, "royal")["subtotal"]["high"], 115, 10, True)
    isl = pricing.compute(RB, "kitchen", {**inp, "island": True})
    assert isl["quantities"]["base_run_rft"] == 28
    app = pricing.compute(RB, "kitchen", {**inp, "appliances": {"chimney": 1, "hob": 1}})
    assert "Appliances" in app["included"] and "Appliances" not in app["not_included"]


def test_s3_wardrobe_sliding_ceiling_loft():
    inp = {"wardrobe_type": "sliding", "width": 8, "height": "ceiling", "loft": True, "level": "modern"}
    res = pricing.compute(RB, "wardrobe", inp)
    assert q(res, "shutter")["qty"] == 71.68 and q(res, "loft")["qty"] == 16
    r = RB["wardrobe"]["shutter"]["modern"]
    assert col(res, "modern")["subtotal"]["low"] == round(71.68 * r["low"]) + round(16 * r["low"] * 70 // 100)
    pu = pricing.compute(RB, "wardrobe", {**inp, "finish": "pu"})
    assert col(pu, "minimal")["total"] == col(res, "minimal")["total"] and col(pu, "royal")["total"] == col(res, "royal")["total"]
    assert q(pu, "shutter")["rate"]["low"] == round(r["low"] * 130 / 115)
    extra = pricing.compute(RB, "wardrobe", {**inp, "bed": "king", "side_tables": True, "paint": True, "L": 12, "W": 14})
    assert q(extra, "paint")["qty"] == 442
    with pytest.raises(AppError) as e:
        pricing.compute(RB, "wardrobe", {**inp, "width": 25})
    assert e.value.message == "Enter a width between 2 and 20 ft"


def test_s4_living_room():
    res = pricing.compute(RB, "living", {"L": 14, "W": 18, "tv_style": "wall_panel", "tv_width": 8, "crockery_width": 4, "shoe_width": 3, "false_ceiling": True})
    assert q(res, "ceiling")["qty"] == 252 and q(res, "tv")["qty"] == 56 and q(res, "crockery")["qty"] == 28 and q(res, "shoe")["qty"] == 10.5
    sofa = pricing.compute(RB, "living", {"L": 14, "W": 18, "loose": {"sofa_3_2": 1, "dining_6": 1}})
    assert "Loose furniture" in sofa["included"]


def test_s5_ceiling_design_rate():
    d = next(x for x in RB["ceiling"]["designs"] if x["title"] == "Classic Perimeter Cove")
    assert (d["low"], d["high"]) == (11500, 17500)
    res = pricing.compute(RB, "ceiling", {"area": 150, "ceiling_design": d["key"]})
    assert res["picked"] == "minimal"
    ln = q(res, "ceiling", "minimal")
    assert ln["amount"] == {"low": 1725000, "high": 2625000}
    assert col(res, "minimal")["total"] == {"low": rnd(1725000), "high": rnd(2625000)}


def test_s6_full_home_per_room():
    inp = {"bhk": "3", "rooms": {"dining": False, "puja": False, "foyer": False, "bathrooms": False, "balcony": False},
           "level_mode": "per_room", "level": "modern", "room_levels": {"living": "royal"}}
    res = pricing.compute(RB, "full_home", inp)
    assert res["quantities"]["carpet_sqft"] == 1300
    rooms = {x["room"] for x in res["mix"]["lines"]}
    assert rooms == {"Living", "Kitchen", "Bedroom 1", "Bedroom 2", "Bedroom 3"}
    assert all(x["level"] == ("royal" if x["room"] == "Living" else "modern") for x in res["mix"]["lines"])
    assert {r["name"]: r["level"] for r in res["quantities"]["rooms"]} == {"Living": "royal", "Kitchen": "modern", "Bedroom 1": "modern", "Bedroom 2": "modern", "Bedroom 3": "modern"}
    one = pricing.compute(RB, "full_home", {**inp, "level_mode": "one", "level": "minimal"})
    assert all(r["level"] == "minimal" for r in one["quantities"]["rooms"])
    for c in [*res["levels"], res["mix"]]:
        assert c["total"]["low"] == rnd(sum(x["qty"] * x["rate"]["low"] for x in c["lines"]))
    with pytest.raises(AppError):
        pricing.compute(RB, "full_home", {"bhk": "3", "carpet": 120})
    with pytest.raises(AppError) as e:
        pricing.compute(RB, "full_home", {"bhk": "1", "rooms": {r: False for r in ["living", "dining", "kitchen", "bedroom_1", "puja", "foyer", "bathrooms", "balcony"]}})
    assert e.value.message == "Pick at least one room"


def test_full_home_every_bhk_defaults_price():
    for bhk in ("1", "2", "3", "4", "5"):
        res = pricing.compute(RB, "full_home", {"bhk": bhk})
        assert res["quantities"]["carpet_sqft"] == RB["full_home"]["carpet_default"][bhk]
        assert all(c["total"]["low"] > 0 for c in res["levels"])


def test_validation_messages():
    with pytest.raises(AppError) as e:
        pricing.compute(RB, "kitchen", {"shape": "l", "walls": {"a": 45, "b": 8}})
    assert e.value.message == "Enter a wall length between 3 and 30 ft"
    bad = {**RB, "tv_unit": {**RB["tv_unit"], "modern": {"low": 500000, "high": 100}}}
    assert pricing.validate_rates(bad) == ["tv_unit.modern"]


def report():
    rows = [("Kitchen L 10×8", "kitchen", {"shape": "l", "walls": {"a": 10, "b": 8}}),
            ("Kitchen U 10/8/8 + loft + 1 tall", "kitchen", {"shape": "u", "walls": {"a": 10, "b": 8, "c": 8}, "loft": True, "tall_units": 1}),
            ("Wardrobe sliding 8 ft, ceiling, loft (Modern)", "wardrobe", {"wardrobe_type": "sliding", "width": 8, "height": "ceiling", "loft": True, "level": "modern"}),
            ("Living 14×18, TV wall panel 8, crockery 4, shoe 3, ceiling", "living", {"L": 14, "W": 18, "tv_style": "wall_panel", "tv_width": 8, "crockery_width": 4, "shoe_width": 3, "false_ceiling": True}),
            ("Ceiling Classic Perimeter Cove 150 sq ft", "ceiling", {"area": 150, "ceiling_design": "falseceiling:prem-001"}),
            ("Full home 3 BHK 1,300, Living Royal, rest Modern", "full_home", {"bhk": "3", "rooms": {"dining": False, "puja": False, "foyer": False, "bathrooms": False, "balcony": False}, "level_mode": "per_room", "level": "modern", "room_levels": {"living": "royal"}})]
    for name, f, inp in rows:
        r = pricing.compute(RB, f, inp)
        cells = [f"{c['label']} {c['total']['low'] // 100:,}–{c['total']['high'] // 100:,}" for c in r["levels"]]
        if r["mix"]:
            cells.append(f"Mix {r['mix']['total']['low'] // 100:,}–{r['mix']['total']['high'] // 100:,}")
        print(name, "|", " | ".join(cells))


if __name__ == "__main__":
    report()
