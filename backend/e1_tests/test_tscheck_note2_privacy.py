import httpx

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"
FID = "799f08634b6c"
MARK = "tscheck-n2priv"


def test_tv_share_microsite_never_show_notes():
    r = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    c = httpx.Client(base_url=B, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=60)
    pub = httpx.Client(base_url=B, timeout=60)
    assert c.put(f"/note2/{SID}/step", json={"step": "summary", "room": "whole", "points": [MARK + " secret"]}).status_code == 200
    try:
        # paired TV: every chapter
        code = c.post(f"/present/{SID}/tv").json()["code"]
        cl = pub.post("/public/tv/claim", json={"code": code})
        assert cl.status_code == 200, cl.text
        tok = cl.json()["token"]
        for ch in ["flat", "indesign", "inspiration", "jewels", "customise", "review"]:
            assert c.patch(f"/present/{SID}", json={"chapter": ch}).status_code == 200
            st = pub.get(f"/public/tv/state", params={"token": tok})
            assert st.status_code == 200, st.text
            assert MARK not in st.text and "tscheck-n2" not in st.text, (ch, st.text[:300])
        # family share link
        sh = c.post(f"/families/{FID}/shares", json={})
        assert sh.status_code in (200, 201), sh.text
        sj = sh.json()
        stok = sj.get("token") or sj.get("share", {}).get("token")
        pg = pub.get(f"/public/share/{stok}")
        bk = pub.get(f"/public/share/{stok}/book")
        if sj.get("id"):
            c.post(f"/families/{FID}/shares/{sj['id']}/revoke")
        assert pg.status_code == 200, pg.text
        leaked = [p.get("title") for p in bk.json().get("pages", []) if "tscheck-n2" in str(p)]
        # microsite
        ms = c.post(f"/families/{FID}/microsite", json={})
        assert ms.status_code in (200, 201), ms.text
        mtok = ms.json()["microsite"]["token"]
        mp = pub.get(f"/public/microsite/{mtok}")
        assert mp.status_code == 200, mp.text
        assert "tscheck-n2" not in mp.text
        assert "tscheck-n2" not in pg.text
        assert not leaked, f"REQ-2802: share-link book shows notes pages: {leaked}"
    finally:
        c.put(f"/note2/{SID}/step", json={"step": "summary", "room": "whole", "points": []})
