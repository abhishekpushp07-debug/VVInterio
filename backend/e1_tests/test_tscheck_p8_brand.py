import io, httpx
from conftest import BASE

MSG = "Upload an SVG, or a PNG at least 512 px wide"
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="200" viewBox="0 0 600 200"><rect width="600" height="200" fill="#C9A24A"/><text x="20" y="120" font-size="80">TS</text></svg>'
KEYS = ["studio_name", "tagline", "address", "phone", "email", "gstin", "website", "signatory_name", "signatory_title"]


def img(fmt, w):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (w, 100), (10, 20, 30)).save(b, fmt); return b.getvalue()


def test_brand_kit_save_validate_roles_restore(owner, consultant):
    before = owner.get("/brand").json()
    orig = {k: before.get(k) or "" for k in KEYS}
    try:
        r = owner.patch("/brand", json={**orig, "phone": "tscheck-000"})
        assert r.status_code == 200, r.text
        assert owner.get("/brand").json()["phone"] == "tscheck-000"
        for name, data, mime in (("tscheck.png", img("PNG", 300), "image/png"), ("tscheck.jpg", img("JPEG", 900), "image/jpeg")):
            rr = owner.post("/brand/logo/light", files={"file": (name, data, mime)})
            assert rr.status_code == 400 and MSG in rr.text, rr.text
        assert consultant.get("/brand").status_code == 403
        assert consultant.patch("/brand", json=orig).status_code == 403
        assert consultant.post("/brand/logo/light", files={"file": ("x.svg", SVG, "image/svg+xml")}).status_code == 403
        ok = owner.post("/brand/logo/light", files={"file": ("tscheck.svg", SVG, "image/svg+xml")})
        assert ok.status_code == 200, ok.text
        pub = httpx.get(f"{BASE}/public/brand/logo/light")
        assert pub.status_code == 200 and b"TS" in pub.content
    finally:
        if not before["logo"]["light"]["uploaded"]:
            owner.delete("/brand/logo/light")
        owner.patch("/brand", json=orig)
    after = owner.get("/brand").json()
    assert {k: after.get(k) or "" for k in KEYS} == orig and after["logo"]["light"]["uploaded"] == before["logo"]["light"]["uploaded"]
    for v in ("light", "dark"):
        r = httpx.get(f"{BASE}/public/brand/logo/{v}")
        assert r.status_code == 200 and len(r.content) > 100


def test_estimate_pdf_carries_logo():
    import pymupdf
    r = httpx.post(f"{BASE}/public/estimates", json={"flow": "wardrobe", "inputs": {"width": 8}}, timeout=60)
    assert r.status_code == 200, r.text
    p = httpx.get(f"{BASE}/public/estimates/{r.json()['token']}/pdf", timeout=60)
    assert p.status_code == 200
    d = pymupdf.open("pdf", p.content)
    assert d[0].get_images(), "no logo image on estimate PDF page 1"
