"""PRES1: meetings, link flat, film links, inline edits, plans upload rules + privacy."""
import io
import httpx
from conftest import BASE

A102 = "8c9b45b32bb3"      # Green Meadows 3C flat (not C-1102) — read/link only
TOWER_AMALTAS = "13246dec9dae"
FILM = "e93182fb99b6"
def _png():
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (400, 300), "white").save(b, "PNG"); return b.getvalue()


PNG0 = b"\x89PNG\r\n\x1a\n" + bytes.fromhex("0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


def guest(owner, suffix, link=True):
    r = owner.post("/meetings/start", json={"place": "Home"})
    assert r.status_code == 200, r.text
    s = r.json()
    fid = s["family_id"]
    assert owner.patch(f"/families/{fid}", json={"name": f"tscheck-pres1-{suffix}"}).status_code == 200
    if link:
        r2 = owner.post(f"/present/{s['id']}/link-flat", json={"unit_id": A102})
        assert r2.status_code == 200, r2.text
        assert r2.json()["unit_id"] == A102
    return s, fid


def test_guest_start_and_link_flat(owner, suffix):
    s, fid = guest(owner, suffix)
    assert s["chapter"] == "welcome"
    f = owner.get(f"/families/{fid}").json()
    assert any(x["unit_id"] == A102 for x in f.get("flats", [])), f
    assert owner.post("/meetings/start", json={"place": "Moon"}).status_code == 400


def test_films_for_other_3c_flat_and_c1102(owner, suffix):
    _, fid = guest(owner, suffix)
    films = owner.get(f"/families/{fid}/your-flat", params={"unit_id": A102}).json()["films"]
    modern = [x for x in films if x["level"] == "modern"][0]
    assert modern["via"] == "flat type" and modern["film"]["id"] == "c86b67b77343", films
    # REL2: the C-1102 family this read was deleted; same rule on its own fixture — a single-flat link beats the flat-type link
    r = owner.post("/films/6904be7b3dcf/links", json={"kind": "flat", "target_id": A102, "level": "modern"})
    assert r.status_code == 200, r.text
    lid = [x for x in r.json()["links"] if x["kind"] == "flat" and x["target_id"] == A102 and x["level"] == "modern"][0]["id"]
    try:
        c = owner.get(f"/families/{fid}/your-flat", params={"unit_id": A102}).json()["films"]
        cm = [x for x in c if x["level"] == "modern"][0]
        assert cm["via"] == "flat" and cm["film"]["id"] == "6904be7b3dcf", c
    finally:
        assert owner.delete(f"/films/links/{lid}").status_code == 200


def test_film_link_plays_for_updates(owner):
    before = owner.get(f"/films/{FILM}/links").json()["plays_for"]
    r = owner.post(f"/films/{FILM}/links", json={"kind": "tower", "target_id": TOWER_AMALTAS, "level": "general"})
    assert r.status_code == 200, r.text
    lk = [x for x in r.json()["links"] if x["kind"] == "tower" and x["target_id"] == TOWER_AMALTAS][0]
    try:
        after = r.json()["plays_for"]
        assert after >= before
        p = owner.patch(f"/films/links/{lk['id']}", json={"level": "royal"})
        assert p.status_code == 200 and any(x["id"] == lk["id"] and x["level"] == "royal" for x in p.json()["links"])
        assert owner.post(f"/films/{FILM}/links", json={"kind": "tower", "target_id": TOWER_AMALTAS, "level": "bogus"}).status_code == 400
    finally:
        d = owner.delete(f"/films/links/{lk['id']}")
        assert d.status_code == 200 and d.json()["plays_for"] == before


def test_inline_edits_family_only(owner, suffix):
    _, fid = guest(owner, suffix)
    r = owner.patch(f"/families/{fid}/flats/{A102}", json={"bhk": "2.5 BHK", "carpet_sqft": 1234})
    assert r.status_code == 200, r.text
    fl = [x for x in owner.get(f"/families/{fid}").json()["flats"] if x["unit_id"] == A102][0]
    assert fl["overrides"]["bhk"] == "2.5 BHK" and fl["overrides"]["carpet_sqft"] == 1234
    assert owner.patch(f"/families/{fid}/flats/{A102}", json={"bhk": "lots"}).status_code == 400
    f = owner.get(f"/families/{fid}").json()
    assert f["name"].startswith(f"tscheck-pres1-{suffix}")


def test_plans_upload_rules_and_privacy(owner, suffix):
    _, fid = guest(owner, suffix)
    bad = owner.post("/plans", data={"kind": "2d", "family_id": fid, "unit_id": A102},
                     files={"file": ("x.docx", b"PK\x03\x04docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert bad.status_code == 400 and "JPG, PNG, WebP or PDF up to 25 MB" in bad.text
    big = owner.post("/plans", data={"kind": "2d", "family_id": fid, "unit_id": A102},
                     files={"file": ("big.png", _png() + b"\0" * (25 * 1024 * 1024 + 10), "image/png")})
    assert big.status_code == 400 and "up to 25 MB" in big.text
    ok = owner.post("/plans", data={"kind": "2d", "family_id": fid, "unit_id": A102}, files={"file": ("tscheck.png", _png(), "image/png")})
    assert ok.status_code == 200, ok.text
    pid = ok.json().get("id") or ok.json().get("plan", {}).get("id")
    yf = owner.get(f"/families/{fid}/your-flat", params={"unit_id": A102}).json()
    asset = yf["plans"]["plan2d"]["asset_id"]
    assert owner.get(f"/media/{asset}/large").status_code == 200
    anon = httpx.get(f"{BASE}/media/{asset}/large", timeout=30)
    assert anon.status_code in (401, 403), anon.status_code
    assert httpx.get(f"{BASE}/public/media/{asset}/large", timeout=30).status_code in (401, 403, 404)
    if pid:
        owner.delete(f"/plans/{pid}")


def test_no_plans_section_when_nothing_uploaded(owner, suffix):
    _, fid = guest(owner, suffix, link=False)
    yf = owner.get(f"/families/{fid}/your-flat").json()
    assert not yf.get("plans"), yf
