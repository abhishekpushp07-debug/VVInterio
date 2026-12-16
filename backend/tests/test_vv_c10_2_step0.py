import uuid

import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

LOCAL = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


def test_step0a_inbox_shows_society_flat_visit_type(tok):
    r = requests.post(f"{LOCAL}/public/enquiry", json={"name": "TEST C102 Resident", "phone": "9876512345", "society": "Green Meadows", "flat": "C-1102", "visit_type": "site"},
                      headers={"X-Forwarded-For": f"10.4.{uuid.uuid4().int % 250}.2"}, timeout=30)
    assert r.status_code == 200
    try:
        for who in ("owner", "consultant"):
            s, d = call("GET", "/enquiries", token=tok[who])
            row = next(x for x in d["enquiries"] if x["id"] == r.json()["id"])
            assert s == 200 and row["society"] == "Green Meadows" and row["flat"] == "C-1102" and row["visit_type"] == "site" and row["source"] == "website"
            assert row["phone"] != "9876512345"
        calc = next((x for x in call("GET", "/enquiries", token=tok["owner"])[1]["enquiries"] if x["source"] == "studio"), None)
        assert calc is None or calc["society"] is None
    finally:
        db.enquiries.delete_many({"name": "TEST C102 Resident"})
        db.outbox.delete_many({"subject": "New website enquiry — TEST C102 Resident"})


def test_step0b_one_canonical_flat_type_label(tok):
    gm = db.sites.find_one({"name": "Green Meadows"})
    lay = db.layouts.find_one({"site_id": gm["id"], "code": "3C"})
    pk = db.packages.find_one({"layout_id": lay["id"], "active_rev": {"$ne": None}})
    m = call("GET", f"/looks/{pk['id']}/film", token=tok["consultant"])[1]
    assert m["flat_type"] == lay["name"] == "3 BHK Type C" and m["slides"][0]["sub"].endswith("3 BHK Type C")
    assert "Type 3C" not in str(m)
    import lookfilm
    assert lookfilm.RENDERER >= 3  # QA1 (stale): later renderer bumps (now 4) outdate older films the same way
    old = db.look_films.find_one({"status": "ready", "renderer": {"$ne": lookfilm.RENDERER}}, {"package_id": 1})
    if old:
        call("GET", f"/looks/{old['package_id']}/film", token=tok["consultant"])
        assert db.look_films.find_one({"_id": old["_id"]})["status"] == "outdated"
    was = bool(db.sites.find_one({"id": gm["id"]}).get("show_on_website"))
    db.sites.update_one({"id": gm["id"]}, {"$set": {"show_on_website": True}})
    try:
        u = db.units.find_one({"layout_id": lay["id"]}, {"tower_id": 1, "number": 1})
        t = db.towers.find_one({"id": u["tower_id"]}, {"code": 1})
        f = requests.get(f"{LOCAL}/public/flats/green-meadows/{t['code'].lower()}/{u['number'].lower()}", timeout=30).json()
        assert f["flat_type"] == "3 BHK Type C"
    finally:
        db.sites.update_one({"id": gm["id"]}, {"$set": {"show_on_website": was}})


def test_step0c_no_posthog_in_template():
    html = open("/app/frontend/public/index.html").read().lower()
    assert "posthog" not in html and "googletagmanager" not in html and "gtag(" not in html
    assert "window.self !== window.top" in html and "<script src=\"https://assets.emergent.sh" not in html


def test_step0d_tv_paused_indicator_present_in_code():
    src = open("/app/frontend/src/components/LookFilm.jsx").read()
    assert 'data-testid="tv-film-paused"' in src and "tv && !playing" in src
