"""PDFX (REQ-3000..3006): the book build is self-contained (bundled fonts, no system font paths), the New → classic → plain-summary chain always
gives a PDF (0 chosen too), each failed stage has a Ref in the Error log, Book health is Owner-only, Create PDF works end to end and keeps
older copies. 0 paid AI. Uses the CONF3 fixture (memory/product/conf3/fixture.json)."""
import glob
import json
import os
import re
import subprocess
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/conf3/fixture.json"))
FA = FX["families"]["A"]["family"]
BOOK = ["book1_pdf.py", "design3_pdf.py", "bookplain.py", "bookfonts.py", "design3.py", "book1.py", "meet3.py"]


@pytest.fixture(scope="module")
def prod():
    a0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "pdfx_prodlike.py")], capture_output=True, text=True, timeout=240)
    line = next((x for x in r.stdout.splitlines() if x.startswith("PDFX_JSON ")), None)
    assert line, r.stderr[-1500:]
    yield json.loads(line[10:])
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


def test_no_system_font_paths_anywhere_in_the_backend():
    sysdir = "/" + "/".join(("usr", "share"))
    hits = [p for p in glob.glob("/app/backend/**/*.py", recursive=True) if sysdir in open(p, encoding="utf-8", errors="replace").read()]
    assert hits == []
    for f in BOOK:
        assert os.path.exists(f"/app/backend/{f}")
    for f in ("FreeSerif.ttf", "FreeSerifItalic.ttf", "DejaVuSans.ttf", "Manrope_wght_400.ttf", "Cormorant_Garamond_wght_500.ttf"):
        assert subprocess.run(["git", "ls-files", "--error-unmatch", f"backend/fonts/{f}"], cwd="/app", capture_output=True).returncode == 0, f


def test_prod_like_books_for_both_shapes(prod):
    assert all(not s["fallback"] for s in prod["fonts"].values())  # every font from backend/fonts, none from the pod
    assert prod["hearts"]["design"] == "new" and prod["hearts"]["pdf"] and prod["hearts"]["failed"] == []
    assert prod["vv_zero"]["pdf"] and prod["vv_zero"]["failed"] == []  # REQ-3004
    assert prod["older_zero"]["pdf"] and prod["older_zero"]["design"] == "classic"


def test_fallback_chain_and_error_log(prod):
    nf, bf = prod["new_fails"], prod["both_fail"]
    assert nf["design"] == "classic" and nf["pdf"] and [f["stage"] for f in nf["failed"]] == ["new design book"]
    assert bf["design"] == "summary" and bf["pdf"] and [f["stage"] for f in bf["failed"]] == ["new design book", "classic book"]
    o = client_for("owner@vvinterio.test")
    for f in nf["failed"] + bf["failed"]:
        e = o.get("/errlog", params={"q": f["ref"]}).json()["errors"]
        assert len(e) == 1 and e[0]["type"] == "RuntimeError" and "forced for the test" in e[0]["trace"]
        db.error_log.delete_one({"ref": f["ref"]})


def test_plain_summary_has_no_prices():
    sys.path.insert(0, "/app/backend")
    import bookplain
    v = {"n": 3, "at": "2026-12-28", "notes2": [{"label": "Heart", "rooms": [{"name": "Living", "points": ["Sofa under ₹45,000 please", "budget 2 lakh"]}]}],
         "snapshot": {"spaces": [{"name": "Living", "size": "12′ × 10′", "looks": [], "pattern": {"state": "default", "title": None},
                                  "categories": [{"name": "SOFA", "items": [{"state": "picked", "title": "Linen sofa"}]}], "extras": []}], "whole": []}}
    data = bookplain.render(v, "Test family", "1101")
    assert data[:4] == b"%PDF"
    assert bookplain.clean("Sofa under ₹45,000 please") == "Sofa under (amount discussed) please" and "lakh" not in bookplain.clean("budget 2 lakh")


def test_book_health_owner_only():
    o = client_for("owner@vvinterio.test")
    h = o.get("/meet3/health").json()
    assert h["ok"] and [c["name"] for c in h["checks"]] == ["Fonts", "PDF engine", "Storage", "Test book", "Home design sample"]  # HOME H3 adds the Home line
    assert client_for("designer@vvinterio.test").get("/meet3/health").status_code == 403
    assert client_for("consultant@vvinterio.test").get("/meet3/health").status_code == 403


def test_create_pdf_end_to_end_keeps_older_copies():
    o = client_for("owner@vvinterio.test")
    v = db.pre5_versions.find_one({"family_id": FA}, sort=[("n", -1)])
    before = list(v.get("pdfs") or [])
    r = o.post(f"/meet3/families/{FA}/versions/{v['id']}/pdf")
    assert r.status_code in (200, 202), r.text
    for _ in range(90):
        vv = db.pre5_versions.find_one({"id": v["id"]})
        if len(vv.get("pdfs") or []) > len(before):
            break
        time.sleep(1)
    assert len(vv["pdfs"]) == len(before) + 1 and vv["pdfs"][:len(before)] == before  # REQ-3006
    rec = vv["pdfs"][-1]
    assert rec["design"] == "new" and "failed_stages" not in rec
    d = o.get(f"/meet3/families/{FA}/versions/{v['id']}/pdf/{rec['rev']}")
    assert d.status_code == 200 and d.content[:4] == b"%PDF" and len(d.content) > 10000
