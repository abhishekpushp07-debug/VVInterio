"""VBL1 JRN-1888 regression: PDF in meeting stays OFF, board counts stable, meeting fixture still serves the vibe board (read-only)."""
import httpx
SERIAL = "meet3"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

API = "http://localhost:8001/api"


def _client():
    r = httpx.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    assert r.status_code == 200, r.text[:200]
    return httpx.Client(base_url=API, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=60)


def test_pdf_in_meeting_off_and_counts_stable():
    c = _client()
    s = c.get("/meet3/settings")
    assert s.status_code == 200 and s.json()["pdf_in_meeting"] is False, s.text[:200]
    b = c.get("/vb1/boards")
    assert b.status_code == 200
    d = b.json()
    assert d["looks_total"] == 504 and d["count"] == 159
    codes = [x["code"] for x in d["every"]]
    assert len(codes) == 504 == len(set(codes))
    assert all(x.get("thumb_url") or x.get("colours_only") for x in d["every"])
