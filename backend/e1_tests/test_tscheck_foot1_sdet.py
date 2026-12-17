# FOOT1 SDET acceptance (read-only)
import json, re
import httpx, fitz, pytest
from conftest import BASE, client_for
from fm2_helpers import DB

CODES = ["MB-001", "MB-002", "MB-063", "MB-176", "MB-529"]


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def posters(o):
    return {p["code"]: p for p in o.get("/families/1741ed7d2279/posters").json()["posters"]}


@pytest.mark.parametrize("code", CODES)
def test_footer_once(o, posters, code):
    rid = posters[code]["id"]
    assert rid.endswith("-f1") or rid.endswith("-f1-t1"), rid  # M5.7b: arch boards moved on to the title re-render (chained from -f1)
    res = o.get(f"/posters/renders/{rid}/pdf", follow_redirects=True)
    assert res.status_code == 200
    t = "".join(p.get_text() for p in fitz.open(stream=res.content, filetype="pdf"))
    assert "MB-MB" not in t and t.count(code) == 1, t[-200:]


def test_meeting_count(posters):
    lib = [c for c, p in posters.items() if p.get("collection") == "Board library"]
    assert len(lib) >= 415
    st = {b["code"]: b.get("mb23_status") for b in DB.boards.find({"code": {"$in": lib}}, {"code": 1, "mb23_status": 1})}
    assert all(v == "approved" for v in st.values()), {k: v for k, v in st.items() if v != "approved"}


def test_held(o):
    h = o.get("/mb23/held").json()
    assert h["held"] <= 34 and not h["failed"] and round(h["mbr3"]["phases"]["mbr3"]["spent_inr"] + h["mbr3"]["phases"]["mbr4"]["spent_inr"]) == 1472 and h["mbr3"]["cap_inr"] >= 1500  # scoped to FOOT1-time spend


def test_pixel_diff():
    d = json.load(open("/app/memory/product/foot1/diff.json"))
    r = d["rows"]
    assert len(r) == 385 and all(x["ok"] and x["outside_max"] == 0 for x in r)


def test_spend_rights(o):
    assert DB.ai_calls.count_documents({"kind": {"$nin": ["mbr5_image"]}}) == 1727  # scoped: everything before MBR5
    sw = o.get("/paid-ai").json()["switches"]
    assert not sw.get("mbr3") and not sw.get("mbr4")
    d = client_for("designer@vvinterio.test")
    assert d.post("/mb23/boards/MB-063/review", json={"decision": "approve"}).status_code == 403
    assert httpx.get(f"{BASE}/mb23/held").status_code == 401
