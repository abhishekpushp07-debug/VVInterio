"""EDIT1 QA extras: product where-used + force delete/restore, Designer allowed, Consultant 403, plan2d link removal + undo."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

MID = json.load(open("/app/memory/product/ind4/fixture.json"))["model"]


def test_product_delete_designer_and_consultant():
    d = client_for("designer@vvinterio.test")
    c = client_for("consultant@vvinterio.test")
    p = db.vv_items.find_one({"kind": "product", "owner_id": MID, "deleted_at": None}) or db.vv_items.find_one({"kind": "product", "deleted_at": None})
    assert p, "no product row"
    u = d.get(f"/vv/usage/product/{p['id']}")
    assert u.status_code == 200 and "lines" in u.json(), u.text
    if u.json().get("in_use"):
        assert d.delete(f"/vv/items/{p['id']}").status_code == 409
    assert c.delete(f"/vv/items/{p['id']}", params={"force": True}).status_code == 403
    r = d.delete(f"/vv/items/{p['id']}", params={"force": True})
    assert r.status_code == 200, r.text
    try:
        assert db.vv_items.find_one({"id": p["id"]})["deleted_at"]
    finally:
        assert d.post(f"/vv/items/{p['id']}/restore").status_code == 200
    assert db.vv_items.find_one({"id": p["id"]})["deleted_at"] is None


def test_plan2d_media_delete_and_undo():
    o = client_for("owner@vvinterio.test")
    before = o.get(f"/vv/models/{MID}").json()
    r = o.delete(f"/vv/models/{MID}/media/plan2d")
    assert r.status_code in (200, 404), r.text
    if r.status_code == 200 and r.json().get("undo_id"):
        assert o.post(f"/vv/changes/{r.json()['undo_id']}/undo").status_code == 200
    after = o.get(f"/vv/models/{MID}").json()
    for k in ("plan2d", "plan_2d", "plan2d_url"):
        assert before.get(k) == after.get(k)
    assert client_for("consultant@vvinterio.test").delete(f"/vv/models/{MID}/media/plan2d").status_code == 403
