"""GAL2 Owner's production case: Confirm on a VV flat whose model has unchosen Master bedroom categories."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402


def test_confirm_with_three_missing_categories_then_anyway():
    from gal2_borrow import borrow, give_back
    o = client_for("owner@vvinterio.test")
    b = borrow(o, "cats")
    try:
        mid = b["Olive"]["model"]
        sp = o.get(f"/vv/models/{mid}/products").json()["spaces"]
        ms = next(s for s in sp if s["name"] == "Master bedroom")
        assert o.post(f"/vv/models/{mid}/spaces/{ms['id']}/categories", json={"names": ["Side table", "Dresser", "Study table"]}).status_code == 200
        sid = o.post(f"/vv/customers/{b['Olive']['customer']}/present", json={"unit_id": b["Olive"]["unit"]}).json()["id"]
        rooms = [s["id"] for s in o.get(f"/card1/{sid}/heart-rooms").json()["spaces"]]
        n = 0
        for tab in ("designs", "inspiration", "vibe"):
            for i, card in enumerate((o.get(f"/card1/{sid}/cards/{tab}").json().get("cards") or [])[:4]):
                body = {k: card.get(k) for k in ("key", "kind", "title", "asset_id", "img") if card.get(k) is not None}
                r = o.post(f"/card1/{sid}/heart", json={**body, "rooms": rooms[: 1 + i % len(rooms)]})
                n += r.status_code == 200
        assert n > 0
        r = o.post(f"/card1/{sid}/confirm", json={"anyway": False})
        assert r.status_code == 409, r.text
        e = r.json()["error"]
        assert e["message"].startswith("3") and e.get("reference"), e
        assert len(e["fields"]) == 3
        r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
        assert r.status_code == 200, r.text[:300]
        assert "Something went wrong" not in r.text
    finally:
        give_back(b)
