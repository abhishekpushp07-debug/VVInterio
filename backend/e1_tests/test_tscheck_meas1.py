"""MEAS1 (Phase 45): feet + inches everywhere. 0 paid AI; calculator calls are free maths."""
import math
import re

import httpx
from conftest import BASE

SRC = "/app/frontend/src"
FT_PER_M = 1 / 0.3048


def join(ft, inch):  # mirrors lib/ftin.js
    return (float(ft or 0)) + (float(inch or 0)) / 12


def split(x):
    ft = math.floor(x or 0)
    inch = round(((x or 0) - ft) * 12)
    if inch == 12:
        ft, inch = ft + 1, 0
    return ft, inch


def roll(ft, inch):  # mirrors FtIn's blur roll-over
    return ft + math.floor(inch / 12), inch % 12


def read(p):
    return open(f"{SRC}/{p}").read()


def calc(flow, inputs):
    r = httpx.post(f"{BASE}/public/calc", json={"flow": flow, "inputs": inputs}, timeout=60)
    assert r.status_code == 200, r.text
    d = r.json()
    return {k: v for k, v in d.items() if "photo" not in k}


def test_helpers_are_the_shared_lib():
    s = read("lib/ftin.js")
    assert "export const join = (ft, inch) => (Number(ft) || 0) + (Number(inch) || 0) / 12;" in s
    assert "export const FT_PER_M = 1 / 0.3048;" in s
    assert 'export { ftin, join, split } from "../../lib/ftin";' in read("components/sim/RoomsEditor.jsx")
    assert "const ftIn =" not in read("pages/vv/spaces.jsx")


def test_store_10_6_show_10_6_and_rollover():
    assert join(10, 6) == 10.5 and split(10.5) == (10, 6)
    assert roll(10, 14) == (11, 2) and split(join(10, 14)) == (11, 2)
    assert join(10, 6.5) == 10 + 6.5 / 12 and join(10, "") == 10


def test_old_metre_rows_show_converted():
    assert split(4.2 * FT_PER_M) == (13, 9)
    assert split(3.6 * FT_PER_M) == (11, 10)


def test_quotation_identical_for_ft_in_and_decimal_ft():
    assert calc("wardrobe", {"wardrobe_type": "swing", "width": join(7, 6), "height": "standard", "level": "modern"}) == calc("wardrobe", {"wardrobe_type": "swing", "width": 7.5, "height": "standard", "level": "modern"})
    k = {"shape": "l", "city": "pune"}
    assert calc("kitchen", {**k, "walls": {"a": join(10, 0), "b": join(8, 6)}}) == calc("kitchen", {**k, "walls": {"a": 10, "b": 8.5}})
    a = calc("kitchen", {**k, "walls": {"a": join(10, 0), "b": join(8, 6)}, "island": True, "island_length": join(6, 3)})
    assert a == calc("kitchen", {**k, "walls": {"a": 10, "b": 8.5}, "island": True, "island_length": 6.25})


def test_no_ft_only_or_metre_length_inputs_left():
    for p in ["components/calc/RoomSteps.jsx", "components/calc/KitchenSteps.jsx"]:
        s = read(p)
        assert not re.search(r'<NumberField[^>]*unit="ft"', s), p
        assert "Metres" not in s, p
    assert '["ft", "m"]' not in read("pages/vv/spaces.jsx")
    assert '"Other unit"' in read("pages/p4/Layouts.jsx")
    for p in ["pages/p5/YourFlat.jsx", "components/CheckFit.jsx", "components/FlatQuickEntry.jsx", "pages/p4b/Looks.jsx", "pages/p4b/FlatTypeLibrary.jsx"]:
        assert "<FtIn" in read(p), p
