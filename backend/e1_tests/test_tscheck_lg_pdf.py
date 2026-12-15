"""LG: Selection PDF still generates (%PDF) and carries no price text (JRN-506)."""
import re
import time
import pymupdf as fitz
import httpx

API = "http://localhost:8001/api"


def _login():
    r = httpx.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_tscheck_lg_selection_pdf_no_prices():
    H = _login()
    sfx = str(int(time.time()))[-6:]
    with httpx.Client(headers=H, timeout=120) as c:
        fam = c.post(f"{API}/families", json={"name": f"tscheck-lgpdf-{sfx}", "mobile": f"90{sfx}33", "unit_id": "5c8e99951de3"}).json()
        fid = fam.get("id") or fam["family"]["id"]
        cz = c.get(f"{API}/families/{fid}/customise").json()
        r = c.patch(f"{API}/families/{fid}/selection", json={"version": cz["version"], "op": "choose", "style_id": "minimal-1"})
        assert r.status_code == 200, r.text[:200]
        conf = c.post(f"{API}/families/{fid}/confirm", json={})
        assert conf.status_code in (200, 201), conf.text[:300]
        body = conf.json()
        ref = body.get("ref") or body.get("selection", {}).get("ref") or body.get("version_ref")
        assert ref, str(body)[:300]
        pdf = c.get(f"{API}/families/{fid}/selections/{ref}/pdf")
        assert pdf.status_code == 200
        assert pdf.content[:4] == b"%PDF"
        text = "".join(p.get_text() for p in fitz.open(stream=pdf.content, filetype="pdf"))
        assert "₹" not in text and not re.search(r"\bRs\.?\s?\d", text), "price text found in PDF"
