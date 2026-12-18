# JRN-925: no spend, nothing changed (read-only)
import httpx, pytest
from fm2_helpers import DB  # noqa: E402

B = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def h():
    r = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_no_spend(h):
    r = httpx.get(f"{B}/paid-ai", headers=h)
    assert r.status_code == 200, r.text
    sw = r.json()["switches"]
    assert sw["mbr3"] is False and sw["mbr4"] is False and sw["mbr5"] is False
    assert DB.ai_calls.count_documents({"kind": {"$nin": ["vibe2_image", "vibe3_image", "mbr6_image", "mbr6b_image"]}}) == 1810  # VIBE2/VIBE3 spend on their own ledger kinds and caps
    assert sw["vibe2"] is False
    cost = round(sum(x.get("cost_inr") or 0 for x in DB.ai_calls.find({"kind": {"$in": ["mbr3_image", "mbr4_image", "mbr5_image"]}}, {"cost_inr": 1})), 2)  # shared cap figure
    print("COST", cost)
    assert cost == 1983.52, cost


def test_vibe_is_separate_from_boards(h):
    r = httpx.get(f"{B}/inspiration/boards/MB-099", headers=h)
    assert r.status_code == 200
    assert DB.boards.count_documents({"code": "MB-099"}) == 1
