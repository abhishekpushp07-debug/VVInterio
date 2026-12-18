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
