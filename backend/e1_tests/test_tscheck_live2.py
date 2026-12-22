"""LIVE2 API: one origin + health origin_ok, sliding session (renew at half-life, 12 h idle, 7-day cap), only a real 401 signs out,
the VV Interio logo (full / mark / favicons, never stretched), Live setup origin + logo steps, new PDFs carry the logo.
Exact-ID sessions and borrowed exact-ID flats; everything made here is deleted. 0 paid calls."""
import io
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from test_tscheck_live1_p38 import _drop  # noqa: E402

LOCAL = "http://127.0.0.1:8001/api"
JTIS = []


@pytest.fixture(scope="module")
def o():
    paid0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    yield client_for("owner@vvinterio.test")
    db.sessions.delete_many({"jti": {"$in": JTIS}})
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == paid0


def test_health_origin_ok():
    h = httpx.get(f"{BASE}/health", headers={"Origin": BASE.rsplit("/api", 1)[0]}, timeout=20).json()
    assert h["ok"] and h["origin_ok"] is True  # REQ-2640 meter
    assert httpx.get(f"{LOCAL}/health", headers={"Referer": "https://elsewhere.example/x"}, timeout=20).json()["origin_ok"] is False
    assert httpx.get(f"{LOCAL}/health", timeout=20).json()["origin_ok"] is None


def _session(user_id, signed_in_ago, left):
    now = datetime.now(timezone.utc)
    jti = f"uitest-live2-{uuid.uuid4().hex[:10]}"
    JTIS.append(jti)
    exp = now + left
    db.sessions.insert_one({"jti": jti, "user_id": user_id, "revoked": False, "created_at": (now - signed_in_ago).isoformat(), "expires_at": exp.isoformat(), "uitest": True})
    return jti, exp, jwt.encode({"sub": user_id, "jti": jti, "exp": exp}, os.environ["JWT_SECRET"], algorithm="HS256")


def _me(tok):
    return httpx.get(f"{LOCAL}/auth/me", cookies={"vv_session": tok}, timeout=20)


def test_sliding_session_renews_at_half_life_and_stops_at_7_days(o):
    uid = db.users.find_one({"email": "owner@vvinterio.test"})["id"]
    jti, exp, tok = _session(uid, timedelta(hours=7), timedelta(hours=5))  # under half of 12 h left → renews
    r = _me(tok)
    assert r.status_code == 200 and "vv_session" in r.headers.get("set-cookie", "")  # REQ-2642
    assert "HttpOnly" in r.headers["set-cookie"] and "Secure" in r.headers["set-cookie"] and "samesite=lax" in r.headers["set-cookie"].lower()
    new = datetime.fromisoformat(db.sessions.find_one({"jti": jti})["expires_at"])
    assert timedelta(hours=11, minutes=50) < new - datetime.now(timezone.utc) <= timedelta(hours=12)
    renewed = r.cookies.get("vv_session")
    assert jwt.decode(renewed, os.environ["JWT_SECRET"], algorithms=["HS256"])["jti"] == jti and _me(renewed).status_code == 200
    _, _, fresh = _session(uid, timedelta(hours=1), timedelta(hours=11))  # plenty left → no renewal
    r = _me(fresh)
    assert r.status_code == 200 and "vv_session" not in r.headers.get("set-cookie", "")
    jti3, exp3, old = _session(uid, timedelta(days=7) - timedelta(hours=1), timedelta(hours=2))  # 7-day cap is in 1 h → never extended past it
    r = _me(old)
    assert r.status_code == 200 and "vv_session" not in r.headers.get("set-cookie", "")
    _, _, gone = _session(uid, timedelta(hours=13), timedelta(seconds=-5))  # expired → a real 401
    assert _me(gone).status_code == 401


def test_logo_full_mark_favicons_and_brand(o):
    b = httpx.get(f"{LOCAL}/public/brand", timeout=20).json()
    assert b["vv_logo"] is True and b["mark"] == "/api/public/brand/mark"
    full = Image.open(io.BytesIO(httpx.get(f"{LOCAL}/public/brand/logo/dark", timeout=30).content))
    assert full.size == (1599, 1066)  # the original shape, never stretched
    mark = Image.open(io.BytesIO(httpx.get(f"{LOCAL}/public/brand/mark", timeout=30).content))
    assert mark.size == (512, 512) and mark.getpixel((2, 2)) == (0, 0, 0)  # square, black kept
    for n in (32, 180, 512):
        assert Image.open(io.BytesIO(httpx.get(f"{LOCAL}/public/brand/favicon/{n}", timeout=30).content)).size == (n, n)
    assert httpx.get(f"{LOCAL}/public/brand/favicon/64", timeout=20).status_code == 404
    assert client_for("designer@vvinterio.test").post("/brand/logo-vv").status_code == 403
    st = {s["id"]: s for s in o.get("/live1/setup", headers={"Origin": BASE.rsplit("/api", 1)[0]}).json()["steps"]}
    assert st["logo"]["done"] and st["logo"]["action"]["post"] == "/brand/logo-vv" and st["origin"]["done"]  # REQ-2649
    bad = {s["id"]: s for s in o.get("/live1/setup", headers={"Origin": "https://vvinterio.com"}).json()["steps"]}["origin"]
    assert not bad["done"] and "Emergent Support" in bad["detail"]


def test_new_pdfs_carry_the_logo(o):
    import fitz
    import cus2
    import pdf_quote
    from reportlab.platypus import Image as RLImage
    doc = fitz.open(stream=cus2.render(["<h1>Receipt</h1><p>uitest</p>"], "uitest", "uitest"), filetype="pdf")
    assert doc[0].get_images()  # receipts / agreements: the mark in the header
    assert isinstance(pdf_quote.brand_head(), RLImage)
    f = fxm.flat(o, "LIVE2 logo")
    try:
        r = o.post(f"/card1/{f['session']}/confirm", json={"anyway": True})
        assert r.status_code == 200
        v = db.pre5_versions.find_one({"family_id": f["family"]}, {"_id": 0, "id": 1}, sort=[("n", -1)])
        assert o.post(f"/meet3/families/{f['family']}/versions/{v['id']}/pdf").status_code == 200
        import time
        t = time.time()
        while time.time() - t < 150:
            row = next(x for x in o.get(f"/meet3/families/{f['family']}/confirmed").json()["rows"] if x["id"] == v["id"])
            if row["pdf"] != "making":
                break
            time.sleep(1)
        pdf = fitz.open(stream=o.get(f"/meet3/families/{f['family']}/versions/{v['id']}/pdf/{row['revisions'][-1]['rev']}").content, filetype="pdf")
        os.makedirs("/app/memory/product/live2/shots", exist_ok=True)
        for n in (0, 1):
            pdf[n].get_pixmap(dpi=60).save(f"/app/memory/product/live2/shots/pdf_book_page{n + 1}.png")
        fitz.open(stream=cus2.render(["<h1>Receipt</h1><p>uitest</p>"], "uitest", "uitest"), filetype="pdf")[0].get_pixmap(dpi=60).save("/app/memory/product/live2/shots/pdf_receipt_header.png")
        sizes = [(i[2], i[3]) for i in pdf[0].get_images(full=True)]
        assert (1599, 1066) in sizes  # cover: the full logo, its own shape
        assert any((i[2], i[3]) == (512, 512) for i in pdf[1].get_images(full=True))  # later pages: the mark in the footer
    finally:
        _drop(f)
