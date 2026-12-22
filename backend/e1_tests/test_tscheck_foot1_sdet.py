# FOOT1 SDET acceptance (read-only)
import json, re
import httpx, fitz, pytest
from conftest import BASE, client_for
from fm2_helpers import DB, approved  # noqa: E402
AI0 = DB.ai_calls.count_documents({"mock": {"$ne": True}})  # TST1: ledger at module start

CODES = ["MB-001", "MB-002", "MB-063", "MB-176", "MB-529"]


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def posters(o):
    return {p["code"]: p for p in o.get("/families/efa12c7b5c58/posters").json()["posters"]}


@pytest.mark.parametrize("code", CODES)
def test_footer_once(o, posters, code):
    if code not in posters:  # TST1: rule on the live library — a board MBR6 held has no meeting poster now
        pytest.skip(f"{code} is not an approved meeting poster now")
    rid = posters[code]["id"]
    res = o.get(f"/posters/renders/{rid}/pdf", follow_redirects=True)
    assert res.status_code == 200
    t = "".join(p.get_text() for p in fitz.open(stream=res.content, filetype="pdf"))
    assert "MB-MB" not in t and t.count(code) == 1, t[-200:]


def test_meeting_count(posters):
    lib = [c for c, p in posters.items() if p.get("collection") == "Board library"]
    assert len(lib) >= approved() - 2  # TST1: live approved library, not the 423 snapshot
    st = {b["code"]: b.get("mb23_status") for b in DB.boards.find({"code": {"$in": lib}}, {"code": 1, "mb23_status": 1})}
    assert all(v == "approved" for v in st.values()), {k: v for k, v in st.items() if v != "approved"}


def test_held(o):
    h = o.get("/mb23/held").json()
    assert h["held"] == len(h["rows"]) and not h["failed"] and sum(p["spent_inr"] for p in h["mbr3"]["phases"].values()) <= h["mbr3"]["cap_inr"] + 1  # TST1: live rule — spend stays within the cap


def test_pixel_diff():
    d = json.load(open("/app/memory/product/foot1/diff.json"))
    r = d["rows"]
    assert len(r) == 385 and all(x["ok"] and x["outside_max"] == 0 for x in r)


def test_spend_rights(o):
    assert DB.ai_calls.count_documents({"mock": {"$ne": True}}) == AI0  # TST1: rule — this module adds no paid AI calls (the ledger grows only through Owner-approved runs)
    sw = o.get("/paid-ai").json()["switches"]
    assert not sw.get("mbr3") and not sw.get("mbr4")
    d = client_for("designer@vvinterio.test")
    assert d.post("/mb23/boards/MB-063/review", json={"decision": "approve"}).status_code == 403
    assert httpx.get(f"{BASE}/mb23/held").status_code == 401
