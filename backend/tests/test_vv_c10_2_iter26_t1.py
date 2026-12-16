# T1 iteration_26: Cycle 10.2 STEP 0 — enquiry fields via public URL, canonical flat-type label (film + public flat via owner PATCH), renderer 3 re-render
import os, sys, time, uuid
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from p7_fixture import db

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
LOCAL = "http://localhost:8001/api"


def tok(email):
    r = requests.post(f"{LOCAL}/auth/login", json={"email": email, "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]}, timeout=30)
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def H():
    return {r: tok(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "frontdesk")}


# (a) enquiry fields + role gate
def test_enquiry_fields_and_roles(H):
    r = requests.post(f"{LOCAL}/public/enquiry", json={"name": "TEST_T1 GM Resident", "phone": "9876500011", "society": "Green Meadows", "flat": "C-1102", "visit_type": "site"},
                      headers={"X-Forwarded-For": f"10.9.{uuid.uuid4().int % 250}.7"}, timeout=30)
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    try:
        for who in ("owner", "consultant", "frontdesk"):
            g = requests.get(f"{BASE}/enquiries", headers=H[who], timeout=30)
            if g.status_code == 401:  # QA1 (c): another worker's sign-out-everywhere test can end this role's session
                H[who] = tok(f"{who}@vvinterio.test")
                g = requests.get(f"{BASE}/enquiries", headers=H[who], timeout=30)
            assert g.status_code == 200, (who, g.status_code, g.text[:200])
            d = g.json()
            row = next(x for x in d["enquiries"] if x["id"] == qid)
            assert (row["society"], row["flat"], row["visit_type"], row["source"]) == ("Green Meadows", "C-1102", "site", "website")
            assert "channel" in row and row["phone"].endswith("0011") and row["phone"] != "9876500011"
        det = requests.get(f"{BASE}/enquiries/{qid}", headers=H["owner"], timeout=30).json()
        assert det["phone"] == "9876500011" and det["flat"] == "C-1102"
        assert requests.get(f"{BASE}/enquiries", headers=H["designer"], timeout=30).status_code == 403
    finally:
        db.enquiries.delete_one({"id": qid})
        db.outbox.delete_many({"subject": "New website enquiry — TEST_T1 GM Resident"})


# (b) canonical label: film manifest title + end card, public flat page via owner PATCH
def test_canonical_label_film_and_public(H):
    gm = db.sites.find_one({"name": "Green Meadows"})
    lay = db.layouts.find_one({"site_id": gm["id"], "code": "3C"})
    pk = db.packages.find_one({"layout_id": lay["id"], "active_rev": {"$ne": None}})
    m = requests.get(f"{BASE}/looks/{pk['id']}/film", headers=H["consultant"], timeout=30).json()
    assert m["flat_type"] == "3 BHK Type C"
    assert m["slides"][0]["sub"].endswith("3 BHK Type C")
    end = [s for s in m["slides"] if s["kind"] == "end"]
    assert end and "3 BHK Type C" in str(end[0]), end
    assert "Type 3C" not in str(m) and "· Type" not in str(m)
    was = bool(gm.get("show_on_website"))
    p = requests.patch(f"{BASE}/site/projects/{gm['id']}", json={"show_on_website": True}, headers=H["owner"], timeout=30)
    assert p.status_code == 200
    try:
        u = db.units.find_one({"layout_id": lay["id"]}, {"tower_id": 1, "number": 1})
        t = db.towers.find_one({"id": u["tower_id"]}, {"code": 1})
        f = requests.get(f"{BASE}/public/flats/green-meadows/{t['code'].lower()}/{u['number'].lower()}", timeout=30)
        assert f.status_code == 200 and f.json()["flat_type"] == m["flat_type"]
    finally:
        requests.patch(f"{BASE}/site/projects/{gm['id']}", json={"show_on_website": was}, headers=H["owner"], timeout=30)
    assert bool(db.sites.find_one({"id": gm["id"]}).get("show_on_website")) == was
    # owner PATCH is owner-only
    assert requests.patch(f"{BASE}/site/projects/{gm['id']}", json={"show_on_website": True}, headers=H["consultant"], timeout=30).status_code == 403


# (b) older cached MP4 (renderer != current, 4 since ID3.13) becomes outdated and re-renders with the current renderer
def test_rerender_bumps_renderer(H):
    import lookfilm
    old = db.look_films.find_one({"status": "ready", "renderer": {"$ne": lookfilm.RENDERER}}, {"_id": 0, "id": 1, "package_id": 1})
    if not old:
        pytest.skip("no older cached film left")
    pid = old["package_id"]
    j = requests.get(f"{BASE}/looks/{pid}/film", headers=H["consultant"], timeout=30).json()["mp4"]
    assert j["status"] == "outdated"
    r = requests.post(f"{BASE}/looks/{pid}/film/render", headers=H["consultant"], timeout=30).json()
    assert r["status"] in ("queued", "rendering")
    for _ in range(60):
        time.sleep(2)
        st = db.look_films.find_one({"id": old["id"]})
        if st["status"] in ("ready", "failed"):
            break
    assert st["status"] == "ready" and st["renderer"] == lookfilm.RENDERER, st.get("error")
    mp4 = requests.get(f"{BASE}/looks/{pid}/film/mp4", headers=H["consultant"], timeout=60)
    assert mp4.status_code == 200 and mp4.headers["content-type"] == "video/mp4" and len(mp4.content) > 10000
