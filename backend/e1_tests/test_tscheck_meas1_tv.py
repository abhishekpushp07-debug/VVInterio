"""MEAS1: the TV "Your home" gets the VV model spaces (name + ft-in + m), like the tablet; present2.ftin matches the editor (15′ 6″). 0 AI."""
import re

import httpx
import present2

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"  # REL3 fixture meeting (tscheck/uitest family)
SIZE = re.compile(r"^\d+′( \d+″)? × \d+′( \d+″)? · \d+\.\d\d × \d+\.\d\d m$")


def test_ftin_matches_editor():
    assert present2.ftin(15.5 * 0.3048) == "15′ 6″"
    assert present2.ftin(14 * 0.3048) == "14′"
    assert present2.ftin(4.2) == "13′ 9″"


def test_tv_state_has_tablet_spaces():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    c = httpx.Client(base_url=B, headers={"Authorization": f"Bearer {t}"}, timeout=60)
    tablet = c.get(f"/present2/{SID}/home")
    assert tablet.status_code == 200, tablet.text
    code = c.post(f"/present/{SID}/tv").json()["code"]
    tok = httpx.post(f"{B}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    try:
        st = httpx.get(f"{B}/public/tv/state", params={"token": tok}, timeout=30).json()
        assert st["spaces"] == tablet.json()["spaces"] and st["spaces"], st.get("spaces")
        for x in st["spaces"]:
            assert set(x) == {"name", "size"} and (x["size"] is None or SIZE.match(x["size"])), x
        assert not re.search(r"₹|price|amount", str(st["spaces"]), re.I)
    finally:
        c.post(f"/present/{SID}/tv/end")
