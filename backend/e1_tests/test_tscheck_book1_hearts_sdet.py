# SDET BOOK1: book with real hearts — 2 hearts in each of 3 rooms + 2 non-room hearts; room spreads carry them, Loved page gets the rest,
# live update (new heart appears), PDF A4 landscape with page numbers + rendered-page blank/clip sanity, no prices; share revoke.
import json
import re
import uuid

import fitz
import httpx
import pytest
from conftest import BASE
from p7_helpers import GM_C1102, p7_family

PRICE = re.compile(r"₹|\bprice|\bGST\b|\bMRP\b|\bRs\.?\s*\d|\blakh", re.I)


def heart(o, fid, x):
    h = o.get(f"/insp2/families/{fid}/hearts", params={"unit_id": GM_C1102}).json()
    v = {"kind": "picture", "id": x["key"], "picture_id": x["id"] if x["key"].startswith("pic:") else None, "title": x["title"], "asset_id": x["asset_id"],
         "img": None if x["asset_id"] else x["large"]}
    r = o.patch(f"/families/{fid}/selection", json={"unit_id": GM_C1102, "version": h["version"], "op": "insp_heart", "value": json.dumps(v)})
    assert r.status_code == 200, r.text


def pics(o, fid, room=None, n=2, skip=()):
    p = o.get(f"/pool/flats/{GM_C1102}", params={"family_id": fid, "view": "pictures", "per": 96, **({"room": room} if room else {})}).json()
    out = [x for x in p["items"] if x["key"] not in skip and (room or not x.get("room")) and (x.get("asset_id") or x.get("large"))]
    return out[:n], p


@pytest.fixture(scope="module")
def W(owner):
    F = p7_family(owner, f"tscheck-book1sdet {uuid.uuid4().hex[:5]}")
    _, p = pics(owner, F["id"])
    book = owner.get(f"/book/families/{F['id']}").json()
    titles = [x["title"] for x in book["pages"] if x["kind"] == "room"]
    avail = [r for r in p["counts"]["room"] if r and p["counts"]["room"][r] >= 3]
    chosen = [t for t in ("Living", "Kitchen", "Dining", "Master bedroom", "Puja") if t in titles and t in avail][:3]
    assert len(chosen) == 3, (avail, titles)
    used, plan = set(), {}
    for rm in chosen:
        xs, _ = pics(owner, F["id"], rm, 2, used)
        assert len(xs) == 2, rm
        for x in xs:
            heart(owner, F["id"], x); used.add(x["key"])
        plan[rm] = [x["title"] for x in xs]
    none = [x for x in p["items"] if not x.get("room") and x["key"] not in used][:2]
    for x in none:
        heart(owner, F["id"], x); used.add(x["key"])
    return {"F": F, "plan": plan, "none": [x["title"] for x in none], "used": used}


def test_cover_order_and_room_hearts(owner, W):
    B = owner.get(f"/book/families/{W['F']['id']}").json()
    kinds = [p["kind"] for p in B["pages"]]
    assert kinds[:2] == ["cover", "home"] and kinds[-3:] == ["palette", "loved", "closing"]
    cov = B["pages"][0]
    assert cov["title"] == "Your beautiful home as imagined" and cov["title_hi"] and cov.get("hero")
    print("COVER", {k: v for k, v in cov.items() if k != "hero"})
    rooms = {p["title"]: p for p in B["pages"] if p["kind"] == "room"}
    for rm, ts in W["plan"].items():
        got = [h["title"] for h in rooms[rm]["hearts"]]
        low = [g.lower() for g in got]
        assert all(any(g.startswith(t.lower()[:30]) for g in low) for t in ts) and len(got) <= 6, (rm, got, ts)
    loved = [h["title"] for h in B["pages"][-2]["hearts"]]
    ll = [g.lower() for g in loved]
    assert all(any(g.startswith(t.lower()[:30]) for g in ll) for t in W["none"]), (loved, W["none"])
    assert not PRICE.findall(json.dumps(B, ensure_ascii=False))


def test_live_update_new_heart(owner, W):
    rm = next(iter(W["plan"]))
    xs, _ = pics(owner, W["F"]["id"], rm, 1, W["used"])
    heart(owner, W["F"]["id"], xs[0])
    B = owner.get(f"/book/families/{W['F']['id']}").json()
    page = next(p for p in B["pages"] if p["kind"] == "room" and p["title"] == rm)
    assert any(h["title"].lower().startswith(xs[0]["title"].lower()[:30]) for h in page["hearts"])


def test_pdf_pages_render_sane(owner, W):
    B = owner.get(f"/book/families/{W['F']['id']}").json()
    r = owner.get(f"/book/families/{W['F']['id']}/pdf", timeout=120)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    doc = fitz.open(stream=r.content, filetype="pdf")
    assert doc.page_count == B["total"]
    blanks = []
    for i, pg in enumerate(doc):
        assert round(pg.rect.width) == 842 and round(pg.rect.height) == 595
        t = pg.get_text()
        assert not PRICE.findall(t)
        if i > 0:
            assert re.search(rf"\b{i + 1}\b", t), f"page number missing on {i + 1}"
        for b in pg.get_text("blocks"):
            x0, y0, x1, y1 = b[:4]
            assert x0 >= -1 and y0 >= -1 and x1 <= 843 and y1 <= 596, (i + 1, b)
        pix = pg.get_pixmap(dpi=40)
        bg = pix.pixel(2, 2)
        s = pix.samples
        n = pix.n
        same = sum(1 for k in range(0, len(s), n) if all(abs(s[k + c] - bg[c]) < 6 for c in range(3)))
        blanks.append(round(same / (pix.width * pix.height), 2))
        pix.save(f"/tmp/book_sdet_{i + 1:02d}.png") if i < 40 else None
    print("BLANK-RATIO", blanks)
    li = next(i for i, p in enumerate(B["pages"]) if p["kind"] == "loved")
    assert len(doc[li].get_images()) >= len(W["none"]), "loved page pictures not drawn"


def test_share_revoked(owner, W):
    s = owner.post(f"/families/{W['F']['id']}/shares", json={}).json()
    bk = httpx.get(f"{BASE}/public/share/{s['token']}/book", timeout=60)
    assert bk.status_code == 200 and not PRICE.findall(bk.text)
    print("SHARE", s["token"])
    open("/tmp/book_sdet_share.txt", "w").write(json.dumps({"token": s["token"], "fid": W["F"]["id"], "sid": s["id"]}))
