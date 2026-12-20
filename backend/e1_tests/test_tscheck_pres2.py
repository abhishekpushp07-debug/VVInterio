"""PRES2 — posters, WoA scenes, hearts, colours per room, Review + PDF colours line, TV payload."""
import json
import random
import httpx
import pytest
from conftest import BASE

DEMO = "64591245f038"     # P-101 FIT1 family (read only)
C1102_FAM = "efa12c7b5c58"  # read only
C1102 = "5c8e99951de3"
LABEL = "Colours for your home — your design sets the pieces, these boards set the colours"  # SIM2 REQ-990 plain words (supersedes the PRES2 wording)


@pytest.fixture(scope="module")
def fam(owner):
    sfx = random.randint(100000, 999999)
    r = owner.post("/families", json={"name": f"tscheck-pres2-{sfx}", "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": C1102})
    assert r.status_code == 200, r.text
    f = r.json()
    yield f
    # no family delete API; residue stays in tscheck- namespace


def op(owner, fid, body):
    v = owner.get(f"/families/{fid}/colours").json()["version"]
    return owner.patch(f"/families/{fid}/selection", json={"version": v, **body})


def test_posters_80_by_level(owner):
    d = owner.get(f"/families/{DEMO}/posters").json()
    ed = [p for p in d["posters"] if not p["code"].startswith("MB-")]  # the 80 editorial posters; MB23R / MBR2 library boards are added on top
    assert 75 <= len(ed) <= 80 and d["total"] == len(d["posters"]) >= len(ed)  # the 80 editorial posters, less any the owner has since hidden
    cnt = {l: sum(1 for p in ed if l in p["levels"]) for l in ("minimal", "modern", "royal")}
    assert all(cnt.values()) and sum(cnt.values()) >= len(ed), cnt
    assert httpx.get(f"{BASE}/families/{DEMO}/posters").status_code == 401


def test_woa_scenes_only_and_filters(owner):
    d = owner.get(f"/families/{DEMO}/inspiration", params={"theme": "minimal", "room": "Bedroom", "level": "royal"}).json()
    assert d["total"] > 0 and all(c["kind"] in ("poster", "picture", "starter") for c in d["cards"])
    assert all("Bedroom" in c["rooms"] and "royal" in c["levels"] for c in d["cards"])
    assert "Interior Library" not in d["counts"]


def test_colours_visible_for_p101_and_c1102(owner, fam):
    for fid in (DEMO, fam["id"]):  # REL2: the read-only C-1102 family was deleted; its own fixture family is on the same C-1102 flat
        d = owner.get(f"/families/{fid}/colours").json()
        assert d["label"] == LABEL and d["rooms"], fid


def test_hearts_palettes_review_pdf(owner, fam):
    fid = fam["id"]
    r = op(owner, fid, {"op": "insp_heart", "value": json.dumps({"kind": "poster", "id": "MIN-06", "title": "Chalk Linen"})})
    assert r.status_code == 200, r.text
    assert "poster:MIN-06" in owner.get(f"/families/{fid}/posters").json()["hearts"]
    d = owner.get(f"/families/{fid}/colours").json()
    assert d["chosen"] is False and d["hint"]
    rooms = d["rooms"][:4]
    assert len(rooms) >= 2
    used = set()
    for rm in rooms:
        b = next(x for x in rm["boards"] if x["code"] not in used); used.add(b["code"])
        r = op(owner, fid, {"op": "palette_pick", "room_id": rm["room_id"], "value": b["code"]})
        assert r.status_code == 200, r.text
    d = owner.get(f"/families/{fid}/colours").json()
    pal = d["rooms"][0]["palette"]
    assert 4 <= len(pal["colours"]) <= 6
    hx = pal["colours"][0]["hex"]
    assert op(owner, fid, {"op": "palette_edit", "room_id": rooms[0]["room_id"], "value": hx, "note": "remove"}).status_code == 200
    assert op(owner, fid, {"op": "palette_edit", "room_id": rooms[0]["room_id"], "value": hx, "note": "add"}).status_code == 200
    assert op(owner, fid, {"op": "palette_edit", "room_id": rooms[0]["room_id"], "value": "#123456", "note": "add"}).status_code == 400
    assert op(owner, fid, {"op": "choose", "style_id": "minimal-1"}).status_code == 200
    rv = owner.get(f"/families/{fid}/review").json()
    assert sum(1 for r in rv.get("rooms") or [] if r.get("palette")) >= len(rooms)
    c = owner.post(f"/families/{fid}/confirm")
    assert c.status_code == 200, c.text
    pdf = owner.get(f"/families/{fid}/selections/{c.json()['ref']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    import pymupdf
    txt = " ".join(p.get_text() for p in pymupdf.open(stream=pdf.content, filetype="pdf"))
    assert txt.count("Colours ·") >= len(rooms), txt[:400]
