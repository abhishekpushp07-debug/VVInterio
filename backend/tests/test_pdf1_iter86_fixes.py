# PDF1 iteration-86 fixes (public URL): non-ASCII download header, atomic Add, retry, worker late-look/nudge
import os
import sys
import threading
import time
import uuid
from urllib.parse import quote

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/e1_tests")
from pdf1_helpers import make_pdf  # noqa: E402

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
PW = ENV["SEED_STAFF_PASSWORD"]
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def login(email):
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["token"]


def client(tok):
    return httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {tok}"}, timeout=180)


@pytest.fixture(scope="module")
def tok():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def owner(tok):
    return client(tok)


@pytest.fixture(scope="module")
def S(owner):
    r = owner.post("/sim/societies", json={"name": f"tscheck-pdf1-i86-{uuid.uuid4().hex[:5]}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    assert owner.post(f"/sim/societies/{sid}/towers", json={"names": "T1-T2"}).status_code == 200
    tw = {t["code"]: t["id"] for t in owner.get(f"/sim/societies/{sid}").json()["towers"]}
    return {"sid": sid, "towers": tw}


def wait(c, jid, secs=120):
    t0 = time.time()
    while True:
        j = c.get(f"/spec-pdf/jobs/{jid}").json()
        if j["job"]["status"] in ("done", "failed") or time.time() - t0 > secs:
            return j
        time.sleep(0.5)


def cat_id(c, name="Wardrobe"):
    return next(t for t in c.get("/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == name)["id"]


def upload(c, tid, name, pdf):
    r = c.post(f"/spec-pdf/tower/{tid}", files={"file": (name, pdf, "application/pdf")})
    assert r.status_code == 200, r.text
    return r.json()


# HIGH fix: non-ASCII file name download
def test_download_non_ascii_header(owner, S):
    name = "tscheck Häfele — 2026 ₹ catalogue.pdf"
    pdf = make_pdf(pages=1)
    j = upload(owner, S["towers"]["T2"], name, pdf)
    r = owner.get(f"/spec-pdf/jobs/{j['id']}/original")
    assert r.status_code == 200 and r.content == pdf
    cd = r.headers["content-disposition"]
    cd.encode("ascii")
    assert 'filename="' in cd and f"filename*=UTF-8''{quote(name)}" in cd, cd
    # name with quotes / backslash
    j2 = upload(owner, S["towers"]["T2"], 'tscheck "quoted" \\ x.pdf', pdf)
    r = owner.get(f"/spec-pdf/jobs/{j2['id']}/original")
    assert r.status_code == 200 and r.content == pdf, r.text[:200]
    print("CD:", cd, "|", r.headers["content-disposition"])


# Add is atomic: two concurrent adds of the same candidate → one 200, one 409
def test_concurrent_add(tok, owner, S):
    j = upload(owner, S["towers"]["T1"], "tscheck race.pdf", make_pdf(pages=2))
    d = wait(owner, j["id"])
    assert d["job"]["status"] == "done"
    cid = d["pages"][0]["candidates"][0]["id"]
    body = {"ids": [cid], "category_id": cat_id(owner)}
    res = []
    barrier = threading.Barrier(2)

    def go():
        with client(tok) as c:
            barrier.wait()
            res.append(c.post(f"/spec-pdf/jobs/{j['id']}/add", json=body))
    ts = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    codes = sorted(r.status_code for r in res)
    assert codes == [200, 409], [(r.status_code, r.text[:200]) for r in res]
    n = DB.spec_items.count_documents({"origin.candidate": cid}) if "spec_items" in DB.list_collection_names() else None
    c = DB.pdf_candidates.find_one({"id": cid})
    assert c["status"] == "added" and c["item_id"]
    print("items with candidate:", n)
    if n is not None:
        assert n == 1
    S["race_job"] = j["id"]
    # a 2nd batch race of 3 candidates (overlapping sets)
    cands = [x["id"] for x in d["pages"][1]["candidates"]][:2]
    res.clear()
    barrier2 = threading.Barrier(3)

    def go2(ids):
        with client(tok) as c:
            barrier2.wait()
            res.append(c.post(f"/spec-pdf/jobs/{j['id']}/add", json={"ids": ids, "category_id": body["category_id"]}))
    ts = [threading.Thread(target=go2, args=(cands,)) for _ in range(3)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    codes = sorted(r.status_code for r in res)
    assert codes.count(200) == 1 and codes.count(409) == 2, codes
    for x in cands:
        assert DB.pdf_candidates.find_one({"id": x})["status"] == "added"
        if n is not None:
            assert DB.spec_items.count_documents({"origin.candidate": x}) == 1


# Retry: 409 for done; failed → queued → done
def test_retry(owner, S):
    jid = S["race_job"]
    r = owner.post(f"/spec-pdf/jobs/{jid}/retry")
    assert r.status_code == 409, r.text
    j = upload(owner, S["towers"]["T2"], "tscheck retry.pdf", make_pdf(pages=3))
    assert wait(owner, j["id"])["job"]["status"] == "done"
    DB.pdf_jobs.update_one({"id": j["id"]}, {"$set": {"status": "failed", "error": "Processing stopped: Test. Upload the PDF again."}})
    assert owner.get(f"/spec-pdf/jobs/{j['id']}").json()["job"]["status"] == "failed"
    r = owner.post(f"/spec-pdf/jobs/{j['id']}/retry")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "queued" and r.json()["error"] is None and r.json()["page"] == 0
    d = wait(owner, j["id"])
    assert d["job"]["status"] == "done" and d["job"]["counts"]["pages"] == 3, d["job"]
    assert owner.post("/spec-pdf/jobs/pdf-nope/retry").status_code == 404
    fd = client(login("frontdesk@vvinterio.test"))
    assert fd.post(f"/spec-pdf/jobs/{j['id']}/retry").status_code == 403
    assert httpx.post(f"{BASE}/spec-pdf/jobs/{j['id']}/retry").status_code == 401


# Worker late-look: back-to-back uploads and one ~3.5 s after the first finishes all reach done
def test_back_to_back_and_late(owner, S):
    t = S["towers"]["T1"]
    a = upload(owner, t, "tscheck b2b-a.pdf", make_pdf(pages=2, seed=3))
    b = upload(owner, t, "tscheck b2b-b.pdf", make_pdf(pages=2, seed=4))
    assert wait(owner, a["id"])["job"]["status"] == "done"
    for delay in (3.0, 3.5, 4.0):
        time.sleep(delay)
        c = upload(owner, t, f"tscheck late-{delay}.pdf", make_pdf(pages=1, seed=5))
        t0 = time.time()
        # poll the list only (nudge path) without the job endpoint first few secs
        while time.time() - t0 < 60:
            st = DB.pdf_jobs.find_one({"id": c["id"]})["status"]
            if st == "done":
                break
            time.sleep(0.5)
        print(f"late {delay}s: {st} in {time.time() - t0:.1f}s (no polling)")
        if st != "done":
            d = wait(owner, c["id"], secs=40)  # job endpoint nudges after 10 s
            print(f"  after nudge: {d['job']['status']} total {time.time() - t0:.1f}s")
            assert d["job"]["status"] == "done"
    assert wait(owner, b["id"])["job"]["status"] == "done"
