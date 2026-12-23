"""LIVE3 (F-95, F-96): walkthrough logo bar + Home Jewels rows best-first / Show all, tablet + TV. 0 AI."""
import httpx

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"  # REL3 fixture meeting (tscheck/uitest family)
SRC = "/app/frontend/src"


def owner():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    return httpx.Client(base_url=B, headers={"Authorization": f"Bearer {t}"}, timeout=60)


def test_rows_best_first_and_no_empty_rows():
    c = owner()
    for room in ("whole", None):
        d = c.get(f"/hj3/{SID}/store", params={"room": room} if room else {}).json()
        by = {x["key"]: x for x in d["items"]}
        assert d["aisles"], room
        for a in d["aisles"]:
            assert a["keys"], a["key"]
            assert len(a["keys"]) == sum(1 for x in d["items"] if x["category"] == a["key"])  # Show all (N) = the category's count
            ks = [(by[k]["tier"], -by[k]["score"]) for k in a["keys"]]
            assert ks == sorted(ks), a["key"]  # reviewed / own first, then score


def test_tv_rows_and_show_all_mirror():
    c = owner()
    code = c.post(f"/present/{SID}/tv").json()["code"]
    tok = httpx.post(f"{B}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    before = c.get(f"/present/{SID}").json()
    try:
        c.patch(f"/present/{SID}", json={"chapter": "jewels", "focus": {"jewel_room": "whole"}})
        j = httpx.get(f"{B}/public/tv/state", params={"token": tok}, timeout=30).json()["jewels"]
        assert 1 <= len(j["rows"]) <= 2 and all(0 < len(r["cards"]) <= 9 and r["n"] >= len(r["cards"]) for r in j["rows"]) and not j["all"]
        c.patch(f"/present/{SID}", json={"focus": {"jewel_room": "whole", "jewel_aisle": "candles", "jewel_all": True}})
        j = httpx.get(f"{B}/public/tv/state", params={"token": tok}, timeout=30).json()["jewels"]
        assert j["all"] and j["aisle"] and j["n"] >= len(j["cards"]) > 0 and len(j["cards"]) <= 12 and [r["key"] for r in j["rows"]] == ["candles"]
        assert "₹" not in str(j)
    finally:
        c.patch(f"/present/{SID}", json={"chapter": before["chapter"], "focus": before.get("focus") or {}})
        c.post(f"/present/{SID}/tv/end")


def test_walkthrough_logo_bar_source():
    w = open(f"{SRC}/present2/Welcome.jsx").read()
    assert "p2-welcome-logo" not in w and "right-6 top-6" not in w  # REQ-2730: no top-right logo
    assert 'className="min-w-0 truncate whitespace-nowrap"' in w and "shrink-0" in w  # REQ-2733/2734: name beside the logo, one line, "…"
    assert "WALK_BELOW_BAR" in open(f"{SRC}/present2/HomeDetails.jsx").read() and "WalkBar" in open(f"{SRC}/pages/p5/Stage.jsx").read()  # Your home + TV
    assert 'slot="p2-welcome-names-slot"' in w and "createPortal(" in w  # iteration 165: "Not loading?" in the bar, not on the embed
    assert 'slot="p2-home-names-slot"' in open(f"{SRC}/present2/HomeDetails.jsx").read()
    tv = open(f"{SRC}/pages/p5/Tv.jsx").read()
    assert '!(s.walkthrough && ["welcome", "flat"].includes(s.chapter)' in tv  # TV corner mark off the walkthrough
    assert "window.history.scrollRestoration = \"manual\"" in open(f"{SRC}/present2/backstack.jsx").read()  # ‹ Back keeps the row scroll
    js = open(f"{SRC}/present2/JewelStore.jsx").read()
    assert "jewels-showall-" in js and "Show all (" in js and "jewels-cat-" in js and "jewels-grid-toggle" not in js
