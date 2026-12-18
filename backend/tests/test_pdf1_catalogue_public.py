# PDF1 catalogue PDFs (public URL): upload/job progress, filters, review, crop, add → SPEC1 items, download, refusals, rights, edge cases
import io
import os
import sys
import time
import uuid

import httpx
import pytest
from PIL import Image

sys.path.insert(0, "/app/backend/e1_tests")
from pdf1_helpers import broken_pdf, encrypted_pdf, make_pdf  # noqa: E402

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
PDF = make_pdf(pages=10)


def client_for(email):
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    return httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=180)


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return client_for("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def S(owner):
    r = owner.post("/sim/societies", json={"name": f"tscheck-pdf1-t1-{uuid.uuid4().hex[:5]}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    assert owner.post(f"/sim/societies/{sid}/towers", json={"names": "T1-T2"}).status_code == 200
    tw = {t["code"]: t["id"] for t in owner.get(f"/sim/societies/{sid}").json()["towers"]}
    fl = {}
    for code, tid in tw.items():
        r = owner.post(f"/sim/towers/{tid}/flats", json={"code": "101", "rooms": [{"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]})
        assert r.status_code == 200, r.text
        fl[code] = r.json()["id"]
    return {"sid": sid, "towers": tw, "flats": fl}


def wait(c, jid, secs=150, seen=None):
    t0 = time.time()
    while True:
        j = c.get(f"/spec-pdf/jobs/{jid}").json()
        if seen is not None:
            seen.append((j["job"]["status"], j["job"]["page"], j["job"]["progress"]))
        if j["job"]["status"] in ("done", "failed") or time.time() - t0 > secs:
            return j
        time.sleep(0.5)


def cat(c, name):
    return next(t for t in c.get("/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == name)


def resolved_ids(c, fid):
    g = c.get(f"/spec/flats/{fid}/resolved").json()["groups"]
    return {x["id"]: x for gg in g for r in gg["rooms"] for x in r["items"]}


# Upload → queued job, progress increases, done with counts and filters
def test_upload_progress_filters(owner, S):
    r = owner.post(f"/spec-pdf/tower/{S['towers']['T1']}", files={"file": ("tscheck Hettich catalogue.pdf", PDF, "application/pdf")})
    assert r.status_code == 200, r.text
    j = r.json()
    S["job"] = j
    assert j["status"] == "queued" and j["pages"] == 10 and j["progress"] == "Page 0 of 10" and j["download"].endswith("/original")
    seen = []
    t0 = time.time()
    d = wait(owner, j["id"], seen=seen)
    S["secs"] = time.time() - t0
    print("progress seen:", seen[:3], "...", seen[-1], "secs", round(S["secs"], 1))
    assert d["job"]["status"] == "done", d["job"]
    pages_seen = [p for st, p, _ in seen if st == "running"]
    assert pages_seen == sorted(pages_seen)
    assert d["job"]["counts"] == {"candidates": 20, "pages": 10, "filtered": 20}
    for g in d["pages"]:
        assert [c["kind"] for c in g["candidates"]] == ["embedded", "embedded", "page"]
        why = sorted(c["reason"] for c in g["filtered"])
        assert why[0] == "Repeats on 10 of 10 pages — a logo or header" and why[1] == "Smaller than 300 px (64×64)", why
    S["d"] = d
    lst = owner.get(f"/spec-pdf/tower/{S['towers']['T1']}").json()["pdfs"]
    assert lst[0]["id"] == j["id"] and lst[0]["status"] == "done"


def test_candidate_images(owner, S):
    c = S["d"]["pages"][0]["candidates"][0]
    for v in ("thumb", "card", "original"):
        r = owner.get(f"/spec-pdf/candidates/{c['id']}/{v}")
        assert r.status_code == 200 and len(r.content) > 500, v
    assert Image.open(io.BytesIO(owner.get(f"/spec-pdf/candidates/{c['id']}/original").content)).size == (800, 600)
    page = S["d"]["pages"][0]["candidates"][2]
    im = Image.open(io.BytesIO(owner.get(f"/spec-pdf/candidates/{page['id']}/original").content))
    assert abs(im.size[0] - 1240) <= 2, im.size  # 595pt @150dpi
    assert owner.get(f"/spec-pdf/candidates/{c['id']}/huge").status_code == 404
    assert owner.get("/spec-pdf/candidates/pc-nope/thumb").status_code == 404


# Add (JRN-982)
def test_add(owner, S):
    pages = S["d"]["pages"]
    jid = S["job"]["id"]
    pick = [c["id"] for c in pages[0]["candidates"][:2]] + [c["id"] for c in pages[1]["candidates"][:2]]
    w = cat(owner, "Wardrobe")
    r = owner.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": pick})
    assert r.status_code == 400 and r.json()["error"]["message"]
    assert owner.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": [], "category_id": w["id"]}).status_code in (400, 422)
    other = S["d"]["pages"][3]["candidates"][0]["id"]
    assert owner.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": ["pc-nope"], "category_id": w["id"]}).status_code == 404
    r = owner.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": pick, "category_id": w["id"], "level": "luxe"})
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert [i["origin_label"] for i in items] == ["From tscheck Hettich catalogue p. 1"] * 2 + ["From tscheck Hettich catalogue p. 2"] * 2
    assert all(i["place_kind"] == "tower" and i["room_id"] == w["rooms"][0] and i["level"] == "luxe" for i in items)
    got = resolved_ids(owner, S["flats"]["T1"])
    assert {i["id"] for i in items} <= got.keys()
    assert not {i["id"] for i in items} & resolved_ids(owner, S["flats"]["T2"]).keys()
    # place items list shows origin label
    pl = owner.get(f"/spec/tower/{S['towers']['T1']}").json()
    assert sum(1 for i in pl["items"] if (i.get("origin_label") or "").startswith("From tscheck Hettich catalogue p.")) == 4
    r = owner.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": pick[:1] + [other], "category_id": w["id"]})
    assert r.status_code == 409
    # other id must not have been added (all-or-nothing)
    d = owner.get(f"/spec-pdf/jobs/{jid}").json()
    st = {c["id"]: c["status"] for g in d["pages"] for c in g["candidates"]}
    assert st[other] == "candidate" and all(st[x] == "added" for x in pick)
    S["w"] = w


# Crop (JRN-983)
def test_crop(owner, S):
    jid = S["job"]["id"]
    c = S["d"]["pages"][2]["candidates"][0]
    assert owner.post(f"/spec-pdf/candidates/{c['id']}/crop", json={"x": 0.6, "y": 0, "w": 0.5, "h": 0.5}).status_code == 400
    assert owner.post(f"/spec-pdf/candidates/{c['id']}/crop", json={"x": -0.1, "y": 0, "w": 0.5, "h": 0.5}).status_code in (400, 422)
    r = owner.post(f"/spec-pdf/candidates/{c['id']}/crop", json={"x": 0.1, "y": 0.1, "w": 0.3, "h": 0.3})
    assert r.status_code == 200 and r.json()["crop"]["w"] == 0.3
    r = owner.post(f"/spec-pdf/candidates/{c['id']}/crop")  # empty body clears
    assert r.status_code == 200 and r.json()["crop"] is None, r.text
    r = owner.post(f"/spec-pdf/candidates/{c['id']}/crop", json={"x": 0.25, "y": 0.25, "w": 0.5, "h": 0.5})
    assert r.status_code == 200
    card = Image.open(io.BytesIO(owner.get(f"/spec-pdf/candidates/{c['id']}/card").content))
    assert abs(card.size[0] / card.size[1] - 4 / 3) < 0.05
    it = owner.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": [c["id"]], "category_id": S["w"]["id"]}).json()["items"][0]
    assert Image.open(io.BytesIO(owner.get(f"/media/{it['asset_id']}/original").content)).size == (400, 300)
    assert Image.open(io.BytesIO(owner.get(f"/spec-pdf/candidates/{c['id']}/original").content)).size == (800, 600)


# Download (JRN-986)
def test_download(owner, consultant, S):
    for c in (owner, consultant):
        r = c.get(f"/spec-pdf/jobs/{S['job']['id']}/original")
        assert r.status_code == 200 and r.content == PDF and r.headers["content-type"] == "application/pdf"
    assert owner.get("/spec-pdf/jobs/pdf-nope/original").status_code == 404


def test_download_non_ascii_name(owner, S):
    small = make_pdf(pages=1)
    r = owner.post(f"/spec-pdf/tower/{S['towers']['T2']}", files={"file": ("tscheck Häfele — 2026 catalogue.pdf", small, "application/pdf")})
    assert r.status_code == 200, r.text
    S["job2"] = r.json()
    r = owner.get(f"/spec-pdf/jobs/{S['job2']['id']}/original")
    assert r.status_code == 200 and r.content == small, (r.status_code, r.text[:200])


# Refusals (JRN-985)
def test_refusals(owner, S):
    import pymupdf
    t = S["towers"]["T2"]
    before = len(owner.get(f"/spec-pdf/tower/{t}").json()["pdfs"])
    many = pymupdf.open()
    for _ in range(301):
        many.new_page()
    cases = {"enc.pdf": (encrypted_pdf(), "password-protected"), "broken.pdf": (broken_pdf(), "damaged"), "notes.pdf": (b"hello", "not a PDF"),
             "many.pdf": (many.tobytes(), "301 pages — the limit is 300")}
    for name, (data, why) in cases.items():
        r = owner.post(f"/spec-pdf/tower/{t}", files={"file": (name, data, "application/pdf")})
        assert r.status_code == 400 and why in r.json()["error"]["message"], (name, r.text[:200])
    assert len(owner.get(f"/spec-pdf/tower/{t}").json()["pdfs"]) == before


def test_refusal_over_200mb_public(owner, S):
    data = b"%PDF-1.7\n" + b"0" * (200 * 1024 * 1024 + 10)
    r = owner.post(f"/spec-pdf/tower/{S['towers']['T2']}", files={"file": ("huge.pdf", data, "application/pdf")}, timeout=280)
    print("huge status", r.status_code, r.text[:200])
    assert r.status_code == 400 and "larger than 200 MB" in r.json()["error"]["message"]


def test_bad_place(owner):
    assert owner.post("/spec-pdf/room/x", files={"file": ("a.pdf", PDF, "application/pdf")}).status_code == 404
    assert owner.post("/spec-pdf/tower/nope", files={"file": ("a.pdf", PDF, "application/pdf")}).status_code == 404


def test_flat_and_project_upload(owner, S):
    small = make_pdf(pages=2)
    for kind, pid in (("flat", S["flats"]["T2"]), ("project", S["sid"])):
        r = owner.post(f"/spec-pdf/{kind}/{pid}", files={"file": (f"tscheck {kind}.pdf", small, "application/pdf")})
        assert r.status_code == 200, (kind, r.text)
        d = wait(owner, r.json()["id"])
        assert d["job"]["status"] == "done", d["job"]


# Rights (JRN-987)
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
        assert c.get(f"/spec-pdf/jobs/{jid}/original").status_code == 200
    assert httpx.post(f"{BASE}/spec-pdf/tower/{t}", files={"file": ("a.pdf", PDF, "application/pdf")}).status_code == 401
    assert httpx.get(f"{BASE}/spec-pdf/tower/{t}").status_code == 401
    ds = client_for("designer@vvinterio.test")
    assert ds.get(f"/spec-pdf/jobs/{jid}").status_code == 200
    cid2 = S["d"]["pages"][6]["candidates"][0]["id"]
    assert ds.post(f"/spec-pdf/jobs/{jid}/add", json={"ids": [cid2], "category_id": S["w"]["id"]}).status_code == 200
