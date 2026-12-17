# MBR3: the paid path is blocked in tests (QA1), the Held tab shows the spend, other switches stay off.
import asyncio
import os
import sys

import httpx
import pytest

from conftest import BASE, client_for

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_paid_path_blocked_under_pytest():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import mbr3_ai
    from core import AppError
    with pytest.raises(AppError) as e:
        asyncio.run(mbr3_ai.guard())
    assert e.value.status == 423 and "QA1" in e.value.message


def test_held_tab_spend_and_switches():
    o = client_for("owner@vvinterio.test")
    m = o.get("/mb23/held").json()["mbr3"]
    assert m["cap_inr"] >= 1500 and 0 <= m["spent_inr"] <= m["cap_inr"] and m["images"] <= m["calls"] and m["per_image_inr"] == 6.16  # cap raised to ₹2,100 for MBR5 (shared)
    sw = o.get("/paid-ai").json()["switches"]
    assert not any(sw[k] for k in ("growth", "image_generation", "pitch_coach", "room_visualisation", "vv_original", "eng0_proof"))


@pytest.mark.parametrize("who,code", [("designer@vvinterio.test", 403), (None, 401)])
def test_switch_and_held_roles(who, code):
    c = client_for(who) if who else httpx.Client(base_url=BASE, timeout=30)
    assert c.patch("/paid-ai", json={"mbr3": False}).status_code == code
    if who is None:
        assert c.get("/mb23/held").status_code == 401
