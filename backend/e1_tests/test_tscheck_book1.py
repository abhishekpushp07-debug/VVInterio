# BOOK1 "Your beautiful home as imagined": structure + flat order + empty rooms, no prices (JSON, PDF text, TV, share), A4 landscape print-quality PDF,
# frozen Selection PDF bytes identical, TV mirror of the open spread, share link book + media allow-list, roles
import hashlib
import json
import re
import uuid

import fitz
import httpx
import pytest
from conftest import BASE, client_for
from p7_helpers import p7_family

PRICE = re.compile(r"₹|\bprice|\bGST\b|\bMRP\b|\brate\b|\bamount\b|\bRs\.?\s*\d|\blakh", re.I)


@pytest.fixture(scope="module")
def F(owner):
    return p7_family(owner, f"tscheck-book1 {uuid.uuid4().hex[:5]}")


@pytest.fixture(scope="module")
def B(owner, F):
    r = owner.get(f"/book/families/{F['id']}")
    assert r.status_code == 200, r.text
    return r.json()


def test_structure_flat_order_and_empty_rooms(owner, F, B):
    kinds = [p["kind"] for p in B["pages"]]
    assert kinds[:2] == ["cover", "home"] and kinds[-3:] == ["palette", "loved", "closing"]
    assert B["pages"][0]["title"] == "Your beautiful home as imagined" and B["pages"][0]["title_hi"]
    flat = owner.get(f"/families/{F['id']}").json()
    rooms = [p["title"] for p in B["pages"] if p["kind"] == "room"]
    assert rooms == [p["name"] for p in B["pages"][1]["rooms"]] and len(rooms) >= 8
    empty = [p for p in B["pages"] if p["kind"] == "room" and p["empty"]]
    assert all(p["note"] == "We'll design this room together next" for p in empty)
    full = [p for p in B["pages"] if p["kind"] == "room" and not p["empty"]]
    assert full and all(p["design"] or p["hearts"] for p in full)
    assert all(p["n"] == i + 1 for i, p in enumerate(B["pages"])) and B["total"] == len(B["pages"])
    assert "′" in B["pages"][1]["rooms"][0]["size"] and flat


def test_no_prices_in_book_json(B):
    assert not PRICE.findall(json.dumps(B, ensure_ascii=False))


def test_pdf_a4_landscape_print_quality_no_prices(owner, F, B):
    r = owner.get(f"/book/families/{F['id']}/pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    doc = fitz.open(stream=r.content, filetype="pdf")
    assert doc.page_count == B["total"]
    for pg in doc:
        assert round(pg.rect.width) == 842 and round(pg.rect.height) == 595
        assert not PRICE.findall(pg.get_text())
    room = next(i for i, p in enumerate(B["pages"]) if p["kind"] == "room" and p["design"])
    widths = [doc.extract_image(x[0])["width"] for x in doc[room].get_images()]
    assert widths and max(widths) > 640  # the original variant, never the 640 px card
    assert "Your beautiful home as imagined" in " ".join(doc[0].get_text().split())


def test_frozen_selection_pdf_bytes_identical(owner, F):
    c = owner.post(f"/families/{F['id']}/confirm", json={})
    assert c.status_code == 200, c.text
    ref, h = c.json()["ref"], c.json()["pdf_hash"]
    before = owner.get(f"/families/{F['id']}/selections/{ref}/pdf").content
    owner.get(f"/book/families/{F['id']}/pdf")
    after = owner.get(f"/families/{F['id']}/selections/{ref}/pdf").content
    assert before == after and hashlib.sha256(after).hexdigest() == h


def test_tv_mirrors_open_spread(owner, F, B):
    sid = owner.post(f"/families/{F['id']}/present", json={}).json()["id"]
    code = owner.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    room = next(p for p in B["pages"] if p["kind"] == "room" and p["design"])
    owner.patch(f"/present/{sid}", json={"chapter": "review", "focus": {"book_page": room["n"]}})
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    assert st["book"]["n"] == room["n"] and st["book"]["title"] == room["title"] and st["book"]["total"] == B["total"]
    assert not PRICE.findall(json.dumps(st["book"], ensure_ascii=False))
    assert httpx.get(f"{BASE}/public/tv/media/{room['design']}/large", params={"token": tok}).status_code == 200
    owner.patch(f"/present/{sid}", json={"focus": {"book_page": None}})
    assert "book" not in httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()


def test_share_link_book_read_only(owner, F, B):
    s = owner.post(f"/families/{F['id']}/shares", json={}).json()
    t = s["token"]
    old = httpx.get(f"{BASE}/public/share/{t}").json()
    assert {"designs", "hearts", "family", "expires_at"} <= set(old)
    bk = httpx.get(f"{BASE}/public/share/{t}/book", timeout=60)
    assert bk.status_code == 200 and bk.json()["total"] == B["total"]
    assert not PRICE.findall(bk.text) and "consultant" not in bk.text.lower()
    aid = next(p["design"] for p in bk.json()["pages"] if p.get("design"))
    assert httpx.get(f"{BASE}/public/share/{t}/media/{aid}", params={"variant": "large"}).status_code == 200
    assert httpx.get(f"{BASE}/public/share/{t}/media/not-in-book", params={"variant": "large"}).status_code == 404
    owner.post(f"/families/{F['id']}/shares/{s['id']}/revoke")
    assert httpx.get(f"{BASE}/public/share/{t}/book").status_code == 410


def test_roles(F):
    assert httpx.get(f"{BASE}/book/families/{F['id']}").status_code == 401
    assert httpx.get(f"{BASE}/book/families/{F['id']}/pdf").status_code == 401
    assert client_for("consultant@vvinterio.test").get(f"/book/families/{F['id']}").status_code in (200, 403)
