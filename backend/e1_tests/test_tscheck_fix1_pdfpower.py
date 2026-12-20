"""FIX1 PDF power-up (REQ-2069..2074, Q-1907/1908): free tier OCR + layout split + caption matching on a complex catalogue, AI vision tier with a
MOCKED client only (Gemini 3 Flash → Claude Opus 5.5 on low-confidence pages, $0.50 cap, real spend only), review API: confidence, box fix + Undo."""
import asyncio
import json
import shutil
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop  # noqa: E402

NAME = "tscheck FIX1 pdf power"
from conftest import LOOP  # noqa: E402


@pytest.fixture(scope="module")
def ans():
    from fix1_complex import build
    return build()


@pytest.fixture(scope="module")
def fx():
    from uitest_fix1_fixture import make
    drop(NAME)
    yield make(NAME, family=False, catalogue=False)
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.mark.skipif(not shutil.which("tesseract"), reason="written for the Tesseract engine (it keeps the space in 'Mira vase' on the sideways scan); "
                    "without the binary the RapidOCR-only expectations are test_builtin_pip_ocr_engine_alone")
def test_free_tier_on_the_complex_catalogue(ans):  # Q-1907 free ≥ 75 % (Plan 85 %), REQ-2069/2070
    from fix1_complex import free_run, score
    data, key = ans
    cands, fdb = free_run(data)
    s = score(cands, key)
    assert s["recall"] >= 0.85 and s["parsed"] >= 0.85, s
    pages = {p["page"]: p for p in fdb.pdf2_pages.rows}
    assert all(pages[n].get("ocr") for n in (2, 6, 8)) and pages[6]["angle"] in (90, 270) and not pages[4].get("ocr")
    open_ = lambda n: [c for c in cands if c["page"] == n and c["kind"] == "embedded" and c["status"] == "candidate"]  # noqa: E731
    assert len(open_(2)) == 4 and len(open_(3)) == 6 and len(open_(6)) == 3
    assert [c["pdf2"]["name"] for c in open_(3)] == [a["name"] for a in key if a["page"] == 3]  # numbered caption list → collage cells
    assert {c["pdf2"]["category"] for c in open_(6)} == {"Cushion", "Lamp", "Vase"}  # keyword guess after OCR on a sideways scan
    assert all(0 < c["pdf2"]["confidence"] <= 0.95 for c in cands if c.get("pdf2"))


def test_free_helpers():
    import pdf3_free as f
    assert f.material_of("Aria chair · solid wood, cane seat") == "solid wood" and f.material_of("no words") is None
    assert f.category_of("Noor pendant light") == "Pendant" and f.category_of("Kesar coffee table") == "Coffee table" and f.category_of("Gold") is None
    assert f.confidence({}) < 0.6 <= f.confidence({"name": "x", "category": "Lamp"}) and f.available()


def test_vision_parse_is_strict():
    import pdf3_vision as v
    got = v.parse('ok {"products":[{"box":[100,100,400,500],"name":"Aria lamp","category":"Lamp","size_cm":[20,20,45],"material":"brass","code":"LA-1",'
                  '"confidence":0.91},{"box":[1,2,3]},{"box":[0,0,10,10],"confidence":1},{"box":"x"}]}')
    assert got == [{"box": [0.1, 0.1, 0.4, 0.5], "name": "Aria lamp", "category": "Lamp", "size": {"w": 20.0, "d": 20.0, "h": 45.0}, "material": "brass", "code": "LA-1", "confidence": 0.91}]
    assert v.parse("no json") == [] and v.parse('{"products": 3}') == []


def mocked(key, low_page=7):
    """A fake vision client that answers from the answer key (boxes jittered); page 7 comes back unsure from Flash, sure from Opus."""
    seen = []
    r = random.Random(7)

    async def call(model, text, image):
        n = int(text.rsplit("Page ", 1)[1].strip(". "))
        seen.append((model, n))
        conf = 0.5 if (n == low_page and model == "flash") else 0.9
        rows = [{"box": [round(1000 * (v + r.uniform(-0.01, 0.01))) for v in a["box"]], "name": a["name"], "category": a["name"].split()[-1].title(),
                 "size_cm": [a["size"]["w"], a["size"]["d"], a["size"]["h"]], "material": "brass", "code": a["code"], "confidence": conf} for a in key if a["page"] == n]
        return json.dumps({"products": rows[:1] if conf < 0.6 else rows})
    return call, seen


def test_worker_then_mocked_ai_vision(fx, o, ans):  # REQ-2071/2072/2074, Q-1907 with AI ≥ 95 %, Q-1908
    import pdf2_ai
    import pdf3_vision
    from fix1_complex import score
    jid = fx["complex"]
    _, key = ans
    j = db.pdf_jobs.find_one({"id": jid})
    assert j["status"] == "done"
    free = score(list(db.pdf_candidates.find({"job_id": jid}, {"_id": 0})), key)
    assert free["recall"] >= 0.85, free  # the real worker process, Tesseract included
    e = o.get(f"/vv/pdfs/{jid}/ai").json()["estimate"]
    assert e["pages"] == 7 and e["model"] == "Gemini 3 Flash vision" and 0 < e["dollars"] <= e["up_to"] <= 0.5 and e["per_100_pages"] <= 0.5
    call, seen = mocked(key)
    st = LOOP.run_until_complete(pdf3_vision.run(jid, {"name": "tscheck"}, call=call))
    assert st["status"] == "done" and st["escalated"] == 1 and ("opus", 7) in seen and sum(m == "flash" for m, _ in seen) == 7
    cands = list(db.pdf_candidates.find({"job_id": jid}, {"_id": 0}))
    ai = score(cands, key, use_ai=True)
    assert ai["recall"] >= 0.95 and ai["parsed"] >= 0.95, ai
    mosaic = [c for c in cands if c["page"] == 7 and c["kind"] == "embedded"]
    assert sum(c.get("source") == "ai" for c in mosaic) >= 3 and any("AI found several products" in (c.get("reason") or "") for c in mosaic)
    assert all(c["pdf2_ai"]["model"] == "Claude Opus 5.5" for c in mosaic if c.get("pdf2_ai"))
    assert LOOP.run_until_complete(pdf2_ai.spent_on(jid)) == 0 and db.ai_calls.count_documents({"job_id": jid, "mock": True}) == 8  # tests never spend
    r = o.get(f"/vv/pdfs/{jid}").json()
    c7 = [c for g in r["pages"] if g["page"] == 7 for c in g["candidates"] if c["kind"] == "embedded" and c["status"] == "candidate"]
    assert c7 and all(c["confidence"] == 0.9 and not c["review"] and c["pbox"] for c in c7)
    st = LOOP.run_until_complete(pdf3_vision.run(jid, {"name": "tscheck"}, call=call, cap=0.0001))
    assert st["status"] == "stopped" and st["calls"] == 0  # the cap is checked before every call


def test_box_fix_and_undo(fx, o):  # REQ-2073
    jid = fx["complex"]
    c = db.pdf_candidates.find_one({"job_id": jid, "page": 4, "kind": "embedded", "status": "candidate"}, {"_id": 0})
    before = c["pbox"]
    r = o.post(f"/vv/pdfs/candidates/{c['id']}/box", json={"box": [0.05, 0.08, 0.35, 0.33]})
    assert r.status_code == 200 and r.json()["pbox"] == [0.05, 0.08, 0.35, 0.33] and r.json()["undo"] is True
    assert o.get(f"/api/spec-pdf/candidates/{c['id']}/thumb".replace("/api", "")).status_code == 200
    assert o.post(f"/vv/pdfs/candidates/{c['id']}/box", json={"box": [0.5, 0.5, 0.4, 0.9]}).status_code == 400
    u = o.post(f"/vv/pdfs/candidates/{c['id']}/box/undo")
    assert u.status_code == 200 and u.json()["pbox"] == before and u.json()["undo"] is False
    assert o.post(f"/vv/pdfs/candidates/{c['id']}/box/undo").status_code == 409
    assert client_for("consultant@vvinterio.test").post(f"/vv/pdfs/candidates/{c['id']}/box", json={"box": [0.1, 0.1, 0.3, 0.3]}).status_code == 403


def test_real_vision_call_refuses_under_tests():
    import pdf3_vision
    os.environ["VV_TESTS"] = "1"
    with pytest.raises(RuntimeError):
        LOOP.run_until_complete(pdf3_vision.real_call("flash", "Page 1.", ""))


def test_builtin_pip_ocr_engine_alone(ans, monkeypatch):  # production without the tesseract binary
    import pdf3_free
    from fix1_complex import free_run, score
    monkeypatch.setenv("PDF_OCR_ENGINE", "builtin")
    assert pdf3_free.engine() == "builtin" and pdf3_free.rapid() is not None and pdf3_free.available()
    data, key = ans
    cands, fdb = free_run(data)
    s = score(cands, key)
    assert s["recall"] >= 0.85 and s["parsed"] >= 0.9, s
    pages = {p["page"]: p for p in fdb.pdf2_pages.rows}
    assert all(pages[n].get("ocr") for n in (2, 6, 8)) and pages[6]["angle"] in (90, 270)


def test_ocr_engine_label_in_panels(fx, o, monkeypatch):
    import pdf3_free
    want = pdf3_free.ENGINE_LABEL[pdf3_free.engine()]
    assert o.get(f"/vv/models/{fx['model']}/pdfs").json()["ocr"] == want
    r = o.get(f"/vv/pdfs/{fx['complex']}").json()
    assert r["ocr"] == want and r["ocr_used"] >= 3
    assert set(pdf3_free.ENGINE_LABEL.values()) == {"OCR: built-in", "OCR: Tesseract eng+hin"}


def test_vision_only_pages_and_first_model(fx, ans):
    import pdf3_vision
    _, key = ans
    call, seen = mocked(key)
    st = LOOP.run_until_complete(pdf3_vision.run(fx["complex"], {"name": "tscheck"}, call=call, only=[2, 4], model="opus"))
    assert st["status"] == "done" and seen == [("opus", 2), ("opus", 4)] and st["escalated"] == 0
