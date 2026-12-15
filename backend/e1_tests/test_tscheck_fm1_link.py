from fm1_helpers import C1102, OWNER_FAM, OWNER_LAYOUT, OWNER_TOUR, P101, SITE  # noqa: F401


def test_create_tour_and_panel_tick_untick(owner, suffix):
    r = owner.post("/fm1/tours", json={"url": SITE + f"?t=tscheck-fm1-{suffix}", "title": f"tscheck-fm1-{suffix}"})
    assert r.status_code == 200, r.text
    t = r.json(); tid = t["id"]
    try:
        assert t["provider"] == "chatgpt.site" and t["embed"]["message"] == "Plays inside VV"
        p = owner.get(f"/fm1/panel/flat_type/{OWNER_LAYOUT}").json()
        it = next(x for x in p["items"] if x["id"] == tid)
        base = it.get("plays_for")
        r = owner.post(f"/fm1/panel/flat_type/{OWNER_LAYOUT}/toggle", json={"media": "tour", "id": tid, "level": "minimal", "on": True})
        assert r.status_code == 200, r.text
        it = next(x for x in r.json()["items"] if x["id"] == tid)
        assert it["plays_for"] >= 1 and it["plays_for"] != base
    finally:
        owner.post(f"/fm1/panel/flat_type/{OWNER_LAYOUT}/toggle", json={"media": "tour", "id": tid, "level": "minimal", "on": False})
        owner.patch(f"/fm1/tours/{tid}", json={"archived": True})

def test_panel_denied_finance():
    from conftest import client_for
    assert client_for("finance.maker@vvinterio.test").get("/fm1/library").status_code == 403
