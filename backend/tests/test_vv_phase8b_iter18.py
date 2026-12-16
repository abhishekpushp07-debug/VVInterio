# Iteration 18: Cycle 8B retest — outlined logo, generate guard, background retry, forced-failure hook, print card layout
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import pymupdf
import pytest
from smoke_api import A, call, login
from p7_fixture import db
from test_vv_phase8a import raw


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def post(path, token, headers=None, timeout=60):
    h = {"Authorization": f"Bearer {token}", "User-Agent": "vv-smoke/1.0", **(headers or {})}
    req = urllib.request.Request(A + path, method="POST", headers=h, data=b"")
    t0 = time.time()
    r = urllib.request.urlopen(req, timeout=timeout)
    return r.status, json.loads(r.read()), time.time() - t0


def img(code, slot):
    return next(i for i in db.boards.find_one({"code": code})["images"] if i["slot"] == slot)


# Logo: wordmark outlined (no <text>), vector only
@pytest.mark.parametrize("v", ["light", "dark"])
def test_logo_no_text(v):
    s, d, ct = raw(f"/public/brand/logo/{v}")
    assert s == 200 and ct.startswith("image/svg+xml")
    assert b"<text" not in d and b"<image" not in d and b"<script" not in d and b"<path" in d


def test_brand_doc_absent():
    import time
    for _ in range(30):  # QA1 (isolation): another module saves test brand details and restores them a moment later
        b = db.brand.find_one({"id": "brand"}) or {}
        if not any(b.get(k) for k in ("address", "phone", "email", "gstin", "signatory_name", "signatory_title")):
            break
        time.sleep(1)
    assert not any(b.get(k) for k in ("address", "phone", "email", "gstin", "signatory_name", "signatory_title"))  # no invented values


# Generate guard: nothing pending → started false, no job created
def test_generate_guard(tok):
    n = db.editorial_jobs.count_documents({})
    s, d, _ = post("/editorial/generate", tok["designer"])
    assert s == 200 and d["started"] is False and d["job_id"] is None
    assert d["message"] == "Every image is already generated"
    assert db.editorial_jobs.count_documents({}) == n


def test_retry_consultant_forbidden(tok):
    s, _ = call("POST", "/editorial/E01/images/tile3/retry", token=tok["consultant"])[:2]
    assert s == 403


# Forced failure hook stays synchronous; state restored from the saved entry
def test_forced_failure_sync(tok):
    saved = img("E07", "light1")
    try:
        s, d, dt = post("/editorial/E07/images/light1/retry", tok["designer"], {"X-VV-Force-Gen-Failure": "1"})
        assert s == 200 and d["ok"] is False and d["image"]["status"] in ("failed", "Pending generation")
        assert "queued" not in d
    finally:
        db.boards.update_one({"code": "E07", "images.slot": "light1"}, {"$set": {"images.$": saved}})
    assert img("E07", "light1")["status"] == "ready"


# Print board card layout
def test_card_layout(tok):
    s, d, ct = raw("/editorial/E11/card.pdf", tok["owner"]) if raw.__code__.co_argcount > 1 else (None, None, None)
    if s is None:
        req = urllib.request.Request(A + "/editorial/E11/card.pdf", headers={"Authorization": f"Bearer {tok['owner']}", "User-Agent": "vv-smoke/1.0"})
        r = urllib.request.urlopen(req, timeout=60)
        d = r.read()
    doc = pymupdf.open(stream=d, filetype="pdf")
    assert doc.page_count == 1
    pg = doc[0]
    b = db.boards.find_one({"code": "E11"})
    words = pg.get_text("words")
    txt = pg.get_text()
    for w in b["mood_words"]:
        assert w in txt
    mood = [w for w in words if w[4].strip("·") and w[4] in " ".join(b["mood_words"]).split()]
    assert mood and all(w[3] < 160 for w in mood), "mood words must be in the maroon header (y<160)"
    pieces = [w for w in words if w[4] == "PIECES"]
    assert pieces
    px = pieces[0][0]
    assert px > pg.rect.width * 0.55, "PIECES in third column"
    infos = pg.get_image_info()
    prod = [i for i in infos if i["bbox"][1] > pieces[0][3] and i["bbox"][0] >= px - 2]
    assert len(prod) >= 1
    # no text overlaps a product image
    for i in prod:
        r = pymupdf.Rect(i["bbox"])
        hit = [w[4] for w in words if r.intersects(pymupdf.Rect(w[:4])) and w[4] != "PIECES"]
        assert not hit, hit
    # decor list (col 2, row 2) vs feature wall — just ensure all images inside page
    for i in infos:
        assert pymupdf.Rect(i["bbox"]) in pg.rect


# ONE real background retry on E01 tile3, then re-approve
@pytest.mark.skipif(os.environ.get("VV_ALLOW_PAID_TESTS") != "1", reason="PAID real image generation — set VV_ALLOW_PAID_TESTS=1 to run")
def test_real_retry_background(tok):
    s, d, dt = post("/editorial/E01/images/tile3/retry", tok["designer"])
    assert s == 200 and d.get("queued") is True and dt < 5, (d, dt)
    assert d["image"]["status"] == "generating"
    ready = None
    for _ in range(36):
        time.sleep(5)
        b = call("GET", "/moodboards/E01", token=tok["designer"])[1]
        im = next(i for i in b["images"] if i["slot"] == "tile3")
        if im["status"] != "generating":
            ready = im
            break
    assert ready and ready["status"] == "ready" and ready.get("approved") is None, ready
    s, r = call("PATCH", "/editorial/E01/images/tile3", {"approved": True}, token=tok["designer"])[:2]
    assert s == 200 and r["approved"] is True
