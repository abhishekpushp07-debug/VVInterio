"""APP2 JRN-1104/1106/1108/1116: hearts reach the book; share link + PDF; no rupee for designer/front desk."""
from app2_helpers import GM as FLAT, family, heart, jpg, resolved, tag, upload
from conftest import client_for


def test_hearts_in_book_share_pdf(owner):
    F = family(owner, "app2bk")
    w = tag(owner, "categories", "Wardrobe")
    sp = upload(owner, "flat", FLAT, [("tscheck-app2-h.jpg", jpg(), "image/jpeg")], category_id=w["id"], room_id=tag(owner, "rooms", "Master bedroom")["id"]).json()["items"][0]
    x = resolved(owner, FLAT)[sp["id"]]
    title = x.get("caption") or f"{x['category']} · {x['room']}"
    r = heart(owner, F["id"], {"kind": "specific", "id": sp["id"], "title": title, "asset_id": x.get("asset_id")})
    assert r.status_code == 200, r.text
    pool = owner.get(f"/pool/flats/{FLAT}", params={"family_id": F["id"], "view": "pictures", "per": 24}).json()["items"]
    p = next(i for i in pool if i.get("source") != "home")
    r = heart(owner, F["id"], {"kind": "picture", "id": p["key"], "picture_id": p["id"] if p["key"].startswith("pic:") else None, "title": p["title"], "asset_id": p.get("asset_id"), "img": None if p.get("asset_id") else p.get("large")})
    assert r.status_code == 200, r.text
    keys = owner.get(f"/insp2/families/{F['id']}/hearts", params={"unit_id": FLAT}).json()["keys"]
    assert len(keys) >= 2, keys
    B = owner.get(f"/book/families/{F['id']}", params={"unit_id": FLAT})
    assert B.status_code == 200, B.text
    titles = [h.get("title", "") for pg in B.json()["pages"] for h in (pg.get("hearts") or [])]
    assert any(t.startswith(title[:15]) for t in titles) and len(titles) >= 2, (titles, p["title"], p.get("key"))
    assert "₹" not in B.text
    s = owner.post(f"/families/{F['id']}/shares", json={"unit_id": FLAT})
    assert s.status_code == 200, s.text
    pdf = owner.get(f"/book/families/{F['id']}/pdf", params={"unit_id": FLAT})
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    for em in ("designer", "frontdesk"):
        c = client_for(f"{em}@vvinterio.test")
        b = c.get(f"/book/families/{F['id']}", params={"unit_id": FLAT})
        assert b.status_code == 200 and "₹" not in b.text, em
    sid = s.json().get("id")
    if sid:
        owner.post(f"/families/{F['id']}/shares/{sid}/revoke")
    owner.post(f"/spec/items/{sp['id']}/archive")
