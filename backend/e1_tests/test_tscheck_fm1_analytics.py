from fm1_helpers import C1102, OWNER_FAM, OWNER_LAYOUT, OWNER_TOUR, P101, SITE  # noqa: F401


def test_open_watch_counts(owner, suffix):
    t = owner.post("/fm1/tours", json={"url": SITE + f"?t=tscheck-an-{suffix}", "title": f"tscheck-an-{suffix}"}).json()
    try:
        assert owner.post(f"/fm1/media/tour/{t['id']}/open").status_code == 200
        assert owner.post(f"/fm1/media/tour/{t['id']}/watch", json={"seconds": 30}).status_code == 200
        row = next(x for x in owner.get("/fm1/analytics").json()["rows"] if x["id"] == t["id"])
        assert row["opens"] == 1 and round(row["minutes"], 1) == 0.5
    finally:
        owner.patch(f"/fm1/tours/{t['id']}", json={"archived": True})
