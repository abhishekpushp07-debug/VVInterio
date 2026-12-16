"""Phase 10 — look films, rights page, public website (JRN-330..351). Seeded rows restored; films/revisions on a tscheck-owned project."""
import hashlib
import re
import time
import uuid
import httpx
import pytest
from conftest import client_for, BASE
from test_tscheck_p4b_masters import ROOMS

PUB = httpx.Client(base_url=BASE, timeout=60)
GM = "dcd379aacebe"
PRIVATE_KEYS = {"family", "families", "supplier", "cost", "margin", "sku", "selections", "selection", "draft_rev", "internal", "created_by", "phone_e164", "email"}


@pytest.fixture(scope="module")
def gm_shown(owner):
    before = next(p for p in owner.get("/site/projects").json()["projects"] if p["id"] == GM)["show_on_website"]
    assert owner.patch(f"/site/projects/{GM}", json={"show_on_website": True}).status_code == 200
    yield
    owner.patch(f"/site/projects/{GM}", json={"show_on_website": before})


@pytest.fixture(scope="module")
def test_look(designer, publisher):
    s = uuid.uuid4().hex[:6]
    sid = designer.post("/masters/projects", json={"name": f"tscheck-p10film-{s}", "city": "Pune"}).json()["id"]
    ft = designer.post(f"/societies/{sid}/flat-types", json={"code": "2A", "name": "tscheck 2A", "bhk": "2 BHK", "carpet_sqft": 800, "rooms": ROOMS}).json()
    designer.post(f"/flat-types/{ft['id']}/looks", json={})
    a = publisher.post(f"/societies/{sid}/looks/activate").json()
    return a["activated"][0]["package_id"]


def render_and_get(c, pid):
    c.post(f"/looks/{pid}/film/render")
    for _ in range(80):
        j = c.get(f"/looks/{pid}/film").json()["mp4"]
        if j["status"] in ("ready", "failed"):
            break
        time.sleep(3)
    assert j["status"] == "ready", j
    r = c.get(f"/looks/{pid}/film/mp4")
    assert r.status_code == 200 and r.headers["content-type"] == "video/mp4"
    return r


def test_film_manifest_mp4_cache_revision_studio(owner, designer, publisher, test_look):
    pid = test_look
    m = owner.get(f"/looks/{pid}/film").json()
    kinds = [s["kind"] for s in m["slides"]]
    assert kinds[0] == "title" and kinds[-1] == "end" and "palette" in kinds and "room" in kinds
    assert 20 <= m["total_s"] <= 45, m["total_s"]
    assert all("×" in s["caption"] for s in m["slides"] if s["kind"] == "room")
    assert "₹" not in str(m) and "price" not in str(m).lower()
    r1 = render_and_get(owner, pid)
    assert len(r1.content) <= 15 * 1024 * 1024
    h1 = hashlib.sha256(r1.content).hexdigest()
    assert hashlib.sha256(owner.get(f"/looks/{pid}/film/mp4").content).hexdigest() == h1
    # new revision of the test-only look
    pk = designer.post(f"/packages/{pid}/revisions", json={}).json()
    draft = next(x for x in pk["revisions"] if x["status"] == "draft")
    room = pk["revision"]["rooms"][0]["room_id"] if pk.get("revision") and pk["revision"].get("rooms") else "MBR01"
    ed = designer.patch(f"/package-revs/{draft['id']}/rooms/{room}", json={"rationale": "tscheck p10 revision"})
    assert ed.status_code == 200, ed.text
    act = publisher.post(f"/package-revs/{draft['id']}/activate", json={})
    assert act.status_code == 200, act.text
    assert owner.get(f"/looks/{pid}/film").json()["mp4"]["status"] != "ready"
    r2 = render_and_get(owner, pid)
    assert hashlib.sha256(r2.content).hexdigest() != h1
    # studio film
    f = owner.post("/films", json={"url": "https://youtu.be/jNQXAC9IVRw", "tags": {"category": "tscheck-p10"}})
    assert f.status_code == 200, f.text
    fid = f.json()["id"]
    try:
        sf = owner.patch(f"/looks/{pid}/studio-film", json={"film_id": fid})
        assert sf.status_code == 200, sf.text
        assert owner.get(f"/looks/{pid}/film").json()["studio_film"]
    finally:
        owner.patch(f"/looks/{pid}/studio-film", json={"film_id": None})
        owner.patch(f"/films/{fid}", json={"archived": True})


def test_rights_bulk_confirm_audit_restore(owner, consultant):
    assert consultant.get("/rights/images").status_code == 403
    assert consultant.post("/rights/bulk", json={"audience": "Public", "asset_ids": ["x"], "confirm_count": 1}).status_code == 403
    items = owner.get("/rights/images", params={"limit": 50}).json()["items"]
    ids = [x["asset_id"] for x in items if x["audience"] == "Private"][:3]
    assert len(ids) == 3
    assert PUB.get(f"/public/img/{ids[0]}/card").status_code == 404
    pv = owner.post("/rights/bulk", json={"audience": "Public", "asset_ids": ids, "preview": True}).json()
    assert pv["would_change"] == 3
    assert owner.post("/rights/bulk", json={"audience": "Public", "asset_ids": ids, "confirm_count": 2}).status_code == 409
    try:
        r = owner.post("/rights/bulk", json={"audience": "Public", "asset_ids": ids, "confirm_count": 3})
        assert r.status_code == 200 and r.json()["changed"] == 3, r.text
        aud = owner.get("/rights/audit", params={"limit": 50}).json()
        rows = aud.get("rows") or aud.get("items") or aud.get("audit") or aud
        assert sum(1 for x in rows if x.get("batch") == r.json()["batch"]) == 3
        assert PUB.get(f"/public/img/{ids[0]}/card").status_code == 200
    finally:
        owner.post("/rights/bulk", json={"audience": "Private", "asset_ids": ids, "confirm_count": 3})
    for _ in range(10):  # QA1 (c): another worker's test may hold one of its own uploads Public for a moment
        if owner.get("/rights/summary").json()["supplied_public"] == 0:
            break
        time.sleep(1)
    assert owner.get("/rights/summary").json()["supplied_public"] == 0
    assert PUB.get(f"/public/img/{ids[0]}/card").status_code == 404


def test_find_flat_not_found_prices(owner, gm_shown):
    assert "green-meadows" in [s["slug"] for s in PUB.get("/public/societies").json()["societies"]]
    shown = owner.get("/masters/projects").json()["projects"]
    ar = next(p for p in shown if p["name"] == "Aranya Heights")
    # stale after X1011: Aranya Heights is now on the website unless the owner hides it, so the public page follows that switch
    want = 200 if ar.get("show_on_website", True) else 404
    assert PUB.get("/public/societies/aranya-heights", timeout=180).status_code == want, ar.get("show_on_website")  # QA1 (c): 25 flat types × looks; 10–25 s while the other suite worker loads Mongo
    d = PUB.get("/public/flats/green-meadows/c/1102").json()
    assert d["flat_type"] == "3 BHK Type C" and d["carpet_sqft"] and all(r["size"] for r in d["rooms"])
    assert [l["label"] for l in d["levels"]] == ["Minimal", "Modern", "Luxe"] and all(l["looks"] for l in d["levels"])
    assert not any("price_from" in x for l in d["levels"] for x in l["looks"])
    pid = d["levels"][0]["looks"][0]["package_id"]
    assert PUB.get(f"/public/looks/{pid}/film").status_code == 200
    nf = PUB.get("/public/flat-lookup", params={"society": "green-meadows", "tower": "C", "number": "9999"})
    assert nf.status_code == 404 and "We couldn't find that flat" in nf.text and 1 <= len(nf.json()["error"]["fields"]) <= 3
    try:
        assert owner.patch("/site/settings", json={"public_prices": True}).status_code == 200
        d2 = PUB.get("/public/flats/green-meadows/c/1102").json()
        pf = [x.get("price_from") for l in d2["levels"] for x in l["looks"] if x.get("price_from")]
        assert pf and re.match(r"from ₹.+ · GST extra", pf[0]), pf[:1]
    finally:
        owner.patch("/site/settings", json={"public_prices": False})


def walk_keys(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            out.add(k); walk_keys(v, out)
    elif isinstance(o, list):
        for v in o:
            walk_keys(v, out)


def test_public_privacy_crawl(owner, gm_shown):
    payloads = [PUB.get("/public/site").json(), PUB.get("/public/societies").json(), PUB.get("/public/societies/green-meadows").json(),
                PUB.get("/public/flats/green-meadows/c/1102").json()]
    d = payloads[-1]
    payloads.append(PUB.get(f"/public/looks/{d['levels'][0]['looks'][0]['package_id']}/film").json())
    keys = set()
    for p in payloads:
        walk_keys(p, keys)
    assert not (keys & PRIVATE_KEYS), keys & PRIVATE_KEYS
    blob = str(payloads)
    assert "/api/media/" not in blob and "/api/assets/" not in blob
    ids = set(re.findall(r"/api/public/img/([\w-]+)/", blob)) | set(re.findall(r"'asset_id': '([\w-]+)'", blob))
    for aid in list(ids)[:25]:
        assert PUB.get(f"/public/img/{aid}/card").status_code == 200, aid


def test_enquiry_validation_inbox_honeypot_ratelimit(owner):
    time.sleep(61)  # fresh rate-limit window
    bad = PUB.post("/public/enquiry", json={"name": "tscheck p10", "phone": "12345"})
    assert bad.status_code == 400 and "Enter a 10-digit mobile number" in bad.text
    nm = f"tscheck-p10-{uuid.uuid4().hex[:6]}"
    ok = PUB.post("/public/enquiry", json={"name": nm, "phone": "9876543210", "society": "Green Meadows", "flat": "C-1102"})
    assert ok.status_code == 200 and ok.json()["message"] == "Thank you — we'll call you within 1 working day"
    e = owner.get(f"/enquiries/{ok.json()['id']}").json()
    e = e.get("enquiry", e)
    assert e["source"] == "website"
    hp = f"tscheck-p10hp-{uuid.uuid4().hex[:6]}"
    h = PUB.post("/public/enquiry", json={"name": hp, "phone": "9876543210", "website": "http://spam"})
    assert h.status_code == 200 and "id" not in h.json()
    codes = [PUB.post("/public/enquiry", json={"name": "tscheck-p10rl", "phone": "1"}).status_code for _ in range(9)]
    assert 429 in codes, codes
    assert e.get("society") == "Green Meadows" and e.get("flat") == "C-1102", f"staff enquiry detail lacks society/flat: {e}"


def test_seo_content_counts_health(owner, consultant):
    sm = PUB.get("/public/sitemap.xml")
    assert sm.status_code == 200 and "<urlset" in sm.text
    rb = PUB.get("/public/robots.txt").text
    assert "Disallow: /studio" in rb and "Sitemap:" in rb
    og = PUB.get("/public/og", params={"path": "/"}).text
    assert 'property="og:title"' in og and 'og:image' in og
    assert PUB.get("/public/health").status_code == 200
    br = PUB.get("/public/site").json()["brand"]
    digits = "".join(ch for ch in (br.get("phone") or "") if ch.isdigit())  # stale: the studio phone was set after P10 — WhatsApp follows it
    assert br["whatsapp"] == (f"https://wa.me/{digits if len(digits) > 10 else '91' + digits}" if len(digits) >= 10 else None), br
    c = owner.get("/site/content").json()
    body = {k: c[k] for k in ("headline", "subheadline", "process", "branches", "testimonials", "privacy", "terms")}
    new = f"tscheck headline {uuid.uuid4().hex[:5]}"
    try:
        assert owner.put("/site/content", json={**body, "headline": {**body["headline"], "en": new}}).status_code == 200
        assert PUB.get("/public/site").json()["content"]["headline"] == new
        assert consultant.put("/site/content", json=body).status_code == 403
    finally:
        owner.put("/site/content", json=body)
    pv = PUB.post("/public/pageview", json={"path": "/tscheck-p10"})
    assert pv.status_code == 200 and "set-cookie" not in pv.headers
    assert any(t["path"] == "/tscheck-p10" for t in owner.get("/site/pageviews").json()["top"]) or owner.get("/site/pageviews").json()["days"]
    assert consultant.get("/site/pageviews").status_code == 403
