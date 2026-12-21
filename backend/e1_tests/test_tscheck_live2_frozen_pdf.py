"""LIVE2 JRN-1948: an older frozen PDF (a Sent agreement from before LIVE2) is not rebuilt with the logo. Read-only."""
import hashlib
import os
import sys

import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def test_old_frozen_pdf_unchanged():
    o = client_for("owner@vvinterio.test")
    a = db.agreements.find_one({"status": "Sent", "sent_at": {"$lt": "2026-12-21"}}, {"_id": 0, "id": 1}, sort=[("sent_at", 1)])
    assert a, "no older Sent agreement"
    url = f"/cus2/agreements/{a['id']}/pdf"
    r1, r2 = o.get(url), o.get(url)
    assert r1.status_code == 200 and r2.status_code == 200, (url, r1.status_code, r1.text[:200])
    h1, h2 = hashlib.sha256(r1.content).hexdigest(), hashlib.sha256(r2.content).hexdigest()
    imgs = [(i[2], i[3]) for p in fitz.open(stream=r1.content, filetype="pdf") for i in p.get_images(full=True)]
    print("GET", url, r1.status_code, h1[:16], "images", imgs)
    assert h1 == h2
    assert (512, 512) not in imgs and (1599, 1066) not in imgs  # frozen bytes predate the logo
