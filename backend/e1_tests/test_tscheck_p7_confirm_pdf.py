import hashlib, httpx, pymupdf, pytest
from p7_helpers import p7_family, op

def pdf(c, fid, ref):
    r = c.get(f"/families/{fid}/selections/{ref}/pdf"); assert r.status_code == 200; return r.content

def test_review_remarks_confirm_pdf_versions_share(consultant, owner, suffix):
    f = p7_family(consultant, f"tscheck-p7-conf-{suffix}")
    fid = f["id"]
    rv = consultant.get(f"/families/{fid}/review").json()
    for k in ("flat", "style", "rooms", "favourites", "remarks"):
        assert k in rv
    assert "price" not in rv  # PRES4: prices are out of the meeting (private Pricing page only)
    r8 = op(consultant, fid, op="remarks", note="\n".join(f"l{i}" for i in range(8)))
    assert r8.status_code == 400 and "Keep remarks to 7 lines" in r8.text
    assert op(consultant, fid, op="remarks", note="tscheck one\nरसोई में ज़्यादा स्टोरेज चाहिए").status_code == 200
    assert op(consultant, fid, op="note", style_id="minimal-1", note="TSCHECKSTAFFNOTE").status_code == 200
    c1 = consultant.post(f"/families/{fid}/confirm", json={})
    assert c1.status_code == 200, c1.text
    c1 = c1.json()
    assert c1["ref"].startswith("SEL-2026-") and c1["ref"].endswith("-v1") and c1["next_step"] == "Next step: book site measurement"
    fam = consultant.get(f"/families/{fid}").json()
    assert fam["status"] == "Confirmed" and any(c1["ref"] in x["text"] for x in fam["timeline"])
    hs = {hashlib.sha256(pdf(consultant, fid, c1["ref"])).hexdigest() for _ in range(3)}
    assert hs == {c1["pdf_hash"]}
    doc = pymupdf.open("pdf", pdf(consultant, fid, c1["ref"]))
    text = "".join(p.get_text() for p in doc)
    assert doc[0].rect.width == pytest.approx(595.28, abs=1)
    assert "GST extra" not in text and "₹" not in text and c1["ref"] in text and "रसोई" in text  # PRES4: price-free Selection PDF
    for bad in ("TSCHECKSTAFFNOTE", "supplier", "confidence", "budget", "rev_id"):
        assert bad.lower() not in text.lower(), bad
    assert consultant.get(f"/families/{fid}/selections/{c1['ref']}/pdf", headers={"Authorization": ""}).status_code in (401, 403) or httpx.get(f"http://localhost:8001/api/families/{fid}/selections/{c1['ref']}/pdf").status_code in (401, 403)
    assert op(consultant, fid, op="remarks", note="tscheck changed").status_code == 200
    c2 = consultant.post(f"/families/{fid}/confirm", json={}).json()
    assert c2["ref"].endswith("-v2")
    assert "Changes since the previous version" in "".join(p.get_text() for p in pymupdf.open("pdf", pdf(consultant, fid, c2["ref"])))
    assert hashlib.sha256(pdf(consultant, fid, c1["ref"])).hexdigest() == c1["pdf_hash"]
    sh = consultant.post(f"/families/{fid}/selections/{c1['ref']}/share").json()
    assert sh["url"].startswith("https://vv-interiors--7a7aqah4.preview.emergentagent.com"), sh["url"]
    print("SHARE:", sh["url"])
    pub = httpx.get("http://localhost:8001/api" + sh["url"].split("/api", 1)[1])
    assert pub.status_code == 200 and hashlib.sha256(pub.content).hexdigest() == c1["pdf_hash"]
    ob = owner.get("/outbox").json()
    assert sh["whatsapp_text"] in str(ob)
