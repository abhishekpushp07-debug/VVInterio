# SDET pdf1: independent checks (resume listing, refusals, ä—₹ download, rights, live health under 100-page load)
import statistics
import time
import uuid

import httpx
from conftest import client_for
from pdf1_helpers import broken_pdf, encrypted_pdf, make_pdf
from spec1_helpers import society

BASE = "http://localhost:8001/api"


def _soc(owner):
    return society(owner, f"sdet-pdf-{uuid.uuid4().hex[:5]}", flats=("101",))


def test_resume_listing(owner):
    s = _soc(owner)
    t = s["towers"]["T1"]
    j = owner.post(f"/spec-pdf/tower/{t}", files={"file": ("tscheck-resume.pdf", make_pdf(pages=6, seed=31), "application/pdf")}).json()
    lst = owner.get(f"/spec-pdf/tower/{t}").json()["pdfs"]
    row = next(p for p in lst if p["id"] == j["id"])
    assert row["progress"].startswith("Page ") and "of 6" in row["progress"]
    t0 = time.time()
    while owner.get(f"/spec-pdf/jobs/{j['id']}").json()["job"]["status"] != "done":
        assert time.time() - t0 < 120
        time.sleep(1)
    row = next(p for p in owner.get(f"/spec-pdf/tower/{t}").json()["pdfs"] if p["id"] == j["id"])
    assert row["status"] == "done"


def test_refuse_and_unicode_download(owner):
    t = _soc(owner)["towers"]["T1"]
    for name, data, why in (("e.pdf", encrypted_pdf(), "password"), ("b.pdf", broken_pdf(), "damaged")):
        r = owner.post(f"/spec-pdf/tower/{t}", files={"file": (name, data, "application/pdf")})
        assert r.status_code == 400 and why in r.json()["error"]["message"]
    data = make_pdf(pages=1, seed=77)
    j = owner.post(f"/spec-pdf/tower/{t}", files={"file": ("tscheck ä — ₹.pdf", data, "application/pdf")}).json()
    r = owner.get(f"/spec-pdf/jobs/{j['id']}/original")
    assert r.status_code == 200 and r.content == data


def test_rights(owner):
    t = _soc(owner)["towers"]["T1"]
    j = owner.post(f"/spec-pdf/tower/{t}", files={"file": ("tscheck-r.pdf", make_pdf(pages=1, seed=5), "application/pdf")}).json()
    for em in ("consultant@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(em)
        assert c.post(f"/spec-pdf/tower/{t}", files={"file": ("a.pdf", b"%PDF", "application/pdf")}).status_code == 403
        assert c.get(f"/spec-pdf/jobs/{j['id']}").status_code == 403
        assert c.get(f"/spec-pdf/tower/{t}").status_code == 200
        assert c.get(f"/spec-pdf/jobs/{j['id']}/original").status_code == 200
    assert httpx.get(f"{BASE}/spec-pdf/tower/{t}").status_code == 401


def _p95(n=40):
    xs = []
    for _ in range(n):
        t0 = time.perf_counter()
        httpx.get(f"{BASE}/health", timeout=10)
        xs.append((time.perf_counter() - t0) * 1000)
        time.sleep(0.05)
    return statistics.quantiles(xs, n=20)[18]


def test_health_under_load(owner):
    base = _p95()
    t = _soc(owner)["towers"]["T1"]
    j = owner.post(f"/spec-pdf/tower/{t}", files={"file": ("tscheck-100.pdf", make_pdf(pages=100, seed=13), "application/pdf")}).json()
    time.sleep(1)
    loaded = _p95(60)
    st = owner.get(f"/spec-pdf/jobs/{j['id']}").json()["job"]
    print("baseline", base, "loaded", loaded, st["progress"])
    assert loaded - base < 500, (base, loaded)
