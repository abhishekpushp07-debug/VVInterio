"""FIX1 (Studio trust) — Mark ready on essentials only, Still-to-add lines, Owner revert, model Delete ignoring its source flat, soft Delete /
Undo of products (refused when hearted), GLB 3D upload, PDF reader (Ø/W×D×H/codes, scanned-page split, no text-only page pictures, Re-read
page, answer-key recall), PDF AI switch + plain errors + real-spend cap, AI overview, solid toasts. No paid AI, no external calls."""
import asyncio
import io
import os
import sys

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop  # noqa: E402

NAME = "tscheck FIX1"


@pytest.fixture(scope="module")
def fx():
    from uitest_fix1_fixture import make
    drop(NAME)
    yield make(NAME)
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_mark_ready_needs_only_essentials_and_owner_can_revert(fx, o):
    m = o.get(f"/vv/models/{fx['model']}").json()
    assert m["status_label"] == "In progress" and m["gaps"] >= 3
    texts = [g["text"] for g in m["gaps_list"]]
    assert "Living room: add 2 more patterns" in texts and "Study: add 3 more patterns" in texts
    assert any(t.startswith("Living room · Sofa: add ") and t.endswith("more products") for t in texts)
    assert {g["target"] for g in m["gaps_list"]} >= {f"space-{fx['spaces']['Study']}", f"cat-{fx['sofa']}", "gallery", "plan2d"}
    r = o.post(f"/vv/models/{fx['model']}/confirm")
    assert r.status_code == 200 and r.json()["status_label"] == "Ready"  # gaps are advice now
    assert client_for("designer@vvinterio.test").post(f"/vv/models/{fx['model']}/unconfirm").status_code == 403
    assert o.post(f"/vv/models/{fx['model']}/unconfirm").json()["status_label"] == "In progress"
    t = o.get(f"/vv/towers/{fx['tower']}").json()["models"][0]
    assert t["status_label"] == "In progress" and t["gaps"] == m["gaps"]


def test_mark_ready_without_walkthrough_or_gallery_is_refused_and_delete_ignores_source_flat(o):
    drop(f"{NAME} bare")
    p = o.post("/vv/projects", json={"name": f"{NAME} bare"}).json()
    tw = p["towers"][0]["id"]
    o.post(f"/vv/towers/{tw}/paste", json={"text": "101"})
    u = next(x["id"] for f in o.get(f"/vv/towers/{tw}").json()["floors"] for x in f["flats"])
    m = o.post(f"/vv/towers/{tw}/models", json={"ref_unit_id": u}).json()
    o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room"}]})
    r = o.post(f"/vv/models/{m['id']}/confirm")
    assert r.status_code == 409 and "walkthrough or a gallery" in r.text
    assert o.delete(f"/vv/models/{m['id']}").status_code == 200
    assert db.units.find_one({"id": u})["model_id"] is None
    drop(f"{NAME} bare")


def test_model_with_a_family_on_its_flat_asks_to_archive(fx, o):
    r = o.delete(f"/vv/models/{fx['model']}")
    assert r.status_code == 409 and "archive instead" in r.text


def test_product_soft_delete_undo_and_hearted_refusal(fx, o):
    items = [x["id"] for x in db.vv_items.find({"kind": "product", "owner_id": fx["model"], "deleted_at": None}, {"id": 1})]
    free = next(i for i in items if i != fx["hearted"])
    r = o.delete(f"/vv/items/{fx['hearted']}")
    assert r.status_code == 409 and "archive instead" in r.text
    assert o.delete(f"/vv/items/{free}").json()["deleted"] is True
    assert free in [x["id"] for x in o.get(f"/vv/models/{fx['model']}/deleted").json()["items"]]
    assert o.post(f"/vv/items/{free}/restore").json()["deleted"] is False
    assert db.vv_items.find_one({"id": free})["deleted_at"] is None
    assert client_for("consultant@vvinterio.test").delete(f"/vv/items/{free}").status_code == 403


def test_glb_3d_upload(fx, o):
    glb = b"glTF" + (2).to_bytes(4, "little") + (20).to_bytes(4, "little") + b"\x00" * 8
    r = o.post(f"/vv/models/{fx['model']}/plans/3d", files={"file": ("olive.glb", glb, "model/gltf-binary")})
    assert r.status_code == 200 and r.json()["plan3d"]["ext"] == "glb" and r.json()["plan3d"]["asset_id"] is None
    assert o.post(f"/vv/models/{fx['model']}/plans/2d", files={"file": ("olive.glb", glb, "model/gltf-binary")}).status_code == 400
    assert o.post(f"/vv/models/{fx['model']}/plans/3d", files={"file": ("fake.glb", b"nope", "model/gltf-binary")}).status_code == 400


def test_reader_parses_round_and_labelled_sizes_and_codes():
    import pdf2_text as t
    assert t.size_of("VS-204  Ø18 x H32 cm") == {"w": 18.0, "d": 18.0, "h": 32.0}
    assert t.size_of("MD-104 · W 30 × D 30 × H 55 cm") == {"w": 30.0, "d": 30.0, "h": 55.0}
    assert t.size_of("W 48 x D 20 x H 30 in")["w"] == pytest.approx(121.9, abs=0.2)
    assert t.size_of("Ø 450 x H 600 mm") == {"w": 45.0, "d": 45.0, "h": 60.0}
    assert [t.code_of(x) for x in ("VS-204 Ø18 x H32 cm", "TR310A 60 x 40 x 5 cm", "W 48 x D 20 x H 30 in", "Aria table lamp")] == ["VS-204", "TR310A", None, None]


def test_scanned_page_splits_into_product_blocks():
    import pdf1_worker as w
    from uitest_audit1_fixture import photo
    sc = Image.new("RGB", (1240, 1754), "white")
    for x, y in ((80, 120), (680, 120), (80, 960)):
        sc.paste(Image.open(io.BytesIO(photo(x + y, (480, 620)))), (x, y))
    boxes = w.boxes_of(sc)
    assert len(boxes) == 3 and all(b[2] - b[0] > 400 and b[3] - b[1] > 500 for b in boxes)


def test_answer_key_catalogue_recall_and_reread(fx, o):
    from fix1_catalogue import build, score
    _, ans = build()
    cands = list(db.pdf_candidates.find({"job_id": fx["pdf"]}, {"_id": 0}))
    s = score(cands, ans)
    assert s["recall"] >= 0.95 and s["parsed"] >= 0.9, s
    assert not [c for c in cands if c["page"] in (2, 8, 9)]  # text-only pages add no whole-page picture
    assert [c["reason"] for c in cands if c["page"] == 7 and not c.get("split") and c["kind"] == "embedded"] == ["Scanned page — split into separate products"]
    pages = o.get(f"/vv/pdfs/{fx['pdf']}").json()["pages"]
    assert len(pages) == 9 and {g["page"]: g["status"] for g in pages}[7] == "read"
    r = o.post(f"/vv/pdfs/{fx['pdf']}/pages/5/reread")
    assert r.status_code == 200 and r.json()["photos"] == 9
    assert score(list(db.pdf_candidates.find({"job_id": fx["pdf"]}, {"_id": 0})), ans)["recall"] >= 0.95


def test_pdf_ai_switch_errors_and_real_spend(fx, o):
    import paid_ai
    import pdf2_ai
    assert "pdf2" in paid_ai.FEATURES and "pdf2" in paid_ai.DEFAULT_ON
    prev = db.paid_ai_switch.find_one({"id": "owner"}, {"_id": 0, "pdf2": 1}) or {}
    db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"pdf2": False}}, upsert=True)
    import pdf2
    from core import AppError
    from conftest import LOOP as loop
    try:  # in-process (the conftest gate skips any HTTP POST to /ai/run): switched off → 423 and no call
        with pytest.raises(AppError) as e:
            loop.run_until_complete(pdf2.ai_run(fx["pdf"], {"name": "tscheck", "role": "Owner", "email": "owner@vvinterio.test"}))
        assert e.value.status == 423 and "switched off" in str(e.value.message)
    finally:
        db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"pdf2": prev.get("pdf2", True)}})
    assert pdf2_ai.why("BudgetExceeded: Budget has been exceeded").startswith("AI balance is low")
    assert pdf2_ai.why("AuthenticationError: 401 invalid api key").startswith("The AI key")
    assert pdf2_ai.why("RateLimitError 429").startswith("AI service is busy")

    import pdf3_vision

    async def boom(*a):
        raise RuntimeError("Budget has been exceeded! Current cost: 1.2")
    for engine in (pdf2_ai, pdf3_vision):  # text-first and page-vision runs fail the same plain way
        loop.run_until_complete(engine.run(fx["pdf"], {"name": "tscheck", "id": "x"}, call=boom))
        st = db.pdf_jobs.find_one({"id": fx["pdf"]})["pdf2"]["ai"]
        assert st["status"] == "failed" and st["message"].startswith("AI balance is low") and st["spent"] == 0
    assert loop.run_until_complete(pdf2_ai.spent_on(fx["pdf"])) == 0  # failed / test calls never count against the cap
    assert db.ai_calls.find_one({"job_id": fx["pdf"], "ok": False})["error"].startswith("RuntimeError")


def test_ai_overview_lists_every_paid_feature(o):
    import paid_ai
    d = o.get("/paid-ai/overview").json()
    keys = {f["key"] for f in d["features"]}
    assert set(paid_ai.FEATURES) | {"pdf2", "hj"} <= keys
    assert {f["key"]: f["cap"] for f in d["features"]}["hj"] == 1000.0 and len(d["last"]) <= 20
    assert client_for("designer@vvinterio.test").get("/paid-ai/overview").status_code == 403


def test_toasts_are_solid_and_high_contrast():
    css = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../frontend/src/lg.css")).read()
    block = css[css.index("FIX1 — toasts"):css.index("LG.21")]
    assert "backdrop-filter: none !important" in block and "rgba(255,255,255,.66)" not in block

    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def ratio(a, b):
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)
    for fg, bg in (("#1F1F1F", "#FFFFFF"), ("#F5F5F5", "#1C1C1E"), ("#0B1B2B", "#9CC7F0"), ("#157F3D", "#FFFFFF"), ("#B42318", "#FFFFFF"), ("#4ADE80", "#1C1C1E")):
        assert fg in block and bg in block and ratio(fg, bg) >= 4.5, (fg, bg)
