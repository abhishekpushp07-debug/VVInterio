"""INSP5: right-sized cached thumbnails, WoA aisles in a fixed room order with look-alikes merged, chips in aisle order."""
import io
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def _session(o):
    fids = db.projects.distinct("id", {"kind": "family", "project_scope": {"$exists": False}})
    sid = sorted(db.card1_selections.distinct("session_id", {"family_id": {"$in": fids}}))[0]
    return sid


def test_health_and_openapi():
    o = client_for("owner@vvinterio.test")
    assert o.get("/health").status_code == 200
    assert o.get("/openapi.json").status_code == 200


def test_sized_thumbnail_cached_once():
    o = client_for("owner@vvinterio.test")
    a = db.assets.find_one({"variants.large": {"$exists": True}, "mime": {"$regex": "^image/"}}, {"_id": 0, "id": 1})
    for w in (480, 960):
        r = o.get(f"/media/{a['id']}/card", params={"w": w})
        assert r.status_code == 200 and r.headers["content-type"].startswith("image/")
        assert Image.open(io.BytesIO(r.content)).width <= w
        assert db.assets.find_one({"id": a["id"]}, {f"variants.w{w}": 1})["variants"].get(f"w{w}"), "stored through the adapter once"
        assert o.get(f"/media/{a['id']}/card", params={"w": w}).content == r.content
    assert o.get(f"/media/{a['id']}/card", params={"w": 777}).status_code in (200, 422)


def test_woa_fixed_order_and_merged_aisles():
    o = client_for("owner@vvinterio.test")
    d = o.get(f"/card1/{_session(o)}/woa").json()
    ids = [g["id"] for g in d["groups"]]
    assert len(ids) == len(set(ids)), "one aisle per category"
    names = [g["name"].lower() for g in d["groups"]]
    sofa = next(i for i, n in enumerate(names) if "sofa" in n and "cushion" not in n)
    bed = next(i for i, n in enumerate(names) if n.startswith("bed"))
    assert sofa < bed, "living-room aisles come before bedroom aisles"
    assert sum("sofa" in n and "cushion" not in n for n in names) == 1, "sofa look-alikes merged"
    assert [c["id"] for c in d["categories"]][:5] == [i for i in ids if i in {c["id"] for c in d["categories"]}][:5], "chips follow the aisle order"
    keys = [c["key"] for g in d["groups"] for c in g["cards"]]
    assert len(keys) == len(set(keys))
