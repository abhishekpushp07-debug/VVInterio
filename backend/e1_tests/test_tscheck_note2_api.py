import httpx

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"
PW = "VVstudio#2026"


def tok(email):
    r = httpx.post(f"{B}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_step_note_roundtrip_validation_and_estimator():
    o = tok("owner@vvinterio.test")
    g = httpx.get(f"{B}/note2/{SID}", headers=o, timeout=30)
    assert g.status_code == 200, g.text
    pts = ["tscheck-n2api point"]
    r = httpx.put(f"{B}/note2/{SID}/step", headers=o, json={"step": "colours", "room": "whole", "points": pts}, timeout=30)
    assert r.status_code == 200, r.text
    assert "tscheck-n2api point" in httpx.get(f"{B}/note2/{SID}", headers=o, timeout=30).text
    # validation
    r = httpx.put(f"{B}/note2/{SID}/step", headers=o, json={"step": "colours", "room": "whole", "points": ["x" * 501]}, timeout=30)
    assert r.status_code == 422, r.text
    r = httpx.put(f"{B}/note2/{SID}/step", headers=o, json={"step": "nosuch", "room": "whole", "points": ["a"]}, timeout=30)
    assert r.status_code == 404, r.text
    # estimator read-only
    e = tok("estimator@vvinterio.test")
    ge = httpx.get(f"{B}/note2/{SID}", headers=e, timeout=30)
    assert ge.status_code == 200 and ge.json().get("can_edit") is False, ge.text
    pe = httpx.put(f"{B}/note2/{SID}/step", headers=e, json={"step": "colours", "room": "whole", "points": ["hack"]}, timeout=30)
    assert pe.status_code == 403, pe.text
    # cleanup (empty -> removed)
    r = httpx.put(f"{B}/note2/{SID}/step", headers=o, json={"step": "colours", "room": "whole", "points": []}, timeout=30)
    assert r.status_code == 200
    assert "tscheck-n2api point" not in httpx.get(f"{B}/note2/{SID}", headers=o, timeout=30).text
