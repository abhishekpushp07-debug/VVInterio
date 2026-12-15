import pytest
from fm1_helpers import C1102, OWNER_FAM, OWNER_LAYOUT, OWNER_TOUR, P101, SITE  # noqa: F401


def test_404_listed_broken(owner, suffix):
    r = owner.post("/fm1/tours", json={"url": f"https://httpbin.org/status/404?t=tscheck-{suffix}", "title": f"tscheck-404-{suffix}"})
    assert r.status_code == 200, r.text
    t = r.json()
    try:
        if t["health"].get("status") in (502, 503, 0):
            pytest.skip(f"httpbin down {t['health']}")
        assert t["health"]["ok"] is False
        assert any(x["id"] == t["id"] for x in owner.get("/fm1/broken").json()["broken"])
    finally:
        owner.patch(f"/fm1/tours/{t['id']}", json={"archived": True})

def test_blocked_site_message(owner, suffix):
    r = owner.post("/fm1/tours", json={"url": f"https://github.com/?t=tscheck-{suffix}", "title": f"tscheck-gh-{suffix}"})
    assert r.status_code == 200, r.text
    t = r.json(); owner.patch(f"/fm1/tours/{t['id']}", json={"archived": True})
    assert t["embed"]["ok"] is False and "open full screen" in t["embed"]["message"]
