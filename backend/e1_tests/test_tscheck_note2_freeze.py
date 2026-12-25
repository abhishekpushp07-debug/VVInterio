import time
import httpx

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"
FID = "799f08634b6c"


def test_confirm_freezes_note_and_edit_reenables():
    r = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    c = httpx.Client(base_url=B, headers=h, timeout=60)
    old, new = f"tscheck-n2freeze old {time.time()}", f"tscheck-n2freeze new {time.time()}"
    assert c.put(f"/note2/{SID}/step", json={"step": "colours", "room": "whole", "points": [old]}).status_code == 200
    v1 = c.post(f"/card1/{SID}/confirm", json={"anyway": True})
    assert v1.status_code == 200, v1.text
    n1 = v1.json()["version"]["n"]
    assert c.get(f"/card1/{SID}/hub").json()["version"]["changed"] is False
    assert c.put(f"/note2/{SID}/step", json={"step": "colours", "room": "whole", "points": [new]}).status_code == 200
    assert c.get(f"/card1/{SID}/hub").json()["version"]["changed"] is True
    v2 = c.post(f"/card1/{SID}/confirm", json={"anyway": True})
    n2 = v2.json()["version"]["n"]
    assert n2 == n1 + 1
    rows = c.get(f"/meet3/families/{FID}/confirmed").json()["rows"]
    txt = {r.get("n") or r.get("version"): str(r.get("notes2")) for r in rows if r.get("kind") == "meeting"}
    blob = str(rows)
    assert old in blob and new in blob, blob[:500]
    # profile live notes endpoint shows the current text
    live = c.get(f"/note2/families/{FID}")
    assert live.status_code == 200 and new in live.text
    print("versions", n1, n2, list(txt)[:5])
