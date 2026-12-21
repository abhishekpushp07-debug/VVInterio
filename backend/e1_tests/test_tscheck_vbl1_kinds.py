"""VBL1 pockets 13–15 on a borrowed VV flat (exact IDs, dropped after; 0 paid calls): a Home Vibe look for Whole home + the Design LUX-22 for the
Living room → the room plan (what Heart and Summary show) names each vibe with its picture and room products, a hearted sofa still wins in its
room, the TV shows the open board, the profile's Create PDF has both vibes and the sofa; Studio Vibe search finds Home Vibe and Design boards;
planner edge cases for the new kinds never fail."""
import asyncio
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

HV, DS = "VB-MB-001", "LUX-22"


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def f(o):
    x = fxm.flat(o, "VBL1 kinds")
    yield x
    from gal2_borrow import give_back
    for c in ("card1_selections", "card1_vibe_skips", "card1_undo", "card1_audit", "roomplan_edits", "pre5_versions", "meet3_pdf_jobs"):
        db[c].delete_many({"family_id": x["family"]})
    give_back(x["borrow"])


@pytest.fixture(scope="module")
def looks(o):
    every = {v["code"]: v for v in o.get("/vb1/boards").json()["every"]}
    assert HV in every and DS in every and every[HV]["source"] == "homevibe" and every[DS]["source"] == "design"
    return every


def plan_room(o, sid, name):
    return next(r for r in o.get(f"/roomplan/{sid}").json()["rooms"] if r["name"] == name)


def test_home_vibe_whole_home_and_design_room_everywhere(o, f, looks):
    sid, hv, ds = f["session"], looks[HV], looks[DS]
    assert o.post(f"/card1/{sid}/heart", json={"key": f"board:{HV}", "kind": "board", "title": hv["title"], "asset_id": hv["asset_id"], "whole": True, "look": True,
                                               "source": "Vibe Board", "planner": "vb1", "rooms": []}).status_code == 200
    assert o.post(f"/card1/{sid}/heart", json={"key": f"board:{DS}", "kind": "board", "title": ds["title"], "asset_id": ds["asset_id"], "rooms": [f["rooms"]["Living room"]],
                                               "look": True, "source": "Vibe Board", "planner": "vb1"}).status_code == 200
    liv, kit = plan_room(o, sid, "Living room"), plan_room(o, sid, "Dining")
    assert liv["vibe"]["title"] == ds["title"] and liv["vibe"].get("asset_id") == ds["asset_id"], liv["vibe"]
    assert kit["vibe"]["title"] == hv["title"] and kit["vibe"].get("asset_id") == hv["asset_id"], kit["vibe"]
    sofa = next(p for p in liv["products"] if "sofa" in p["title"].lower() and p["source"] == "vibe")
    assert sum(p["source"] == "vibe" for p in kit["products"]) >= 1
    assert o.post(f"/card1/{sid}/heart", json={"key": "specific:uvbl1-sofa", "kind": "specific", "title": "uitest Hearted sofa", "rooms": [f["rooms"]["Living room"]],
                                               "category_name": "Sofa"}).status_code == 200
    liv = plan_room(o, sid, "Living room")
    won = next((p for p in liv["products"] if p["source"] == "hearted" and p["title"].lower() == "uitest hearted sofa"), None)
    assert won, [(p["source"], p["title"], p["category"]) for p in liv["products"]]
    assert won.get("replaces") == sofa["title"] and not any(p["source"] == "vibe" and p["title"] == sofa["title"] for p in liv["products"])

    # TV: the open Design board, then the open Home Vibe look
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    for c, v in ((DS, ds), (HV, hv)):
        o.patch(f"/present/{sid}", json={"chapter": "indesign", "sub": "vibeboard", "focus": {"vb1": {"board": c}}})
        st = httpx.get(f"{BASE}/public/tv/state?token={tok}", timeout=60).json()["vb1"]
        assert st["mode"] == "board" and st["vibe"]["title"] == v["title"] and st["board"]["asset_id"], st.get("vibe")

    # Confirm → profile Create PDF: both vibes and the hearted sofa
    assert o.post(f"/card1/{sid}/confirm", json={"anyway": True}).status_code == 200
    vv = db.pre5_versions.find_one({"family_id": f["family"]}, {"_id": 0}, sort=[("n", -1)])
    assert vv["rich"]
    assert o.post(f"/meet3/families/{f['family']}/versions/{vv['id']}/pdf").status_code == 200
    t = time.time()
    while time.time() - t < 150:
        row = next(r for r in o.get(f"/meet3/families/{f['family']}/confirmed").json()["rows"] if r["id"] == vv["id"])
        if row["pdf"] != "making":
            break
        time.sleep(1)
    assert row["pdf"] == "ready", row
    import fitz
    pdf = o.get(f"/meet3/families/{f['family']}/versions/{vv['id']}/pdf/{row['revisions'][-1]['rev']}").content
    txt = " ".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf")).replace("\n", " ")
    open("/tmp/vbl1_pdf.txt", "w").write(txt)
    assert ds["title"] in txt, ds["title"]
    assert hv["title"] in txt, hv["title"]
    assert "uitest hearted sofa" in txt.lower()


def test_studio_vibe_search_finds_new_kinds(o, looks):
    for q, code in ((HV, HV), (looks[HV]["title"], HV), (DS, DS), (looks[DS]["title"], DS), ("burgundy", DS)):
        r = o.get("/vb1/search", params={"q": q})
        assert r.status_code == 200, r.text[:200]
        assert code in {b["code"] for b in r.json().get("results") or []}, (q, [b["code"] for b in r.json().get("results") or []][:8])


def test_planner_edge_cases_for_new_kinds():
    sys.path.insert(0, "/app/backend")
    import roomplan

    async def go():
        out = {}
        for key, room, rid in ((f"board:{HV}", "Living room", "r"), (f"board:{HV}@Kitchen", "Kitchen", "r"), (f"board:{HV}@Kitchen", "Pooja room", "r"),
                               (f"board:{HV}", "Dining", None), (f"board:{DS}", "Living room", "r"), (f"board:{DS}", "Balcony", "r"), ("board:VB-NOPE", "Living room", "r"),
                               ("board:VB-NOPE@Kitchen", "Kitchen", None), (f"board:{DS}", "Whole home", None)):
            out[(key, room, rid)] = await roomplan._vibe_products({"kind": "board", "key": key, "planner": "vb1", "room_id": rid}, room, None)
        return out
    out = asyncio.run(go())
    assert out[(f"board:{HV}", "Living room", "r")] and out[(f"board:{HV}@Kitchen", "Kitchen", "r")] and out[(f"board:{DS}", "Living room", "r")]
    assert out[("board:VB-NOPE", "Living room", "r")] == [] and out[("board:VB-NOPE@Kitchen", "Kitchen", None)] == []
    assert all(p["source"] == "vibe" and p.get("title") for v in out.values() for p in v)
