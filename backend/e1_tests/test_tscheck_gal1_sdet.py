"""SDET independent GAL1 pass (JRN-1592..1599) on own tscheck fixture."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
import gal1_fake_site as fake  # noqa: E402

NAME = "tscheck SDET GAL1 api"
FAIL = "Couldn't read photos from this link — add photos manually"


@pytest.fixture(scope="module")
def site():
    for port in range(8780, 8800):
        try:
            srv, base = fake.serve(port)
            break
        except OSError:
            continue
    yield base
    srv.shutdown()


@pytest.fixture(scope="module")
def fx(site):
    from uitest_gal1_fixture import drop, make
    out = make(NAME, base=site, pre="67")
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def rooms(g):
    return {r["room"]: r.get("space") for r in g["rooms"]}


def test_jrn1592_import(fx, o):
    g = o.get(f"/vv/models/{fx['Olive']['model']}/gallery").json()
    assert len(g["items"]) == 9
    r = rooms(g)
    assert r["Ensuite"] in (None, "") and r["Common bath"] in (None, "")
    assert r["Living room"]


def test_jrn1593_map(fx, o):
    mid = fx["Olive"]["model"]
    g = o.get(f"/vv/models/{mid}/gallery").json()
    master = next(s["id"] for s in g["spaces"] if s["name"] == "Master bedroom")
    r = o.put(f"/vv/models/{mid}/gallery/map", json={"room": "Ensuite", "space_id": master})
    assert r.status_code == 200, r.text
    g = o.put(f"/vv/models/{mid}/gallery/map", json={"room": "Common bath", "skip": True}).json()
    ens = [i for i in g["items"] if i.get("src_room") == "Ensuite"]
    assert ens and all(i.get("space_id") == master for i in ens)


def test_jrn1594_broken(fx, o, site):
    mid = fx["Marine"]["model"]
    before = o.get(f"/vv/models/{mid}/gallery").json()["items"]
    r = o.post(f"/vv/models/{mid}/gallery/import", json={"url": f"{site}/broken/"})
    assert r.status_code >= 400 and FAIL in r.text, r.text
    assert o.get(f"/vv/models/{mid}/gallery").json()["items"] == before


def test_jrn1595_refresh_apply_undo(fx, o, site):
    mid = fx["Marine"]["model"]
    o.post(f"/vv/models/{mid}/gallery/import", json={"url": f"{site}/olive/"})
    ids = [i["id"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]]
    pv = o.post(f"/vv/models/{mid}/gallery/refresh", json={"url": f"{site}/olive-b/"}).json()
    assert len(pv["added"]) == 1 and len(pv["changed"]) == 1, pv
    r = o.post(f"/vv/models/{mid}/gallery/refresh/{pv['id']}/apply").json()
    assert len(o.get(f"/vv/models/{mid}/gallery").json()["items"]) == 10
    o.post(f"/vv/models/{mid}/gallery/undo", json={"undo_id": r["undo_id"]})
    assert [i["id"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]] == ids


def test_jrn1596_reorder_remove(fx, o):
    mid = fx["Olive"]["model"]
    ids = [i["id"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]]
    new = [ids[1], ids[0]] + ids[2:]
    assert [i["id"] for i in o.put(f"/vv/models/{mid}/gallery/order", json={"ids": new}).json()["items"]] == new
    r = o.delete(f"/vv/models/{mid}/gallery/photos/{new[-1]}")
    assert r.status_code == 200, r.text
    assert [i["id"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]] == new[:-1]
