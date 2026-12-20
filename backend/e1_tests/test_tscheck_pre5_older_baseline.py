"""PRE5 JRN-1471 (BOOK2 carry-over): an older family is read-only for Heart / book / share — its own fixture family (BOOK1-style, 6 earlier hearts),
book + PDF page count before == after opening Customise, a share link and the book again. No stored baseline of a deleted family."""
import hashlib
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import book1, db, drop_book1  # noqa: E402

NAME = "tscheck PRE5OLD"


def h(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k != "date"}
    if isinstance(o, list):
        return [strip(x) for x in o]
    return o


@pytest.fixture(scope="module")
def fam():
    fid = book1(NAME)
    yield fid
    drop_book1(NAME)


def read(c, fid, u):
    book = c.get(f"/book/families/{fid}", params={"unit_id": u}).json()
    pdf = c.get(f"/book/families/{fid}/pdf", params={"unit_id": u}, timeout=120).content
    return book, len(re.findall(rb"/Type\s*/Page[^s]", pdf))


def test_older_family_matches_baseline(fam):
    c = client_for("owner@vvinterio.test")
    u = db.projects.find_one({"id": fam})["flats"][0]["unit_id"]
    sels = db.projects.find_one({"id": fam}, {"_id": 0, "sels": 1})
    book0, pages0 = read(c, fam, u)
    assert pages0 == book0["total"] >= 3
    s = c.post(f"/families/{fam}/present").json()
    assert c.get(f"/hrt1/{s['id']}/heart").status_code == 200
    c.get(f"/families/{fam}/selection", params={"unit_id": u})
    tok = c.post(f"/families/{fam}/shares", json={"unit_id": u}).json()["token"]
    assert c.get(f"/public/share/{tok}").status_code == 200
    book1_, pages1 = read(c, fam, u)
    assert h(strip(book1_)) == h(strip(book0)) and pages1 == pages0
    assert "selections" not in [p["kind"] for p in book1_["pages"]]
    assert db.projects.find_one({"id": fam}, {"_id": 0, "sels": 1}) == sels
