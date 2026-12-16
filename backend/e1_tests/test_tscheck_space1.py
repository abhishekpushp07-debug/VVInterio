# SPACE1: product sizes, spacing layers, status words, room summary and the private quantity basis — all from the fit engine (no prices).
import json
import re

import httpx
import pytest

from conftest import BASE, client_for

GM_C1102 = "5c8e99951de3"
FID = "1741ed7d2279"  # the suites' own Present test family (GM C-1102)
MM2_PER_SQFT = 304.8 ** 2


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def staff_view(owner):
    lid = owner.get(f"/asset1/suggest/{GM_C1102}").json()["layout_id"]
    return owner.get(f"/fit/layouts/{lid}").json()


def options(view):
    rooms = view["rooms"] if isinstance(view, dict) else view
    return [o for r in rooms for c in r["categories"] for o in c["options"]]


def test_status_and_summary_agree_with_engine(staff_view):
    opts = options(staff_view)
    assert opts and all(o["space"]["status"] in ("Comfortable", "Tight", "Not workable") for o in opts)
    for o in opts:
        s = o["space"]
        assert s["colour"] == {"Comfortable": "blue", "Tight": "amber", "Not workable": "red"}[s["status"]]  # no green
        assert (s["status"] == "Tight") == ("rule relaxed" in (o.get("spec") or ""))  # Tight = fitted only under the engine's relaxed rule
        used = sum(int(a) * int(b) for a, b in (re.match(r"(\d+) × (\d+)", it["size_mm"]).groups() for it in s["items"])) / MM2_PER_SQFT
        assert abs(s["built_sqft"] - s["free_sqft"] - used) < 0.3
        if s["narrowest"] and s["status"] != "Not workable":
            assert s["narrowest"]["gap_mm"] >= s["narrowest"]["need_mm"] - 1


def test_layers_and_meeting_payload(owner, staff_view):
    o = options(staff_view)[0]
    classic = httpx.get(f"{BASE}/fit/sketch/{o['id']}.png", timeout=60)
    both = httpx.get(f"{BASE}/fit/sketch/{o['id']}.png?sizes=1&spacing=1", timeout=60)
    plain = httpx.get(f"{BASE}/fit/sketch/{o['id']}.png?sizes=0&spacing=0", timeout=60)
    assert classic.status_code == both.status_code == plain.status_code == 200
    assert len({classic.content, both.content, plain.content}) == 3
    meet = owner.get(f"/families/{FID}/fit").json()
    txt = json.dumps(meet)
    assert '"space"' in txt and '"basis"' not in txt and '"quantity"' not in txt  # quantities never reach the meeting / TV


def test_quantities_owner_consultant_only(owner, staff_view):
    oid = options(staff_view)[0]["id"]
    r = owner.get(f"/fit/options/{oid}/quantities")
    assert r.status_code == 200 and r.json()["rows"] and all(q["basis"] in ("rft", "sqft", "nos") and "price" not in q for q in r.json()["rows"])
    assert client_for("consultant@vvinterio.test").get(f"/fit/options/{oid}/quantities").status_code == 200
    assert client_for("designer@vvinterio.test").get(f"/fit/options/{oid}/quantities").status_code == 403
    assert httpx.get(f"{BASE}/fit/options/{oid}/quantities", timeout=30).status_code == 401
