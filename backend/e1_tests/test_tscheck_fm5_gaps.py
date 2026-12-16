# FM5 gap coverage: robots, timeline wording, role rights.
import json
import httpx
from conftest import BASE, client_for

FID = "1741ed7d2279"


def test_robots_disallows_share():
    r = httpx.get("http://localhost:3000/robots.txt", timeout=30)
    assert r.status_code == 200 and "Disallow: /s/" in r.text


def test_note_timeline_and_rights():
    o = client_for("owner@vvinterio.test")
    assert o.post(f"/families/{FID}/notes", json={"text": ""}).status_code in (400, 422)
    r = o.post(f"/families/{FID}/notes", json={"text": "tscheck-gaps note"})
    assert r.status_code == 200
    s = o.post(f"/families/{FID}/shares", json={}).json()
    try:
        assert httpx.post(f"{BASE}/families/{FID}/shares/{s['id']}/revoke", timeout=30).status_code == 401
    finally:
        assert o.post(f"/families/{FID}/shares/{s['id']}/revoke").status_code == 200
    for em in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(em)
        assert c.get(f"/cus2/families/{FID}/money").status_code in (401, 403, 404), em
