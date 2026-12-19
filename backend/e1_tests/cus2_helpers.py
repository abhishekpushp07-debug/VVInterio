import random
import uuid

import pymupdf

NS = "tscheck-cus2"


def mobile():
    return str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def new_family(owner, tag="f"):
    r = owner.post("/families", json={"name": f"{NS}-{tag}-{uuid.uuid4().hex[:6]}", "mobile": mobile(), "consent": True})
    assert r.status_code == 200, r.text
    j = r.json()
    return j.get("id") or j["family"]["id"]


def pdf_text(b):
    doc = pymupdf.open(stream=b, filetype="pdf")
    return "\n".join(p.get_text() for p in doc)


PAY = {"date": "2026-12-15", "mode": "UPI", "reference": "UTR123", "received_by": "tscheck"}
