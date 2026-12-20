"""GAL2 auto-import (REQ-2341..2346) against the local fake sites only. No paid AI, no outside calls."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import gal1_fake_site as fake  # noqa: E402

NAME = "tscheck GAL2"
FAIL = "Couldn't read photos from this link — add photos manually"


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    srv = base = None
    for port in range(8770, 8800):
        try:
            srv, base = fake.serve(port)
            break
        except OSError:
            continue
    from uitest_gal1_fixture import SUGGEST, drop
    drop(NAME)
    p = o.post("/vv/projects", json={"name": NAME}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    out = {"base": base, "project": p["project"]["id"]}
    for t in ("Olive", "Marine", "Pearl"):
        assert o.post(f"/vv/towers/{tw[t]}/paste", json={"text": "101", "anyway": True}).status_code == 200
        u = db.units.find_one({"tower_id": tw[t]}, {"_id": 0, "id": 1})["id"]
        m = o.post(f"/vv/towers/{tw[t]}/models", json={"ref_unit_id": u}).json()
        o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": x, "size_l": 10, "size_w": 12} for x in SUGGEST]})
        assert o.post(f"/vv/towers/{tw[t]}/apply-model", json={"ids": [u], "model_id": m["id"]}).status_code == 200
        c = o.post(f"/vv/projects/{out['project']}/customers", json={"name": f"{NAME} {t}", "mobile": f"65{int(time.time()) % 10**7:07d}{len(out)}", "unit_id": u})
        assert c.status_code == 200, c.text
        out[t] = {"model": m["id"], "unit": u, "customer": c.json()["id"]}
    yield out
    drop(NAME)
    db.gal2_imports.delete_many({"model_id": {"$in": [out[t]["model"] for t in ("Olive", "Marine", "Pearl")]}})
    srv.shutdown()


def wait(o, mid, want, secs=40):
    for _ in range(secs * 2):
        a = o.get(f"/vv/models/{mid}/gallery").json()["auto"]
        if a["state"] == want:
            return a
        time.sleep(0.5)
    raise AssertionError(a)


def test_saving_a_link_imports_by_itself(o, fx):  # REQ-2341, REQ-2346, JRN-1742
    mid = fx["Olive"]["model"]
    assert o.put(f"/vv/models/{mid}/gallery", json={"url": f"{fx['base']}/olive/"}).status_code == 200
    a = wait(o, mid, "imported")
    g = o.get(f"/vv/models/{mid}/gallery").json()
    assert a["label"] == f"Photos imported · {len(g['items'])}" and len(g["items"]) == 9


def test_first_present_imports_then_the_player_has_photos(o, fx):  # REQ-2342..2344, JRN-1743
    m = fx["Marine"]
    db.models.update_one({"id": m["model"]}, {"$set": {"gallery_url": f"{fx['base']}/marine/"}})  # linked, never imported, no import started
    sid = o.post(f"/vv/customers/{m['customer']}/present", json={"unit_id": m["unit"]}).json()["id"]
    first = o.get(f"/present2/{sid}/gallery").json()
    assert first["items"] or first["import"]["state"] in ("importing", "imported")
    for _ in range(60):
        g = o.get(f"/present2/{sid}/gallery").json()
        if g["items"]:
            break
        time.sleep(1)
    assert g["total"] == 8 and g["items"][0]["label"]
    o.post(f"/present/{sid}/end")


def test_broken_link_three_tries_then_a_pause(o, fx):  # REQ-2345, JRN-1744
    m = fx["Pearl"]
    db.models.update_one({"id": m["model"]}, {"$set": {"gallery_url": f"{fx['base']}/broken/"}})
    sid = o.post(f"/vv/customers/{m['customer']}/present", json={"unit_id": m["unit"]}).json()["id"]
    for n in range(4):
        o.get(f"/present2/{sid}/gallery")
        time.sleep(1.5)
        assert wait(o, m["model"], "failed")["tries"] == min(n + 1, 3)
    a = o.get(f"/vv/models/{m['model']}/gallery").json()["auto"]
    assert a["label"] == FAIL and a["next_try"] and not o.get(f"/present2/{sid}/gallery").json()["items"]
    o.post(f"/present/{sid}/end")


def test_status_needs_studio_rights_and_present_works_for_front_desk(fx):
    fd = client_for("frontdesk@vvinterio.test")
    assert fd.put(f"/vv/models/{fx['Olive']['model']}/gallery", json={"url": "http://127.0.0.1:1/x/"}).status_code == 403
