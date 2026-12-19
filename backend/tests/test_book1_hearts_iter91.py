# BOOK1 hearts fix (iter91) — book / PDF / share book / TV for a family WITH hearts sent as the exact UI payloads, against the PUBLIC URL
import os
import sys
import hashlib
import json
import re

import uuid

import fitz
import httpx
import pytest
from dotenv import dotenv_values

import io
import random

import numpy as np
from PIL import Image

GM_C1102 = "5c8e99951de3"  # Green Meadows C-1102 (from e1_tests/p7_helpers.py)


def mob():
    return "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def photo(seed, w=800, h=600):
    small = np.random.default_rng(seed).integers(0, 255, (6, 8, 3), dtype=np.uint8)
    b = io.BytesIO()
    Image.fromarray(small).resize((w, h), Image.BICUBIC).save(b, "JPEG", quality=90)
    return b.getvalue()


def p7_family(c, name):
    """Family on C-1102 with Balcony deferred and design minimal-1 chosen (mirror of e1_tests/p7_helpers.p7_family)."""
    r = c.post("/families", json={"name": name, "mobile": mob(), "unit_id": GM_C1102, "brief": "Warm wood, calm linen"})
    assert r.status_code == 200, r.text
    f = r.json()
    fid, rooms = f["id"], f["flats"][0]["rooms"]
    bal = next(x for x in rooms if x["area_type"] == "balcony")
    assert c.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": bal["room_id"], "scope": "deferred"}).status_code == 200
    v = c.get(f"/families/{fid}/indesign").json()["version"]
    assert c.patch(f"/families/{fid}/selection", json={"op": "choose", "style_id": "minimal-1", "version": v}).status_code == 200
    return {"id": fid}

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
PRICE = re.compile(r"₹|\bprices?\b|\bGST\b|\bMRP\b|\brate\b|\bamount\b|\bRs\.?\s*\d|\blakh|\bcost\b|\bINR\b", re.I)
SPEC_IDS, DEL_FIDS = [], []


def client(email="owner@vvinterio.test"):
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    return httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=180)


@pytest.fixture(scope="module")
def O():
    c = client()
    yield c
    for i in SPEC_IDS:  # shared flat C-1102: archive our Specific pictures
        print("archive spec", i, c.post(f"/spec/items/{i}/archive").status_code)
    for f in DEL_FIDS:
        print("delete family", f, c.post(f"/families/{f}/delete", json={}).status_code)


def heart(o, fid, value, off=False):
    h = o.get(f"/insp2/families/{fid}/hearts").json()
    body = {"unit_id": h["unit_id"], "version": h["version"], "op": "insp_heart", "value": json.dumps(value)}
    if off:
        body["note"] = "off"
    r = o.patch(f"/families/{fid}/selection", json=body)
    assert r.status_code == 200, r.text


def pool_value(x):  # PoolTab.heartPick exact payload (undefined keys dropped by JSON.stringify)
    v = {"kind": "specific", "id": x["id"]} if x.get("source") == "home" else {"kind": "picture", "id": x["key"]}
    if v["kind"] == "picture" and x["key"].startswith("pic:"):
        v["picture_id"] = x["id"]
    v.update(title=x["title"], asset_id=x["asset_id"])
    if not x["asset_id"]:
        v["img"] = x["large"]
    return v


def spec_upload(o, unit, cat_name, seed):
    cats = o.get("/tags", params={"group": "categories"}).json()["groups"][0]["tags"]
    cid = next(t["id"] for t in cats if t["name"] == cat_name)
    r = o.post(f"/spec/flat/{unit}/photos", data={"category_id": cid, "caption": f"tscheck iter91 {cat_name.lower()}"},
               files=[("files", (f"t{seed}.jpg", photo(seed, 1600, 1000), "image/jpeg"))])
    assert r.status_code == 200, r.text
    it = r.json()["items"][0]
    SPEC_IDS.append(it["id"])
    return it


@pytest.fixture(scope="module")
def F(O):
    """Family with a chosen design + 11 hearts: 6 pool pictures over 3 rooms, 2 roomless, 2 Specific, 1 WoA board."""
    f = p7_family(O, f"tscheck-iter91 hearts {uuid.uuid4().hex[:5]}")
    fid = f["id"]
    unit = O.get(f"/insp2/families/{fid}/hearts").json()["unit_id"]
    p0 = O.get(f"/pool/flats/{unit}", params={"per": 96, "view": "pictures"}).json()["items"]
    p1 = O.get(f"/pool/flats/{unit}", params={"per": 96, "page": 1, "view": "pictures"}).json()["items"]
    by_room = {}
    for x in p0:
        if x["kind"] == "picture" and x.get("room") and x.get("source") != "home":
            by_room.setdefault(x["room"], []).append(x)
    rooms = [r for r in by_room if len(by_room[r]) >= 2][:3]
    assert len(rooms) == 3, by_room.keys()
    picks = [x for r in rooms for x in by_room[r][:2]]
    loose = [x for x in p0 + p1 if x["kind"] == "picture" and not x.get("room")][:2]
    assert len(loose) == 2
    for x in picks + loose:
        heart(O, fid, pool_value(x))
    specs = []
    for name, seed in (("Sofa", 9191), ("Wardrobe", 9192)):  # INSP2 Specific payload
        it = spec_upload(O, unit, name, seed)
        heart(O, fid, {"kind": "specific", "id": it["id"], "title": f"tscheck iter91 {name.lower()}", "asset_id": it["asset_id"]})
        specs.append(it)
    b = O.get(f"/pool/flats/{unit}", params={"per": 24, "view": "boards"}).json()["items"][0]
    heart(O, fid, {"kind": "poster", "id": b["code"], "title": b["title"], "asset_id": b["asset_id"]})  # WoA poster: board code
    return {"id": fid, "unit": unit, "rooms": rooms, "picks": picks, "loose": loose, "specs": specs, "board": b}


@pytest.fixture(scope="module")
def B(O, F):
    r = O.get(f"/book/families/{F['id']}")
    assert r.status_code == 200, r.text
    return r.json()


def titles(p):
    return [h["title"] for h in p.get("hearts") or []]


def cap(t):
    t = (t or "").strip()
    return t[:1].upper() + t[1:]


# --- book JSON with hearts
def test_book_200_no_prices(B):
    assert B["total"] == len(B["pages"]) and not PRICE.findall(json.dumps(B, ensure_ascii=False))
    assert [p["kind"] for p in B["pages"]][-3:] == ["palette", "loved", "closing"]


def test_room_hearts_on_their_room_pages(B, F):
    rooms = {p["title"]: p for p in B["pages"] if p["kind"] == "room"}
    for x in F["picks"]:
        page = next((p for p in rooms.values() if cap(x["title"]) in titles(p)), None)
        assert page, f"pool heart {x['title']!r} (room {x['room']}) not on any room page"
        assert page["title"].lower().startswith(x["room"].lower()[:4]) or x["room"].lower() in page["title"].lower(), (x["room"], page["title"])


def test_specific_hearts_on_room_pages(B):
    on = [p["title"] for p in B["pages"] if p["kind"] == "room" for t in titles(p) if t.startswith("Tscheck iter91")]
    print("specific on", on)
    assert len(on) == 2


def test_roomless_hearts_on_loved(B, F):
    loved = next(p for p in B["pages"] if p["kind"] == "loved")
    for x in F["loose"]:
        assert cap(x["title"]) in titles(loved), (x["title"], titles(loved))
    assert loved["note"] is None


def test_board_heart_placement(B, F):
    b = F["board"]
    page = next((p for p in B["pages"] if b["title"] in titles(p)), None)
    assert page, "board heart missing"
    print("board", b["code"], b.get("room"), "->", page["title"], "design:", bool(page.get("design")))
    if page["kind"] == "room" and not page.get("design"):
        assert page["hearts"][0]["kind"] == "poster" and page["hearts"][0]["title"] == b["title"]


def test_every_heart_has_picture(B):
    assert all(h.get("asset_id") or h.get("img") for p in B["pages"] for h in p.get("hearts") or [])


# --- PDF
def test_pdf_every_page_renders(O, F, B):
    r = O.get(f"/book/families/{F['id']}/pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    doc = fitz.open(stream=r.content, filetype="pdf")
    assert doc.page_count == B["total"]
    for i, pg in enumerate(doc):
        assert (round(pg.rect.width), round(pg.rect.height)) == (842, 595)
        assert not PRICE.findall(pg.get_text()), (i, pg.get_text()[:200])
        p = B["pages"][i]
        if p["kind"] in ("room", "loved") and (p.get("design") or p.get("hearts")):
            assert pg.get_images(), f"page {i + 1} {p['title']} has no images"


# --- share book + media
def test_share_book_and_media(O, F, B):
    s = O.post(f"/families/{F['id']}/shares", json={}).json()
    t = s["token"]
    try:
        lst = httpx.get(f"{BASE}/public/share/{t}", timeout=60)
        assert lst.status_code == 200 and not PRICE.findall(lst.text)
        bk = httpx.get(f"{BASE}/public/share/{t}/book", timeout=90)
        assert bk.status_code == 200, bk.text
        assert bk.json()["total"] == B["total"] and not PRICE.findall(bk.text)
        for h in lst.json()["hearts"]:  # list view: every heart image resolves
            im = h.get("image") or {}
            if im.get("asset_id"):
                assert httpx.get(f"{BASE}/public/share/{t}/media/{im['asset_id']}", timeout=30).status_code == 200, h
            else:
                assert im.get("url"), f"list heart without picture {h}"
        for p in bk.json()["pages"]:
            for h in p.get("hearts") or []:
                if h.get("asset_id"):
                    assert httpx.get(f"{BASE}/public/share/{t}/media/{h['asset_id']}", params={"variant": "large"}, timeout=30).status_code == 200
        assert httpx.get(f"{BASE}/public/share/{t}/media/zzzz00000000", timeout=30).status_code == 404
    finally:
        O.post(f"/families/{F['id']}/shares/{s['id']}/revoke")
    assert httpx.get(f"{BASE}/public/share/{t}/book", timeout=30).status_code == 410


# --- TV mirror
def test_tv_book_page(O, F, B):
    sid = O.post(f"/families/{F['id']}/present", json={}).json()["id"]
    code = O.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    page = next(p for p in B["pages"] if p["kind"] == "room" and p["hearts"] and any(h.get("kind") == "picture" for h in p["hearts"]))
    assert O.patch(f"/present/{sid}", json={"chapter": "review", "focus": {"book_page": page["n"]}}).status_code == 200
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60)
    assert st.status_code == 200, st.text
    bk = st.json()["book"]
    assert bk["n"] == page["n"] and bk["title"] == page["title"] and not PRICE.findall(json.dumps(st.json(), ensure_ascii=False))
    loved = next(p for p in B["pages"] if p["kind"] == "loved")
    O.patch(f"/present/{sid}", json={"focus": {"book_page": loved["n"]}})
    st2 = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    assert st2["book"]["kind"] == "loved" if "kind" in st2["book"] else st2["book"]["n"] == loved["n"]


# --- unheart removes from the book
def test_unheart_drops_from_book(O, F):
    x = F["loose"][0]
    heart(O, F["id"], pool_value(x), off=True)
    b = O.get(f"/book/families/{F['id']}").json()
    assert cap(x["title"]) not in [t for p in b["pages"] for t in titles(p)]
    heart(O, F["id"], pool_value(x))


# --- frozen selection PDF bytes unchanged (hearts family)
def test_frozen_selection_pdf_identical(O, F):
    c = O.post(f"/families/{F['id']}/confirm", json={})
    assert c.status_code == 200, c.text
    ref, h = c.json()["ref"], c.json()["pdf_hash"]
    before = O.get(f"/families/{F['id']}/selections/{ref}/pdf").content
    O.get(f"/book/families/{F['id']}/pdf")
    after = O.get(f"/families/{F['id']}/selections/{ref}/pdf").content
    assert before == after and hashlib.sha256(after).hexdigest() == h


# --- family with NO chosen design: board heart on a room with no design shows the poster + 'You loved'
@pytest.fixture(scope="module")
def G(O):
    r = O.post("/families", json={"name": f"tscheck-iter91 nodesign {uuid.uuid4().hex[:5]}", "mobile": mob(), "unit_id": GM_C1102})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    DEL_FIDS.append(fid)
    unit = O.get(f"/insp2/families/{fid}/hearts").json()["unit_id"]
    b = next(x for x in O.get(f"/pool/flats/{unit}", params={"per": 24, "view": "boards"}).json()["items"] if x.get("room"))
    # INSP1 BoardGallery.heartBoard payload: id = render_id, title 'title · room'
    heart(O, fid, {"kind": "poster", "id": b["render_id"], "title": f"{b['title']} · {b['room']}", "asset_id": b["asset_id"]})
    return {"id": fid, "board": b}


def test_nodesign_family_board_poster(O, G):
    r = O.get(f"/book/families/{G['id']}")
    assert r.status_code == 200, r.text
    bk = r.json()
    t = f"{G['board']['title']} · {G['board']['room']}"
    page = next((p for p in bk["pages"] if t in titles(p)), None)
    assert page and page["kind"] == "room", f"board heart not on a room page: {page and page['title']}"
    assert not page["design"] and page["hearts"][0]["kind"] == "poster"
    pdf = O.get(f"/book/families/{G['id']}/pdf")
    assert pdf.status_code == 200
    doc = fitz.open(stream=pdf.content, filetype="pdf")
    txt = " ".join(doc[page["n"] - 1].get_text().split())
    assert "YOU LOVED" in txt and G["board"]["title"] in txt, txt[:300]
    assert doc[page["n"] - 1].get_images()


def test_family_without_hearts_still_works(O):
    r = O.post("/families", json={"name": f"tscheck-iter91 plain {uuid.uuid4().hex[:5]}", "mobile": mob(), "unit_id": GM_C1102})
    fid = r.json()["id"]
    DEL_FIDS.append(fid)
    b = O.get(f"/book/families/{fid}")
    assert b.status_code == 200, b.text
    loved = next(p for p in b.json()["pages"] if p["kind"] == "loved")
    assert loved["hearts"] == [] and loved["note"]
    assert O.get(f"/book/families/{fid}/pdf").status_code == 200


def test_signed_out_401(F):
    assert httpx.get(f"{BASE}/book/families/{F['id']}").status_code == 401
    assert httpx.get(f"{BASE}/book/families/{F['id']}/pdf").status_code == 401


def test_existing_hearts_family_166(O):
    # TST1: family 166 no longer exists; the rule (an older hearted family's book and share have no prices) runs on a fresh BOOK1 fixture family
    import ast
    import subprocess
    e1 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "e1_tests")
    fx = ast.literal_eval(subprocess.run([sys.executable, "book1_fixture.py"], cwd=e1, capture_output=True, text=True, timeout=240).stdout.strip().splitlines()[-1])
    r = O.get(f"/book/families/{fx['family_id']}")
    assert r.status_code == 200 and not PRICE.findall(r.text)
    b = httpx.get(f"{BASE}/public/share/{fx['share_token']}/book", timeout=90)
    assert b.status_code == 200 and not PRICE.findall(b.text)
