# Iteration 17: Cycle 8B — brand bug (a), monogram (b), editorial boards, approval privacy, forced failure, card PDF, style links, gallery, assignment
import json
import re
import sys
import time
import urllib.request

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import pymupdf
import pytest
from smoke_api import A, call, login
from p7_fixture import db, fixture, op
from test_vv_phase8a import raw

SFX = str(int(time.time()) % 100000).zfill(5)
LABEL = "AI concept — VV Interio"


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def code(name):
    return db.boards.find_one({"type": "editorial", "name": name}, {"_id": 0, "code": 1})["code"]


# BUG a: real brand holds no invented values
def test_brand_defaults_empty(tok):
    assert db.brand.find_one({"id": "brand"}) is None or not any(db.brand.find_one({"id": "brand"}).get(k) for k in ("address", "phone", "email", "gstin", "signatory_name"))
    p = call("GET", "/public/brand")[1]
    assert p["studio_name"] == "VV Interio"
    for k in ("address", "phone", "email"):
        assert not p.get(k), (k, p.get(k))
    b = call("GET", "/brand", token=tok["owner"])[1]
    for k in ("address", "phone", "email", "gstin", "signatory_name", "signatory_title"):
        assert not b.get(k), (k, b.get(k))


def test_selection_pdf_signature_plain(tok):
    C = tok["consultant"]
    f = fixture(C, "TEST P8B Sig family", "93" + SFX + "817", swaps=0, extra=False)
    try:
        c1 = call("POST", f"/families/{f['id']}/confirm", token=C)[1]
        assert c1["template_version"] == "v2"
        s, d, _ = raw(f"/families/{f['id']}/selections/{c1['ref']}/pdf", C)
        assert s == 200
        doc = pymupdf.open("pdf", d)
        txt = "\n".join(p.get_text() for p in doc)
        last = doc[-1].get_text()
        assert "GSTIN" not in txt
        lines = [l.strip() for l in txt.splitlines() if l.strip().startswith("For VV Interio")]
        assert lines and all(l == "For VV Interio" for l in lines), lines
        assert not re.search(r"\+91|@vvinterio|vvinterio\.in", txt), "contact line printed"
        doc[-1].get_pixmap(dpi=90).save("/app/test_reports/iter17_pdf_last.png")
        assert "For VV Interio" in last or "For VV Interio" in txt
    finally:
        db.projects.delete_one({"id": f["id"]})


# BUG b: monogram SVG vector
def test_logo_svgs():
    for v in ("light", "dark"):
        s, d, ct = raw(f"/public/brand/logo/{v}")
        assert s == 200 and ct.startswith("image/svg+xml") and b"<image" not in d and b"<script" not in d and d.count(b"<polygon") == 2


# Job counts & designer approval privacy
def test_job_counts(tok):
    c = call("GET", "/editorial/job", token=tok["designer"])[1]["counts"]
    assert c["total"] >= 240 and c["ready"] == c["total"] and c["approved"] == c["total"] and c["failed"] == 0


def test_reject_reapprove_and_consultant_403(tok):
    c = code("Japandi")
    im = next(i for i in db.boards.find_one({"code": c})["images"] if i["slot"] == "room2")
    try:
        assert call("PATCH", f"/editorial/{c}/images/room2", {"approved": False}, tok["consultant"])[0] == 403
        assert call("POST", f"/editorial/{c}/approve", token=tok["consultant"])[0] == 403
        s, r = call("PATCH", f"/editorial/{c}/images/room2", {"approved": False}, tok["designer"])
        assert s == 200 and r["approved"] is False
        v = next(i for i in call("GET", f"/moodboards/{c}", token=tok["consultant"])[1]["images"] if i["slot"] == "room2")
        assert "asset_id" not in v and v["status"] == "rejected"
        # job counts reflect rejection
        cnt = call("GET", "/editorial/job", token=tok["designer"])[1]["counts"]
        assert cnt["approved"] == cnt["total"] - 1 and cnt["rejected"] == 1
        # approve-all must not re-approve a rejected image
        call("POST", f"/editorial/{c}/approve", token=tok["designer"])
        assert next(i for i in db.boards.find_one({"code": c})["images"] if i["slot"] == "room2")["approved"] is False
        s, r = call("PATCH", f"/editorial/{c}/images/room2", {"approved": True}, tok["designer"])
        assert s == 200 and r["approved"] is True
        v = next(i for i in call("GET", f"/moodboards/{c}", token=tok["consultant"])[1]["images"] if i["slot"] == "room2")
        assert v["asset_id"] == im["asset_id"]
    finally:
        db.boards.update_one({"code": c, "images.slot": "room2"}, {"$set": {"images.$": im}})


def test_unknown_board_or_slot_404(tok):
    assert call("PATCH", "/editorial/E99/images/hero", {"approved": True}, tok["designer"])[0] == 404
    assert call("PATCH", f"/editorial/{code('Japandi')}/images/nope", {"approved": True}, tok["designer"])[0] == 404
    assert raw("/editorial/E99/card.pdf", tok["designer"])[0] == 404


def test_forced_failure(tok):
    c = code("Industrial")
    im = next(i for i in db.boards.find_one({"code": c})["images"] if i["slot"] == "furn2")
    try:
        req = urllib.request.Request(A + f"/editorial/{c}/images/furn2/retry", method="POST", headers={"Authorization": f"Bearer {tok['designer']}", "X-VV-Force-Gen-Failure": "1", "User-Agent": "vv-smoke/1.0"})
        r = json.loads(urllib.request.urlopen(req, timeout=60).read())
        assert r["ok"] is False and r["image"]["status"] == "failed"
        d = call("GET", f"/moodboards/{c}", token=tok["consultant"])[1]
        v = next(i for i in d["images"] if i["slot"] == "furn2")
        assert v["status"] == "Pending generation" and v.get("failed") is True and "asset_id" not in v
        assert sum(1 for i in d["images"] if i.get("asset_id")) == len(d["images"]) - 1
        cnt = call("GET", "/editorial/job", token=tok["designer"])[1]["counts"]
        assert cnt["failed"] == 1
    finally:
        db.boards.update_one({"code": c, "images.slot": "furn2"}, {"$set": {"images.$": im}})


def test_card_pdf(tok):
    c = code("Luxury New Deco")
    s, d, ct = raw(f"/editorial/{c}/card.pdf", tok["consultant"])
    assert s == 200 and ct == "application/pdf"
    doc = pymupdf.open("pdf", d)
    assert doc.page_count == 1 and abs(doc[0].rect.width - 595) < 2
    t = doc[0].get_text()
    assert "Luxury New Deco" in t and LABEL in t and len(doc[0].get_images()) >= 5
    doc[0].get_pixmap(dpi=80).save("/app/test_reports/iter17_card.png")
    assert raw(f"/editorial/{c}/card.pdf")[0] == 401


def test_styles_and_gallery(tok):
    st = [s for c in call("GET", "/indesign-styles", token=tok["consultant"])[1]["categories"] for s in c["styles"] if s["order"] <= 5]  # ID2: the 15 original styles = designs 01–05
    assert len(st) == 15 and len({s["editorial_board"]["code"] for s in st}) == 15 and all(s["anchor"].startswith("M") for s in st)
    g = call("GET", "/moodboards", token=tok["consultant"])[1]
    assert len(set(g["collections"]) - {"Board library"}) == 6 and all(b.get("type") != "editorial" for b in g["boards"])
    e = call("GET", "/moodboards?type=editorial", token=tok["consultant"])[1]
    assert e["total"] == 24
    for n in ("Scandinavian", "Japandi", "Wabi-Sabi", "Luxury New Deco", "Industrial", "Modern Monochrome", "Maroon & Gold Heritage"):
        assert any(b["name"] == n for b in e["boards"]), n


def test_assign_editorial_master_bedroom_pdf(tok):
    C = tok["consultant"]
    f = fixture(C, "TEST P8B Assign", "94" + SFX + "818", swaps=0, extra=False)
    try:
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        mb = next(r for r in fb["rooms"] if "master" in r["room"].lower())
        op(C, f["id"], {"op": "board_flat", "value": code("Wabi-Sabi")})
        op(C, f["id"], {"op": "board_room", "room_id": mb["room_id"], "value": code("Maroon & Gold Heritage")})
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        m = next(r for r in fb["rooms"] if r["room_id"] == mb["room_id"])
        assert m["state"] == "Custom" and m["history"]
        c1 = call("POST", f"/families/{f['id']}/confirm", token=C)[1]
        assert c1["template_version"] == "v2"
        s, d, _ = raw(f"/families/{f['id']}/selections/{c1['ref']}/pdf", C)
        txt = "\n".join(p.get_text() for p in pymupdf.open("pdf", d))
        assert s == 200 and "Maroon & Gold Heritage" in txt and "Wabi-Sabi" in txt
    finally:
        db.projects.delete_one({"id": f["id"]})


# TV moodboards chapter: editorial collage images must be served via /public/tv/media (asset allowlist)
def test_tv_editorial_media_served(tok):
    C = tok["consultant"]
    f = fixture(C, "TEST P8B TV", "96" + SFX + "819", swaps=0, extra=False)
    sid = None
    try:
        s, p = call("POST", f"/families/{f['id']}/present", {}, C)
        sid = p["id"]
        call("PATCH", f"/present/{sid}", {"chapter": "moodboards"}, C)
        call("PATCH", f"/present/{sid}", {"focus": {"board": code("Maroon & Gold Heritage")}}, C)
        tvc = call("POST", f"/present/{sid}/tv", {}, C)[1]["code"]
        t = call("POST", "/public/tv/claim", {"code": tvc})[1]["token"]
        st = call("GET", f"/public/tv/state?token={t}")[1]
        b = st["moodboards"]["board"]
        assert b["type"] == "editorial" and "mood_words" not in b
        ids = [i["asset_id"] for i in b["images"] if i.get("asset_id")]
        assert len(ids) == len(b["images"]) and len(ids) >= 10
        for a in ids[:3]:
            assert raw(f"/public/tv/media/{a}/large?token={t}")[0] == 200
    finally:
        db.projects.delete_one({"id": f["id"]})
        db.tv_links.delete_many({"session_id": sid})
        db.present_sessions.delete_one({"id": sid})
