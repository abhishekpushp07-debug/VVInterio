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
from pdf1_helpers import photo
from spec1_helpers import cat, up
SERIAL = "meet3"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

PRICE = re.compile(r"₹|\bprice|\bGST\b|\bMRP\b|\brate\b|\bamount\b|\bRs\.?\s*\d|\blakh", re.I)


SENT = []


def heart(o, fid, value):
    SENT.append((value.get("title") or "").strip().lower())
    h = o.get(f"/insp2/families/{fid}/hearts").json()
    r = o.patch(f"/families/{fid}/selection", json={"unit_id": h["unit_id"], "version": h["version"], "op": "insp_heart", "value": json.dumps(value)})
    assert r.status_code == 200, r.text


@pytest.fixture(scope="module")
def F(owner):
    """A family WITH hearts, sent exactly as the UI sends them: 6 pool pictures over 3 rooms + 2 with no room (PoolTab), 2 Specific (INSP2), 1 WoA board (poster)."""
    f = p7_family(owner, f"tscheck-book1 {uuid.uuid4().hex[:5]}")
    spec_ids = []
    unit = owner.get(f"/insp2/families/{f['id']}/hearts").json()["unit_id"]
    pool = owner.get(f"/pool/flats/{unit}", params={"per": 96, "view": "pictures"}).json()["items"]
    by_room = {}
    for x in pool:
        if x["kind"] == "picture" and x.get("room"):
            by_room.setdefault(x["room"], []).append(x)
    rooms = [r for r in by_room if len(by_room[r]) >= 2][:3]
    by_room[rooms[0]] = by_room[rooms[0]][:1] + [x for x in pool if x.get("room") == rooms[0]][1:6]  # one room gets 6 hearts: 4 on the spread, the rest on "loved"
    assert len(rooms) == 3, by_room.keys()
    picks = by_room[rooms[0]][:6] + [x for r in rooms[1:] for x in by_room[r][:2]]
    loose = [x for x in owner.get(f"/pool/flats/{unit}", params={"per": 96, "page": 1, "view": "pictures"}).json()["items"] + pool if not x.get("room")][:2]
    assert len(loose) == 2
    for x in picks + loose:  # PoolTab.heartPick
        heart(owner, f["id"], {"kind": "picture", "id": x["key"], "picture_id": x["id"] if x["key"].startswith("pic:") else None, "title": x["title"], "asset_id": x["asset_id"], "img": None if x["asset_id"] else x["large"]})
    for name, n in (("Sofa", 1), ("Wardrobe", 2)):  # INSP2 SpecificTab heart on a SPEC1 item of this flat
        it = up(owner, "flat", unit, cat(owner, name)["id"], [(f"b{n}.jpg", photo(9100 + n, 1600, 1000), "image/jpeg")], caption=f"tscheck book1 {name.lower()}")["items"][0]
        spec_ids.append(it["id"])
        heart(owner, f["id"], {"kind": "specific", "id": it["id"], "title": f"tscheck book1 {name.lower()}", "asset_id": it["asset_id"]})
    b = owner.get(f"/pool/flats/{unit}", params={"per": 24, "view": "boards"}).json()["items"][0]  # WoA poster heart: id = board code
    heart(owner, f["id"], {"kind": "poster", "id": b["code"], "title": b["title"], "asset_id": b["asset_id"], "source": "Poster Studio", "room": b.get("room")})
    f.update(unit=unit, rooms=rooms, n_hearts=len(SENT))
    yield f
    for i in spec_ids:  # the test flat is shared: archive its tscheck Specific pictures (restorable)
        owner.post(f"/spec/items/{i}/archive")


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


@pytest.mark.usefixtures("pdf_in_meeting_on")
@pytest.mark.usefixtures("pdf_in_meeting_on")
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


def test_hearts_land_in_rooms_and_loved(F, B):
    pages = B["pages"]
    in_rooms = sum(len([h for h in p["hearts"] if h.get("title", "").lower().startswith("tscheck book1")]) for p in pages if p["kind"] == "room")
    assert in_rooms >= 1  # Specific pictures sit on their room spreads (a full room sends extras to "loved")
    loved = next(p for p in pages if p["kind"] == "loved")
    titles = [h["title"] for p in pages for h in p.get("hearts") or []]
    assert loved["hearts"] and loved["note"] is None
    shown = {t.lower() for t in titles}
    assert all(t in shown for t in SENT), [t for t in SENT if t not in shown]  # no heart is ever dropped
    assert all(h.get("asset_id") or h.get("img") for p in pages for h in p.get("hearts") or [])


def test_titles_sentence_case_only():
    import os
    import sys
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from book1 import clean_title
    assert clean_title("a living room with a painting on the wall") == "A living room with a painting on the wall"
    assert clean_title("a living room with a painting on the wall... Wall") == "A living room with a painting on the wall"
    assert clean_title("  sofa   in the  living room ") == "Sofa in the living room"
    long = clean_title("a " + "very " * 30 + "long title")
    assert len(long) <= 80 and long.endswith("…") and not long.endswith(" …")
    assert clean_title("Ends... Here") == "Ends... Here"  # only an echo of the last word is dropped


def test_room_hearts_are_only_real_hearts(B):
    for p in B["pages"]:
        if p["kind"] == "room":
            assert all(h.get("kind") for h in p["hearts"]), p["title"]
            assert all(not x.get("kind") and x.get("asset_id") for x in p["pieces"]), p["title"]
    assert any(p.get("pieces") for p in B["pages"] if p["kind"] == "room")
    raw = [p for p in B["pages"] for h in p.get("hearts") or [] if h["title"] and h["title"][0].islower()]
    assert not raw


def book_assets(bk):
    out = set()
    for p in bk["pages"]:
        out |= {x for x in (p.get("hero"), p.get("plan"), p.get("design")) if x}
        out |= {h["asset_id"] for h in (p.get("hearts") or []) + (p.get("pieces") or []) if h.get("asset_id")}
    return out


def test_every_share_book_image_loads_and_nothing_else(owner, F):
    s = owner.post(f"/families/{F['id']}/shares", json={}).json()
    bk = httpx.get(f"{BASE}/public/share/{s['token']}/book", timeout=60).json()
    ids = book_assets(bk)
    assert any(p.get("pieces") for p in bk["pages"]) and len(ids) > 10
    bad = [a for a in ids if httpx.get(f"{BASE}/public/share/{s['token']}/media/{a}", params={"variant": "large"}, timeout=60).status_code != 200]
    assert not bad, bad
    other = owner.get("/pool/flats/" + F["unit"], params={"per": 96, "page": 1, "view": "boards"}).json()["items"]
    stranger = next(x["asset_id"] for x in other if x.get("asset_id") and x["asset_id"] not in ids)
    assert httpx.get(f"{BASE}/public/share/{s['token']}/media/{stranger}", params={"variant": "large"}).status_code == 404


@pytest.mark.usefixtures("pdf_in_meeting_on")
@pytest.mark.usefixtures("pdf_in_meeting_on")
def test_every_tv_book_image_loads(owner, F, B):
    sid = owner.post(f"/families/{F['id']}/present", json={}).json()["id"]
    code = owner.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    bad = []
    for p in B["pages"]:
        owner.patch(f"/present/{sid}", json={"chapter": "review", "focus": {"book_page": p["n"]}})
        st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()["book"]
        for a in book_assets({"pages": [st]}):
            if httpx.get(f"{BASE}/public/tv/media/{a}/large", params={"token": tok}, timeout=60).status_code != 200:
                bad.append((p["n"], a))
    assert not bad, bad
