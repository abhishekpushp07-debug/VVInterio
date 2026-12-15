"""PRES3 API checks: options from every source + fit, on/off toggle, + Add, custom items, Review groups, totals, gaps."""
import os

import pytest
import requests

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
FID = "64591245f038"  # FIT1 proof family on P-101 (Owner plan 3BHK)


@pytest.fixture(scope="module")
def H():
    from dotenv import dotenv_values
    r = requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
    tok = r.json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def ver(H):
    return requests.get(f"{BASE}/families/{FID}/customise", headers=H).json()["version"]


def op(H, **b):
    return requests.patch(f"{BASE}/families/{FID}/selection", headers=H, json={"version": ver(H), **b})


def test_options_groups_and_fit(H):
    d = requests.get(f"{BASE}/families/{FID}/customise/options", headers=H, params={"room_id": "BED01", "slot_id": "bed"}).json()
    assert d["matches"] and d["more"] and d["hidden"] > 0
    assert all(o["match"] for o in d["matches"]) and not any(o["match"] for o in d["more"])
    assert not any("king" in (o["size_note"] or "").lower() for o in d["matches"] + d["more"])
    sources = {o["source"] for o in d["matches"] + d["more"]}
    assert "Interior Library" in sources
    assert d["seconds"] < 1.0


def test_options_filters(H):
    d = requests.get(f"{BASE}/families/{FID}/customise/options", headers=H, params={"room_id": "MBR01", "slot_id": "bed", "level": "royal"}).json()
    assert d["count"] and all("royal" in o["levels"] for o in d["matches"] + d["more"])
    q = requests.get(f"{BASE}/families/{FID}/customise/options", headers=H, params={"room_id": "MBR01", "slot_id": "bed", "q": "platform"}).json()
    assert q["count"] and all("platform" in (o["title"] + (o["finish"] or "") + (o["family_name"] or "")).lower() for o in q["matches"] + q["more"])


def test_off_on_excluded_from_totals(H):
    cz = requests.get(f"{BASE}/families/{FID}/customise", headers=H).json()
    key = next(ln["key"] for r in cz["rooms"] for ln in r["lines"] if not ln["off"] and not ln["retained"])
    p0 = requests.get(f"{BASE}/families/{FID}/price", headers=H).json()
    assert op(H, op="item_off", target_id=key, value="off").status_code == 200
    rv = requests.get(f"{BASE}/families/{FID}/review", headers=H).json()
    it = next(x for r in rv["rooms"] for g in r["groups"] for x in g["items"] if x["key"] == key)
    assert it["off"] and it["title"] not in next(r for r in rv["rooms"] if r["room_id"] == key.split(":")[0])["items"]
    p1 = requests.get(f"{BASE}/families/{FID}/price", headers=H).json()
    assert p1["total"]["high"] < p0["total"]["high"]
    assert op(H, op="item_off", target_id=key, value="on").status_code == 200
    assert requests.get(f"{BASE}/families/{FID}/price", headers=H).json()["total"] == p0["total"]
    assert op(H, op="item_off", target_id="nope", value="off").status_code == 404


def test_lib_add_and_custom(H):
    cat = requests.get(f"{BASE}/families/{FID}/catalogue", headers=H, params={"room_id": "KIT01", "q": "fridge"}).json()
    key = cat["items"][0]["key"]
    assert op(H, op="lib_add", room_id="KIT01", item_key=key).status_code == 200
    cz = requests.get(f"{BASE}/families/{FID}/customise", headers=H).json()
    e = next(x for r in cz["rooms"] if r["room_id"] == "KIT01" for x in r["extras"] if x["item_key"] == key)
    assert op(H, op="custom_add", room_id="LIV01", value="Swing jhula (api test)", note="Brass chain, 4 ft").status_code == 200
    cz = requests.get(f"{BASE}/families/{FID}/customise", headers=H).json()
    c = next(x for r in cz["rooms"] if r["room_id"] == "LIV01" for x in r["custom"] if x["name"] == "Swing jhula (api test)")
    assert op(H, op="custom_edit", target_id=c["id"], note="Brass chain, 5 ft").status_code == 200
    rv = requests.get(f"{BASE}/families/{FID}/review", headers=H).json()
    grp = next(g for r in rv["rooms"] if r["room_id"] == "LIV01" for g in r["groups"] if g["group"] == "Custom items")
    assert grp["items"][-1]["remarks"] == "Brass chain, 5 ft"
    assert op(H, op="custom_remove", target_id=c["id"]).status_code == 200
    assert op(H, op="extra_remove", target_id=e["id"]).status_code == 200
    assert op(H, op="custom_add", room_id="LIV01", value="  ").status_code == 400


def test_review_depth_and_groups(H):
    rv = requests.get(f"{BASE}/families/{FID}/review", headers=H).json()
    n = sum(len(g["items"]) for r in rv["rooms"] for g in r["groups"])
    assert n >= 45
    assert any(g["group"] == "Finishing touches" for r in rv["rooms"] for g in r["groups"])


def test_gaps(H):
    d = requests.get(f"{BASE}/customise/gaps", headers=H).json()
    assert d["count"] and all(x["options"] < 30 for x in d["categories"])
    m = [x["meetings"] for x in d["categories"]]
    assert m == sorted(m, reverse=True)
