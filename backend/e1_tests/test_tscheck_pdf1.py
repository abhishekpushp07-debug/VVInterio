# PDF1 catalogue PDFs: refusals, background job + progress, filters, review by page, crop, Add N → SPEC1 items with PDF + page, download, rights
import io
import time
import uuid

import httpx
import pytest
from conftest import client_for
from PIL import Image
from pdf1_helpers import broken_pdf, encrypted_pdf, make_pdf
from spec1_helpers import cat, resolved_ids, society

PDF = make_pdf(pages=10)


def wait(c, jid, secs=120):
    t0 = time.time()
    while True:
        j = c.get(f"/spec-pdf/jobs/{jid}").json()
        if j["job"]["status"] in ("done", "failed") or time.time() - t0 > secs:
            return j
        time.sleep(1)


@pytest.fixture(scope="module")
def S(owner):
    s = society(owner, f"pdf-{uuid.uuid4().hex[:5]}", flats=("101", "201"))
    r = owner.post(f"/spec-pdf/tower/{s['towers']['T1']}", files={"file": ("tscheck Hettich catalogue.pdf", PDF, "application/pdf")})
    assert r.status_code == 200, r.text
    s["job"] = r.json()
    return s


def test_job_progress_and_filters(owner, S):
    j = S["job"]
    assert j["status"] == "queued" and j["pages"] == 10 and j["progress"] == "Page 0 of 10" and j["title"] == "tscheck Hettich catalogue"
    lst = owner.get(f"/spec-pdf/tower/{S['towers']['T1']}").json()["pdfs"]
    assert lst[0]["id"] == j["id"] and lst[0]["progress"].startswith("Page ")
    d = wait(owner, j["id"])
    assert d["job"]["status"] == "done" and d["job"]["page"] == 10, d["job"]
    assert d["job"]["counts"] == {"candidates": 20, "pages": 10, "filtered": 20}
    assert [g["page"] for g in d["pages"]] == list(range(1, 11))
    for g in d["pages"]:
        assert [c["kind"] for c in g["candidates"]] == ["embedded", "embedded", "page"] and all(c["w"] == 800 for c in g["candidates"][:2])
        why = sorted(c["reason"] for c in g["filtered"])
        assert why[0].startswith("Repeats on 10 of 10 pages") and why[1].startswith("Smaller than 300 px")
    S["d"] = d
    c = d["pages"][0]["candidates"][0]
    for v in ("thumb", "card", "original"):
        r = owner.get(c["thumb"].replace("/api", "", 1).replace("/thumb", f"/{v}"))
        assert r.status_code == 200 and len(r.content) > 500
    assert Image.open(io.BytesIO(owner.get(c["thumb"].replace("/api", "", 1).replace("/thumb", "/original")).content)).size == (800, 600)  # original quality


def test_add_from_pages_and_crop(owner, S):
    pages = S["d"]["pages"]
    pick = [c["id"] for c in pages[0]["candidates"][:2]] + [c["id"] for c in pages[1]["candidates"][:2]]
    w = cat(owner, "Wardrobe")
    assert owner.post(f"/spec-pdf/jobs/{S['job']['id']}/add", json={"ids": pick}).status_code == 400  # category required
    r = owner.post(f"/spec-pdf/jobs/{S['job']['id']}/add", json={"ids": pick, "category_id": w["id"]})
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert len(items) == 4 and [i["origin_label"] for i in items] == ["From tscheck Hettich catalogue p. 1"] * 2 + ["From tscheck Hettich catalogue p. 2"] * 2
    assert all(i["place_kind"] == "tower" and i["room_id"] == w["rooms"][0] and i["private"] is False for i in items)
    got = resolved_ids(owner, S["flats"]["T1"]["101"])
    assert {i["id"] for i in items} <= got.keys() and got[items[0]["id"]]["from"] == "From tower T1"
    assert not {i["id"] for i in items} & resolved_ids(owner, S["flats"]["T2"]["101"]).keys()
    assert owner.post(f"/spec-pdf/jobs/{S['job']['id']}/add", json={"ids": pick[:1], "category_id": w["id"]}).status_code == 409  # already added
    c = pages[2]["candidates"][0]
    assert owner.post(f"/spec-pdf/candidates/{c['id']}/crop", json={"x": 0.6, "y": 0, "w": 0.5, "h": 0.5}).status_code == 400
    r = owner.post(f"/spec-pdf/candidates/{c['id']}/crop", json={"x": 0.25, "y": 0.25, "w": 0.5, "h": 0.5})
    assert r.status_code == 200 and r.json()["crop"]["w"] == 0.5
    it = owner.post(f"/spec-pdf/jobs/{S['job']['id']}/add", json={"ids": [c["id"]], "category_id": w["id"]}).json()["items"][0]
    big = owner.get(f"/media/{it['asset_id']}/original").content
    assert Image.open(io.BytesIO(big)).size == (400, 300)  # the crop is the picture
    assert Image.open(io.BytesIO(owner.get(f"/spec-pdf/candidates/{c['id']}/original").content)).size == (800, 600)  # original kept
    d = owner.get(f"/spec-pdf/jobs/{S['job']['id']}").json()
    assert sum(x["status"] == "added" for g in d["pages"] for x in g["candidates"]) == 5


def test_download_bytes_match(owner, consultant, S):
    for c in (owner, consultant):
        r = c.get(f"/spec-pdf/jobs/{S['job']['id']}/original")
        assert r.status_code == 200 and r.content == PDF and r.headers["content-type"] == "application/pdf"


def test_refusals(owner, S):
    import pymupdf
    t = S["towers"]["T2"]
    many = pymupdf.open()
    for _ in range(301):
        many.new_page()
    cases = {"enc.pdf": (encrypted_pdf(), "password-protected"), "broken.pdf": (broken_pdf(), "damaged"), "notes.pdf": (b"hello", "not a PDF"),
             "many.pdf": (many.tobytes(), "301 pages"), "huge.pdf": (b"%PDF-1.7\n" + b"0" * (200 * 1024 * 1024 + 10), "larger than 200 MB")}
    for name, (data, why) in cases.items():
        r = owner.post(f"/spec-pdf/tower/{t}", files={"file": (name, data, "application/pdf")})
        assert r.status_code == 400 and why in r.json()["error"]["message"], (name, r.text[:200])
    assert owner.get(f"/spec-pdf/tower/{t}").json()["pdfs"] == []


def test_rights(owner, consultant, S):
    fd = client_for("frontdesk@vvinterio.test")
    t, jid = S["towers"]["T1"], S["job"]["id"]
    cid = S["d"]["pages"][5]["candidates"][0]["id"]
    for c in (consultant, fd):
        assert c.post(f"/spec-pdf/tower/{t}", files={"file": ("a.pdf", PDF, "application/pdf")}).status_code == 403
        assert c.get(f"/spec-pdf/jobs/{jid}").status_code == 403
        assert c.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": [cid], "category_id": "x"}).status_code == 403
        assert c.post(f"/spec-pdf/candidates/{cid}/crop", json={"x": 0, "y": 0, "w": 0.5, "h": 0.5}).status_code == 403
        assert c.get(f"/spec-pdf/candidates/{cid}/thumb").status_code == 403
        assert c.get(f"/spec-pdf/tower/{t}").status_code == 200
    assert httpx.post(f"{owner.base_url}spec-pdf/tower/{t}", files={"file": ("a.pdf", PDF, "application/pdf")}).status_code == 401
    assert client_for("designer@vvinterio.test").get(f"/spec-pdf/jobs/{jid}").status_code == 200


def test_load_report():
    import json
    r = json.load(open("/app/memory/product/pdf1/load.json"))
    assert r["p100"]["status"] == "done" and r["p100"]["pages"] == 100
    assert r["health"]["p95_increase_ms"] < 500  # Q-1383
    assert r["p40"]["seconds"] < 120  # Q-1380
    assert r["guard"]["changed"] == []


def test_iteration85_fixes(owner, S):
    from concurrent.futures import ThreadPoolExecutor
    from urllib.parse import quote
    t = S["towers"]["T2"]
    name = 'tscheck Häfele — 2026 ₹ catalogue.pdf'
    small = make_pdf(pages=2, seed=9)
    j = owner.post(f"/spec-pdf/tower/{t}", files={"file": (name, small, "application/pdf")}).json()
    r = owner.get(f"/spec-pdf/jobs/{j['id']}/original")
    assert r.status_code == 200 and r.content == small and quote(name) in r.headers["content-disposition"]  # non-Latin-1 names download
    d = wait(owner, j["id"])
    assert owner.post(f"/spec-pdf/jobs/{j['id']}/retry").status_code == 409  # only a stopped PDF runs again
    cid, w = d["pages"][0]["candidates"][0]["id"], cat(owner, "Bed")["id"]
    with ThreadPoolExecutor(2) as ex:
        codes = sorted(f.result().status_code for f in [ex.submit(owner.post, f"/spec-pdf/jobs/{j['id']}/add", json={"ids": [cid], "category_id": w}) for _ in range(2)])
    assert codes == [200, 409]  # a double tap adds once
    assert sum(1 for x in resolved_ids(owner, S["flats"]["T2"]["101"]).values() if (x.get("origin") or {}).get("candidate") == cid) == 1
