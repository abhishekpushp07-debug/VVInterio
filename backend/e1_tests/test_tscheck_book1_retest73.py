"""Retest 73: fixture share token book images, privacy, content, survival."""
import json, re, httpx
import pytest

BASE = "http://localhost:8001/api"
TOK = BALCONY = None  # a live tscheck family's share (book1_fixture.make)


@pytest.fixture(scope="module", autouse=True)
def _live_family():
    global TOK, BALCONY
    from book1_fixture import make
    d = make()
    TOK, BALCONY = d["share_token"], d["balcony_title"]
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"


def _book():
    r = httpx.get(f"{BASE}/public/share/{TOK}/book", timeout=60)
    assert r.status_code == 200, (r.status_code, r.text[:200])
    return r.json()


def test_all_book_images_200():
    s = json.dumps(_book())
    ids = sorted(set(re.findall(UUID, s)))
    assert ids
    bad = [(a, c) for a in ids
           if (c := httpx.get(f"{BASE}/public/share/{TOK}/media/{a}", params={"variant": "large"}, timeout=60).status_code) != 200]
    assert not bad, f"{len(bad)}/{len(ids)} bad: {bad[:3]}"


def test_privacy_foreign_asset_404_and_no_prices():
    s = json.dumps(_book(), ensure_ascii=False)
    assert "₹" not in s and '"price' not in s.lower()
    r = httpx.get(f"{BASE}/public/share/{TOK}/media/00000000-0000-0000-0000-000000000000", timeout=30)
    assert r.status_code == 404
    r = httpx.get(f"{BASE}/public/share/{TOK}/media/sp-15a160fea365x", timeout=30)
    assert r.status_code == 404


def test_hearts_fixture_content():
    pages = _book()["pages"]
    by = {p["title"]: p for p in pages}
    liv = by["Living"]["hearts"]
    assert any(h.get("kind") == "specific" and h["title"] == "Tscheck book1 sofa idea" and h.get("asset_id") for h in liv), liv
    loved = [p for p in pages if p["kind"] == "loved"][0]
    assert any(h["title"].lower() == "white bath towel on white wooden cabinet" for h in loved["hearts"])
    bal = by["Balcony"]["hearts"]
    assert [h["kind"] for h in bal] == ["poster"] and bal[0]["title"] == BALCONY
    assert "wardrobe idea" not in json.dumps(pages).lower()
    for p in pages:
        if p["kind"] == "room":
            assert all(h.get("kind") for h in p["hearts"]) and isinstance(p.get("pieces"), list)
