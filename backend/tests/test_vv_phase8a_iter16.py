# Iteration 16: independent checks for Cycle 8A — brand kit API + v2 Selection PDF + v1 frozen integrity
import hashlib
import io
import json
import sys
import time
import urllib.request
import uuid

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import pymupdf
import pytest
from PIL import Image
from smoke_api import A, call, login
from p7_fixture import db, fixture, op
SERIAL = "brand"  # REL3: writes the live brand / logo (conftest.serial_shared_state)

BAD = "Upload an SVG, or a PNG at least 512 px wide"
SFX = str(int(time.time()) % 100000).zfill(5)
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="200" viewBox="0 0 600 200"><rect width="600" height="200" fill="#00AA00"/><text x="20" y="120" font-size="80">TESTLOGO</text></svg>'


def raw(path, tok=None, method="GET", body=None, ctype=None):
    h = {"User-Agent": "vv-smoke/1.0", **({"Authorization": f"Bearer {tok}"} if tok else {}), **({"Content-Type": ctype} if ctype else {})}
    try:
        r = urllib.request.urlopen(urllib.request.Request(A + path, method=method, headers=h, data=body), timeout=90)
        return r.status, r.read(), r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        return e.code, e.read(), None


def upload(variant, name, data, mime, tok):
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: {mime}\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    s, d, _ = raw(f"/brand/logo/{variant}", tok, "POST", body, f"multipart/form-data; boundary={b}")
    try:
        return s, json.loads(d)
    except ValueError:
        return s, {"raw": d[:200]}


def png(w, h=200):
    buf = io.BytesIO()
    Image.new("RGBA", (w, h), (200, 166, 106, 255)).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "estimator")}


@pytest.fixture(scope="module", autouse=True)
def restore_brand():
    before = db.brand.find_one({"id": "brand"}, {"_id": 0})
    yield
    db.brand.delete_one({"id": "brand"})
    if before:
        db.brand.insert_one(before)


# --- RBAC ---
def test_rbac(tok):
    for r in ("consultant", "estimator"):
        assert call("GET", "/brand", token=tok[r])[0] == 403
        assert call("PATCH", "/brand", {"tagline": "x"}, tok[r])[0] == 403
        assert upload("light", "a.png", png(600), "image/png", tok[r])[0] == 403
        assert call("DELETE", "/brand/logo/light", token=tok[r])[0] == 403
    assert call("GET", "/brand")[0] == 401


# --- public brand shape ---
def test_public_brand_shape():
    s, p = call("GET", "/public/brand")
    assert s == 200
    assert set(p.keys()) == {"studio_name", "tagline", "website", "logo", "vv_logo", "mark"}  # REL3: LIVE2 added the VV logo flag + mark
    assert set(p["logo"].keys()) == {"light", "dark"}
    for v in ("light", "dark"):
        assert p["logo"][v]["url"] == f"/api/public/brand/logo/{v}"
    assert raw("/public/brand/logo/purple")[0] == 404


# --- validation ---
def test_gstin_and_studio_name_validation(tok):
    s, e = call("PATCH", "/brand", {"gstin": "123"}, tok["owner"])
    assert s == 400 and e["error"]["message"] == "Enter a valid 15-character GSTIN"
    s, e = call("PATCH", "/brand", {"studio_name": "   "}, tok["owner"])
    assert s == 400, f"blank studio name accepted: {s}"
    s, b = call("PATCH", "/brand", {"gstin": "27ABCDE1234F1Z5", "signatory_name": "TEST Sig"}, tok["owner"])
    assert s == 200 and b["gstin"] == "27ABCDE1234F1Z5"
    assert call("GET", "/brand", token=tok["owner"])[1]["signatory_name"] == "TEST Sig"


def test_logo_png_edges(tok):
    O = tok["owner"]
    s, e = upload("light", "x.png", png(511), "image/png", O)
    assert s == 400 and e["error"]["message"] == BAD
    s, b = upload("light", "x.png", png(512), "image/png", O)
    assert s == 200 and b["logo"]["light"]["uploaded"] is True
    s, d, ct = raw("/public/brand/logo/light")
    assert ct == "image/png" and Image.open(io.BytesIO(d)).width == 512
    # PNG disguised with .svg name
    s, e = upload("light", "x.svg", png(600), "image/svg+xml", O)
    assert s == 400 and e["error"]["message"] == BAD
    s, e = upload("dark", "x.svg", b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>', "image/svg+xml", O)
    assert s == 400 and e["error"]["message"] == BAD
    call("DELETE", "/brand/logo/light", token=O)
    assert raw("/public/brand/logo/light")[2].startswith("image/svg")


def test_bad_variant_upload_and_delete(tok):
    assert upload("purple", "x.png", png(600), "image/png", tok["owner"])[0] == 404
    s, _ = call("DELETE", "/brand/logo/purple", token=tok["owner"])
    d = db.brand.find_one({"id": "brand"}, {"_id": 0}) or {}
    assert s == 404 and "logo_purple" not in d, f"DELETE purple -> {s}, doc keys {list(d)}"


# --- SVG dark logo used on v2 cover ---
def test_v2_with_uploaded_dark_svg_and_v1_integrity(tok):
    O, C = tok["owner"], tok["consultant"]
    s, b = upload("dark", "logo.svg", SVG, "image/svg+xml", O)
    assert s == 200 and b["logo"]["dark"]["uploaded"]
    s, d, ct = raw("/public/brand/logo/dark")
    assert ct.startswith("image/svg") and b"TESTLOGO" in d
    f = fixture(C, "TEST P8 I16 Sharma family", "93" + SFX + "816")
    try:
        c1 = call("POST", f"/families/{f['id']}/confirm", token=C)[1]
        assert c1["template_version"] == "v2"
        s, pdf, ct = raw(f"/families/{f['id']}/selections/{c1['ref']}/pdf", C)
        assert s == 200 and ct == "application/pdf" and hashlib.sha256(pdf).hexdigest() == c1["pdf_hash"]
        doc = pymupdf.open("pdf", pdf)
        cov = doc[0].get_text()
        assert "TESTLOGO" in cov, "uploaded dark SVG logo not on cover"
        txt = "\n".join(p.get_text() for p in doc).lower()
        for bad in ("budget", "staff", "supplier", "cost price"):
            assert bad not in txt, bad
        # logo swap -> existing frozen PDF unchanged
        call("DELETE", "/brand/logo/dark", token=O)
        assert raw(f"/families/{f['id']}/selections/{c1['ref']}/pdf", C)[1] == pdf
        rv = call("GET", f"/families/{f['id']}/review", token=C)[1]
        assert [v["template_version"] for v in rv["versions"]] == ["v2"]
    finally:
        db.projects.delete_one({"id": f["id"]})
    from storage import get_object
    n = 0
    for p in db.projects.find({}, {"_id": 0}):
        for v in walk(p):
            if v.get("template_version", "v1") == "v1":
                assert hashlib.sha256(get_object(v["pdf_path"])[0]).hexdigest() == v["pdf_hash"]
                n += 1
    print("v1 verified", n)


def walk(x):
    if isinstance(x, dict):
        if "pdf_hash" in x and "snapshot" in x:
            yield x
        for v in x.values():
            yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)
