"""FIT1 — fitted options API (JRN-547/549/552)."""
import time
import httpx
from conftest import BASE

FID = "64591245f038"  # FIT1 Proof — Owner plan family (read only)


def _owner_lid(c):
    r = c.get("/fit/layouts")
    assert r.status_code == 200, r.text
    return next(l["id"] for l in r.json()["layouts"] if l["code"] == "OWNER-3BHK")


def test_fit_default_and_small_bedroom(owner):
    r = owner.get(f"/families/{FID}/fit")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["has_sizes"] is True and d["mode"] == "fit"
    assert len(d["made_for_flat"]) >= 3
    bed = next(x for x in d["rooms"] if x["room_id"] == "BED01")
    caps = [o["caption"] for c in bed["categories"] for o in c["options"]]
    assert any("8′3″ × 8′11″" in c for c in caps), caps[:3]
    beds = [o for c in bed["categories"] if "bed" in c["category"].lower() for o in c["options"]]
    assert beds
    for o in beds:
        t = (o["type"] + " " + o["caption"]).lower()
        assert "queen" not in t and "king" not in t, o
    for x in d["rooms"]:
        for c in x["categories"]:
            for o in c["options"]:
                assert o["picture"] or o["sketch"], o["id"]


def test_guest_family_no_sizes(owner, suffix):
    r = owner.post("/families", json={"name": f"tscheck-fit1-{suffix}", "mobile": "9" + str(__import__("random").randrange(10**9)).zfill(9)})  # wide range: archived tscheck families keep their numbers
    assert r.status_code in (200, 201), r.text
    fid = r.json().get("id") or r.json()["family"]["id"]
    f = owner.get(f"/families/{fid}/fit")
    assert f.status_code == 200, f.text
    assert f.json()["has_sizes"] is False and f.json()["mode"] == "all", f.json()


def test_layout_detail_and_rebuild(owner):
    lid = _owner_lid(owner)
    r = owner.get(f"/fit/layouts/{lid}")
    assert r.status_code == 200, r.text
    r2 = owner.post(f"/fit/layouts/{lid}/rebuild", timeout=180)
    assert r2.status_code in (200, 202), r2.text


def test_sketch_png(owner):
    r = owner.get("/fit/sketch/own-living-sofa-1.png")
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"


def test_consultant_cannot_eng0(consultant):
    r = consultant.get("/eng0/sheet")
    assert r.status_code in (401, 403), r.status_code
