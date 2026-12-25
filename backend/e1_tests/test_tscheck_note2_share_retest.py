import json
import time
import httpx

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"
FID = "799f08634b6c"
ITEM = "gap:19d0a57b2a68"  # tscheck conf2 picture heart on the test-only fixture


def test_share_book_has_no_notes_staff_book_keeps_them():
    mark = f"tscheck-n2share-{int(time.time())}"
    r = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    c = httpx.Client(base_url=B, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=90)
    pub = httpx.Client(base_url=B, timeout=90)
    sid_share = None
    try:
        s = c.put(f"/note2/{SID}/step", json={"step": "summary", "room": "whole", "points": [mark + " step"]})
        assert s.status_code == 200, s.text
        i = c.put(f"/note2/{SID}/item", json={"key": ITEM, "text": mark + " item", "title": "tscheck conf2 picture", "step": "heart", "room": "e38504f2f0"})
        assert i.status_code == 200, i.text
        cf = c.post(f"/card1/{SID}/confirm", json={"anyway": True})
        assert cf.status_code in (200, 201), cf.text
        sh = c.post(f"/families/{FID}/shares", json={"unit_id": "bbc054fa945c"})
        assert sh.status_code in (200, 201), sh.text
        sj = sh.json()
        sid_share = sj.get("id") or sj.get("share", {}).get("id")
        tok = sj.get("token") or sj.get("share", {}).get("token")
        bk = pub.get(f"/public/share/{tok}/book")
        assert bk.status_code == 200, bk.text[:300]
        b = bk.json()
        txt = json.dumps(b)
        assert mark not in txt, "share book leaks note text"
        assert '"note2"' not in txt
        assert not any(p.get("kind") == "notes" for p in b["pages"])
        assert [p["n"] for p in b["pages"]] == list(range(1, b["total"] + 1))
        pg = pub.get(f"/public/share/{tok}")
        assert pg.status_code == 200 and mark not in pg.text
        v = b["version"]
        staff = c.get(f"/card1/{SID}/versions/{v}")
        assert staff.status_code == 200, staff.text[:300]
        assert mark + " step" in staff.text and mark + " item" in staff.text, "staff version book lost notes"
    finally:
        if sid_share:
            c.post(f"/families/{FID}/shares/{sid_share}/revoke")
        c.put(f"/note2/{SID}/step", json={"step": "summary", "room": "whole", "points": []})
        c.put(f"/note2/{SID}/item", json={"key": ITEM, "text": "", "title": "tscheck conf2 picture", "step": "heart", "room": "e38504f2f0"})
