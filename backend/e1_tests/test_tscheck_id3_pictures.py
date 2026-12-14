"""ID3 picture-first InDesign: hearts, compare, choose, public design, analytics, look film. Uses a tscheck family on unit C-1102."""
import uuid
import httpx
import pytest
from conftest import BASE, client_for

UNIT = "5c8e99951de3"  # Green Meadows C-1102


@pytest.fixture(scope="module")
def fam(consultant):
    sfx = uuid.uuid4().hex[:6]
    r = consultant.post("/families", json={"name": f"tscheck-id3-{sfx}", "mobile": f"9{uuid.uuid4().int % 10**9:09d}", "unit_id": UNIT, "consent": True})
    assert r.status_code in (200, 201), r.text
    d = r.json()
    return d.get("id") or d.get("family", {}).get("id")


def view(c, fid, theme="minimal"):
    r = c.get(f"/families/{fid}/indesign", params={"theme": theme})
    assert r.status_code == 200, r.text
    return r.json()


def op(c, fid, body):
    return c.patch(f"/families/{fid}/selection", json={**body, "version": view(c, fid)["version"]})


def style(v, code):
    return next(s for s in v["styles"] if s["code"] == code)


def test_cards_rooms_and_heart_toggle(consultant, fam):
    v = view(consultant, fam)
    s = style(v, "MIN-06")
    assert s["label"] == "Minimal 06" and s["strip"]
    assert all(r.get("L") and r.get("W") for r in s["rooms"])
    pic = s["strip"][0]["picture"]
    assert pic["tone"].startswith("#") and len(pic["alt"]) <= 125 and "Minimal 06" in pic["alt"]
    assert op(consultant, fam, {"op": "react_pic", "style_id": s["style_id"], "target_id": pic["id"], "value": "love"}).status_code == 200
    marks = style(view(consultant, fam), "MIN-06")["pic_reactions"]
    assert any((m.get("value") if isinstance(m, dict) else m) == "love" for m in marks.values()), marks
    assert op(consultant, fam, {"op": "react_pic", "style_id": s["style_id"], "target_id": pic["id"], "value": None}).status_code == 200
    assert not style(view(consultant, fam), "MIN-06")["pic_reactions"]
    # bad value rejected
    assert op(consultant, fam, {"op": "react_pic", "style_id": s["style_id"], "target_id": pic["id"], "value": "meh"}).status_code == 400


def test_compare_three_and_fifth_refused(consultant, fam):
    v = view(consultant, fam)
    ids = [style(v, c)["style_id"] for c in ("MIN-06", "MIN-07", "MIN-12", "MIN-01", "MIN-02")]
    for i in ids[:3]:
        assert op(consultant, fam, {"op": "compare", "style_id": i, "value": "on"}).status_code == 200
    r = consultant.get(f"/families/{fam}/indesign/compare")
    assert r.status_code == 200 and [s["code"] for s in r.json()["styles"]] == ["MIN-06", "MIN-07", "MIN-12"], r.text[:300]
    assert r.json()["rooms"]
    assert op(consultant, fam, {"op": "compare", "style_id": ids[3], "value": "on"}).status_code == 200
    r5 = op(consultant, fam, {"op": "compare", "style_id": ids[4], "value": "on"})
    assert r5.status_code == 400 and "4" in r5.text


def test_choose_minimal_06(consultant, fam):
    sid = style(view(consultant, fam), "MIN-06")["style_id"]
    r = op(consultant, fam, {"op": "choose", "style_id": sid})
    assert r.status_code == 200, r.text
    assert view(consultant, fam)["chosen"]["style_id"] == sid


def test_public_design_and_draft_hidden():
    r = httpx.get(f"{BASE}/public/designs/minimal-06", timeout=30)
    assert r.status_code == 200
    d = r.json()
    assert d["label"] == "Minimal 06" and d["rooms"]
    assert all(rm["picture"]["credit"] for rm in d["rooms"] if rm.get("picture"))
    assert "pic_reactions" not in r.text and "hearts" not in r.text
    assert httpx.get(f"{BASE}/public/designs/minimal-99", timeout=30).status_code == 404


def test_analytics_views_hearts(owner, consultant, fam):
    s = style(view(consultant, fam), "MIN-06")
    pid = s["strip"][0]["picture"]["id"]
    row = lambda d: next((x for x in d["designs"] if x["design_id"] == s["style_id"]), {"views": 0, "picture_hearts": 0})
    r0 = owner.get("/designs/analytics", params={"days": 1}).json()
    assert consultant.post("/designs/events", json={"design_id": s["style_id"], "kind": "open", "family_id": fam}).status_code == 200
    assert op(consultant, fam, {"op": "react_pic", "style_id": s["style_id"], "target_id": pid, "value": "love"}).status_code == 200
    r1 = owner.get("/designs/analytics", params={"days": 1})
    assert r1.status_code == 200
    assert row(r1.json())["views"] == row(r0)["views"] + 1
    assert row(r1.json())["picture_hearts"] == row(r0)["picture_hearts"] + 1
    assert consultant.get("/designs/analytics").status_code == 403


def test_look_film_manifest_and_download(consultant, fam):
    pkg = style(view(consultant, fam), "MIN-06")["package_id"]
    r = consultant.get(f"/looks/{pkg}/film")
    assert r.status_code == 200, r.text[:300]
    m = consultant.get(f"/looks/{pkg}/film/mp4")
    assert m.status_code in (200, 409), m.status_code
    if m.status_code == 200:
        assert len(m.content) > 10000
