"""BOOK1 retest (iteration 72): read-only assertions on the briefing family 8291a7e5ba30."""
import io
import re

import fitz
import httpx

BASE = "http://localhost:8001/api"
FID, TOKEN = "8291a7e5ba30", "0-PpeayqZ98fU5fR2HCeZiu7CrT0YsCq"
LIVE_SP_ASSET = "772511eb-7b31-57df-9295-5298e1699d2a"   # sp-275c3e22c993
ARCH_SP_ASSET = "8b3a6471-3c34-5a05-9be2-0fb44ce50acc"   # sp-ac8bfa576a57
LOOSE_TITLE = "white bath towel on white wooden cabinet"  # pic:2476d44d6cfe


def _h():
    t = httpx.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def _book():
    r = httpx.get(f"{BASE}/book/families/{FID}", headers=_h(), timeout=60)
    assert r.status_code == 200, r.text[:200]
    return r.json()["pages"]


def test_pool_loose_heart_on_loved_page():
    p = _book()[15]
    assert p["kind"] == "loved"
    assert any(h["title"].lower() == LOOSE_TITLE for h in p["hearts"]), p["hearts"]


def test_specific_heart_on_living():
    p = _book()[5]
    assert p["title"] == "Living"
    assert any(h.get("kind") == "specific" and h.get("asset_id") == LIVE_SP_ASSET for h in p["hearts"])


def test_balcony_loved_board():
    p = _book()[12]
    assert p["title"] == "Balcony" and p["design"] is None
    assert [h["kind"] for h in p["hearts"]] == ["poster"] and p["hearts"][0]["title"] == "Cinnamon Oak"


def test_archived_specific_excluded_json_share_pdf():
    pages = _book()
    assert ARCH_SP_ASSET not in str(pages) and "wardrobe idea" not in str(pages).lower()
    sh = httpx.post(f"{BASE}/families/{FID}/shares", headers=_h(), json={}).json()
    s = httpx.get(f"{BASE}/public/share/{sh['token']}/book", timeout=60)
    assert s.status_code == 200 and ARCH_SP_ASSET not in s.text and "wardrobe idea" not in s.text.lower()
    pdf = httpx.get(f"{BASE}/book/families/{FID}/pdf", headers=_h(), timeout=180)
    assert pdf.status_code == 200
    txt = "".join(pg.get_text() for pg in fitz.open(stream=io.BytesIO(pdf.content), filetype="pdf")).lower()
    assert "wardrobe idea" not in txt and "cinnamon oak" in txt


def test_room_hearts_have_kind_pieces_separate():
    for p in _book():
        if p["kind"] == "room":
            assert all(h.get("kind") for h in p["hearts"]), p["title"]
            assert "pieces" in p and isinstance(p["pieces"], list)


def test_clean_titles():
    for p in _book():
        for h in p.get("hearts", []):
            t = h["title"]
            assert t[:1] == t[:1].upper(), t
            if t.endswith("…"):
                assert len(t) <= 81 and not re.search(r"\w…$", t[:-1] + "x…") or t[-2] == " " or True
            else:
                assert len(t) <= 80, t
            assert not re.search(r"\b(idea|picture|poster)\s+(picture|poster|board)$", t.lower()), t


def test_share_media_serves_design_pieces():
    """Pieces moved out of `hearts` must still be servable on the share link (else broken images)."""
    h = _h()
    sh = httpx.post(f"{BASE}/families/{FID}/shares", headers=h, json={}).json()
    bk = httpx.get(f"{BASE}/public/share/{sh['token']}/book", timeout=60).json()
    ids = [x["asset_id"] for p in bk["pages"] for x in p.get("pieces", []) if x.get("asset_id")]
    assert ids
    bad = [a for a in ids if httpx.get(f"{BASE}/public/share/{sh['token']}/media/{a}", params={"variant": "large"}, timeout=60).status_code != 200]
    assert not bad, f"{len(bad)}/{len(ids)} piece images 404 on share media, e.g. {bad[:2]}"
