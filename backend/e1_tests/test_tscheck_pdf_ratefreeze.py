from conftest import BASE
import httpx, io, copy

U = {"shape": "u", "walls": {"a": 10, "b": 8, "c": 8}, "loft": True, "tall_units": 1, "city": "pune"}

def test_pdf_contents():
    e = httpx.post(f"{BASE}/public/estimates", json={"flow": "kitchen", "inputs": U}, timeout=60).json()
    pdf = httpx.get(f"{BASE}/public/estimates/{e['token']}/pdf", timeout=60)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    import pymupdf
    d = pymupdf.open(stream=pdf.content, filetype="pdf")
    w, h = d[0].rect.width, d[0].rect.height
    assert abs(w - 595) < 3 and abs(h - 842) < 3
    t = " ".join(p.get_text() for p in d)
    for s in ["Minimal", "Modern", "Luxe", "Not included", e["ref"], "not a quotation"]:
        assert s.lower() in t.lower(), s

def test_rate_publish_does_not_change_saved(estimator, owner):
    cur = owner.get("/rates").json()
    s = httpx.post(f"{BASE}/public/estimates", json={"flow": "kitchen", "inputs": U}, timeout=60).json()
    old = [c["total"] for c in s["result"]["levels"]]
    bump = copy.deepcopy(cur["data"]); bump["kitchen"]["shutter"]["modern"]["high"] += 20000
    p = estimator.put("/rates", json={"data": bump, "note": "tscheck bump", "expected_version": cur["version"]})
    try:
        assert p.status_code == 200, p.text
        g = httpx.get(f"{BASE}/public/estimates/{s['token']}").json()
        assert [c["total"] for c in g["result"]["levels"]] == old
    finally:
        new = owner.get("/rates").json()
        rv = owner.put("/rates", json={"data": cur["data"], "note": "tscheck revert"})
        assert rv.status_code == 200, rv.text
    assert owner.get("/rates").json()["data"]["kitchen"]["shutter"] == cur["data"]["kitchen"]["shutter"]
