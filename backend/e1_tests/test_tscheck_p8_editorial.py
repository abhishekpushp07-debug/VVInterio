import pytest
import glob, hashlib, io
import pymupdf
from pymongo import MongoClient
from dotenv import dotenv_values

E = dotenv_values("/app/backend/.env")
DB = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
NAMES = ["Scandinavian", "Japandi", "Wabi-Sabi", "Luxury New Deco", "Industrial", "Modern Monochrome", "Maroon & Gold Heritage"]
LABEL = "AI concept — VV Interio"


def snap(code, slot):
    b = DB.boards.find_one({"code": code, "type": "editorial"}, {"images": 1})
    return next(i for i in b["images"] if i["slot"] == slot)


def restore(code, img):
    DB.boards.update_one({"code": code, "type": "editorial", "images.slot": img["slot"]}, {"$set": {"images.$": img}})


def test_gallery_collage_labels_no_owner_refs(consultant):
    g = consultant.get("/moodboards", params={"type": "editorial"}).json()
    names = [b["name"] for b in g["boards"]]
    assert len(names) >= 24 and all(n in names for n in NAMES), names
    b = consultant.get("/moodboards/E07").json()
    assert b["name"] == "Luxury New Deco" and b["subtitle"]
    assert all(r["name"] and r["hex"].startswith("#") for r in b["roles"])
    for k in ("furniture", "lighting", "decor", "materials"):
        assert b[k], k
    assert b["feature_wall"]
    tiles = {i["caption"] for i in b["images"] if i["kind"] == "tile"}
    assert set(b["materials"]) <= tiles, set(b["materials"]) - tiles
    assert any(i["slot"] == "hero" and i.get("asset_id") for i in b["images"])
    assert all(i["label"] == LABEL for i in b["images"])
    ref_files = [f for d in ("/app/.vv_local/vv_source", "/opt/vv_source") for f in glob.glob(f"{d}/design_refs/moodboard_refs/*")]
    if not ref_files:  # C1.0: the Owner's 9 reference boards were lost in a container move and are not among the uploads (recorded in qa1/skips.txt)
        pytest.skip("ENV — /opt/vv_source/design_refs/moodboard_refs/ missing after a container move; the 9 Owner reference boards are not in the uploads")
    refs = {hashlib.sha256(open(p, "rb").read()).hexdigest() for p in ref_files}
    assert len(refs) == 9
    served = {a["sha256"] for a in DB.assets.find({"source": "editorial"}, {"sha256": 1})}
    assert not (refs & served)
    for i in [x for x in b["images"] if x.get("asset_id")][:4]:
        r = consultant.get(f"/media/{i['asset_id']}/original")
        assert r.status_code == 200 and hashlib.sha256(r.content).hexdigest() not in refs


def test_approve_reject_roles_and_forced_failure(designer, consultant):
    code, slot = "E24", "hero"
    orig = snap(code, slot)
    try:
        assert consultant.patch(f"/editorial/{code}/images/{slot}", json={"approved": False}).status_code == 403
        assert consultant.post(f"/editorial/{code}/approve").status_code == 403
        r = designer.patch(f"/editorial/{code}/images/{slot}", json={"approved": False, "note": "tscheck"})
        assert r.status_code == 200 and r.json()["approved"] is False
        assert next(i for i in consultant.get(f"/moodboards/{code}").json()["images"] if i["slot"] == slot)["status"] == "rejected"
        r = designer.patch(f"/editorial/{code}/images/{slot}", json={"approved": True})
        assert r.status_code == 200 and r.json()["approved"] is True
        assert designer.post(f"/editorial/{code}/approve").status_code == 200
        f = designer.post(f"/editorial/{code}/images/{slot}/retry", headers={"X-VV-Force-Gen-Failure": "1"})
        assert f.status_code == 200 and f.json()["ok"] is False
        imgs = consultant.get(f"/moodboards/{code}").json()["images"]
        me = next(i for i in imgs if i["slot"] == slot)
        assert me["status"] == "Pending generation" and me.get("failed")
        assert sum(1 for i in imgs if i["status"] == "ready") >= len(imgs) - 1
    finally:
        restore(code, orig)
    assert next(i for i in consultant.get(f"/moodboards/{code}").json()["images"] if i["slot"] == slot)["status"] == "ready"


def test_styles_link_editorial_and_keep_anchor(consultant):
    st = consultant.get("/indesign-styles").json()
    flat = [s for c in st["categories"] for s in c["styles"]]
    assert len(flat) == 72, len(flat)  # ID2: 15 original styles + 57 numbered designs (24 per level)
    orig = [s for s in flat if s.get("anchor")]
    assert len(orig) == 15, len(orig)  # the 15 originals keep their anchor + editorial board
    for s in orig:
        assert s.get("anchor") and s.get("editorial_board") and s["editorial_board"]["code"].startswith("E"), s


def test_board_card_pdf(consultant):
    r = consultant.get("/editorial/E03/card.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    d = pymupdf.open("pdf", r.content)
    assert len(d) == 1 and abs(d[0].rect.width - 595.28) < 2 and abs(d[0].rect.height - 841.89) < 2
