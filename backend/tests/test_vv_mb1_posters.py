"""MB1 · Poster engine: templates, slot assignment (never upscale, Unsplash never baked), Needs images, live preview, versions, render queue + QA, PDF, roles, pack, references."""
import asyncio
import glob
import hashlib
import os
import sys
import time

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import fitz
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

import posters as P
import posters_templates as PT

LOCAL = "http://localhost:8001/api"
EIGHT = {"E02": "arch_grid", "E04": "scrapbook", "E07": "editorial", "E08": "concrete", "E09": "product", "E03": "washi", "E05": "flatlay", "E06": "stack"}


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "designer", "consultant")}


def hdr(t):
    return {"Authorization": f"Bearer {t}"}


def wait(jid, t, secs=90):
    for _ in range(secs):
        s, j = call("GET", f"/posters/jobs/{jid}", token=t)
        if j["state"] not in ("queued", "running"):
            return j
        time.sleep(1)
    raise AssertionError("render did not finish")


def test_req665_eight_templates_inside_canvas(tok):
    s, d = call("GET", "/posters/templates", token=tok["designer"])
    assert s == 200 and [t["id"] for t in d["templates"]] == list(EIGHT.values())[:2] + ["editorial", "concrete", "product", "washi", "flatlay", "stack"]
    for t in d["templates"]:
        assert len(t["slots"]) >= 6 and len({x["id"] for x in t["slots"]}) == len(t["slots"])
        assert all(0 <= x["x"] and 0 <= x["y"] and x["x"] + x["w"] <= PT.W and x["y"] + x["h"] <= PT.HT for x in t["slots"]), t["id"]
    assert call("GET", "/posters/templates", token=tok["consultant"])[0] == 403


def test_q441_roles(tok):
    for m, path, body in (("GET", "/posters/boards", None), ("GET", "/posters/boards/E02", None), ("PUT", "/posters/boards/E02", {}), ("POST", "/posters/boards/E02/render", None), ("GET", "/posters/needs-images", None)):
        assert call(m, path, body, tok["consultant"])[0] == 403, path
    assert requests.get(f"{LOCAL}/posters/boards/E02/preview", headers=hdr(tok["consultant"]), timeout=20).status_code == 403
    assert requests.get(f"{LOCAL}/posters/boards/E02/preview", timeout=20).status_code == 401


def _assign(code, live=False, slots=None):
    b = db.boards.find_one({"code": code, "type": "editorial"}, {"_id": 0})
    p = P.poster_of(b)
    if slots:
        p["slots"] = slots

    async def go():
        from motor.motor_asyncio import AsyncIOMotorClient
        P.db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        return await P.assign(b, p, live)
    return asyncio.run(go())


def test_req666_667_focal_crops_never_upscale_and_hero_is_vv():
    for code, t in EIGHT.items():
        slots, got, missing = _assign(code)
        assert not missing, (code, missing)
        for k, g in got.items():
            s = g["slot"]
            a = s["w"] / s["h"]
            cw = min(g["w"], g["h"] * a)
            assert cw >= s["w"] * P.DPR - 0.5 and cw / a >= s["h"] * P.DPR - 0.5, (code, k)
            assert g["source"] != "unsplash"
        assert got["hero"]["source"] == "vv"


def test_jrn446_unsplash_live_only(tok):
    u = db.pictures.find_one({"source": "unsplash", "status": "Approved", "style": {"$in": P.STYLE_FAMILY["Japandi"]}, "room_class": {"$nin": ["bath", "utility", "ceiling", "balcony", "pooja"]}})
    if not u:
        pytest.skip("no approved Unsplash Japandi picture")
    ref = f"picture:{u['id']}"
    _, got_live, _ = _assign("E02", live=True, slots={"r2": ref})
    _, got_render, _ = _assign("E02", live=False, slots={"r2": ref})
    assert got_live["r2"]["ref"] == ref and got_render["r2"]["ref"] != ref and all(g["source"] != "unsplash" for g in got_render.values())
    html = requests.get(f"{LOCAL}/posters/boards/E02/preview?template=arch_grid", headers=hdr(tok["designer"]), timeout=30).text
    assert "/api/public/posters/static/fonts/PinyonScript-Regular.ttf" in html and "/api/media/" in html
    assert db.poster_renders.count_documents({"unsplash_in_file": True}) == 0
    assert all(r["source"] != "unsplash" for r in [])


def test_req669_needs_images_blocks_render(tok):
    s, d = call("GET", "/posters/needs-images", token=tok["designer"])
    assert s == 200 and not {b["code"] for b in d["boards"]} & set(EIGHT)
    gap = d["boards"][0]
    assert gap["missing"] and all("px" in m["need"] for m in gap["missing"])
    s, r = call("POST", f"/posters/boards/{gap['code']}/render", None, tok["designer"])
    assert s == 409 and "Needs images" in str(r)


def test_put_validation(tok):
    assert call("PUT", "/posters/boards/E02", {"template": "collage"}, tok["designer"])[0] == 400
    assert call("PUT", "/posters/boards/E02", {"slots": {"hero": "http://x"}}, tok["designer"])[0] == 400
    assert call("PUT", "/posters/boards/E02", {"slots": {"nope": "asset:x"}}, tok["designer"])[0] == 400
    assert call("PUT", "/posters/boards/E02", {"palette": [{"name": "A", "hex": "red"}] * 3}, tok["designer"])[0] == 422
    assert call("PUT", "/posters/boards/E02", {"title": "x" * 61}, tok["designer"])[0] == 422
    assert call("GET", "/posters/boards/E02?template=collage", token=tok["designer"])[0] == 400
    assert call("GET", "/posters/boards/ZZ9", token=tok["designer"])[0] == 404


def test_req668_670_671_render_versions_pdf_qa(tok):
    before = {r["id"] for r in db.poster_renders.find({"board_code": "E09"}, {"id": 1})}
    s, r = call("PUT", "/posters/boards/E09", {}, tok["designer"])
    assert s == 200 and r["job"] and not r["missing"]
    j = wait(r["job"], tok["designer"])
    assert j["state"] == "done" and j["timings"]["total_s"] < 60, j
    new = db.poster_renders.find_one({"id": j["render_id"]})
    assert new["version"] == r["version"] and new["width"] == 2160 and new["height"] == 2700 and before <= {x["id"] for x in db.poster_renders.find({"board_code": "E09"}, {"id": 1})}
    a = db.assets.find_one({"id": new["asset_id"]})
    assert {"thumb", "card", "large", "original"} <= set(a["variants"]) and a["audience"] == "Private"
    pdf = requests.get(f"{LOCAL}/posters/renders/{new['id']}/pdf", headers=hdr(tok["designer"]), timeout=30)
    assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    doc = fitz.open(stream=pdf.content, filetype="pdf")
    assert doc.page_count == 1 and abs(doc[0].rect.width - 595.3) < 1.5 and abs(doc[0].rect.height - 841.9) < 1.5
    assert new["credits"] and "VV Interio" in new["credits"]
    # text that cannot fit → QA blocks publishing, nothing stored for that version
    s, r = call("PUT", "/posters/boards/E09", {"title": "W" * 60}, tok["designer"])
    j = wait(r["job"], tok["designer"])
    try:
        assert j["state"] == "failed" and j["reason"] == "Render QA" and j["qa"]["overflow"]
        assert not db.poster_renders.find_one({"board_code": "E09", "version": r["version"]})
    finally:
        s, r = call("PUT", "/posters/boards/E09", {"title": "Modern Monochrome"}, tok["designer"])
        assert wait(r["job"], tok["designer"])["state"] == "done"


def test_production_fallback_message(monkeypatch):
    monkeypatch.setattr(P, "renderer_available", lambda: False)
    with pytest.raises(Exception) as e:
        asyncio.run(P.enqueue({"code": "E02"}, {"version": 1, "template": "arch_grid"}, "t"))
    assert "Rendering runs in the studio workspace" in str(e.value.detail if hasattr(e.value, "detail") else e.value)


def test_static_assets_whitelisted():
    assert requests.get(f"{LOCAL}/public/posters/static/fonts/Manrope-VF.ttf", timeout=20).status_code == 200
    assert requests.get(f"{LOCAL}/public/posters/static/textures/paper.jpg", timeout=20).status_code == 200
    assert requests.get(f"{LOCAL}/public/posters/static/fonts/..%2Fserver.py", timeout=20).status_code == 404
    assert requests.get(f"{LOCAL}/public/posters/static/other/x.ttf", timeout=20).status_code == 404


def test_q442_references_never_shipped():
    refs = {hashlib.sha256(open(f, "rb").read()).hexdigest() for f in glob.glob("/app/memory/design_refs/*")}
    assert len(refs) == 6
    shipped = [f for d in ("/app/frontend/public", "/app/frontend/src", "/app/backend/poster_assets", "/app/backend/seed_data", "/app/backend/fonts") for f in glob.glob(f"{d}/**/*", recursive=True) if os.path.isfile(f)]
    assert not [f for f in shipped if hashlib.sha256(open(f, "rb").read()).hexdigest() in refs]
    assert db.assets.count_documents({"$or": [{"source_key": {"$regex": "design_refs|moodboard_refs"}}, {"meta.path": {"$regex": "design_refs"}}]}) == 0


def test_req673_pack_carries_posters():
    import pictures_pack
    p = pictures_pack.read_pack()
    rs = p["collections"].get("poster_renders") or []
    assert p["version"] >= 2 and {r["board_code"] for r in rs} >= set(EIGHT) and not any(r["unsplash_in_file"] for r in rs)
    ids = {a["id"] for a in p["collections"]["assets"]}
    assert all(r["asset_id"] in ids for r in rs)
