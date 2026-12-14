# Iteration 7 extra checks: per-flat override re-pricing, tower preview counts, quick-entry/search API
import os, requests, pytest
B = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
GM_NAME = "Green Meadows"


def tok(e):
    return requests.post(B + "/auth/login", json={"email": e, "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]}, timeout=60).json()["token"]


@pytest.fixture(scope="module")
def D():
    return {"Authorization": "Bearer " + tok("designer@vvinterio.test")}


@pytest.fixture(scope="module")
def gm(D):
    ps = requests.get(B + "/masters/projects", headers=D, timeout=60).json()
    ps = ps.get("projects", ps)
    return next(p["id"] for p in ps if p["name"] == GM_NAME)


def prices(D, gm, lbl):
    v = requests.get(B + f"/societies/{gm}/flats/{lbl}?theme=minimal", headers=D, timeout=60).json()
    return {s["style_id"]: s.get("price") for s in v["styles"]}, v


# Flat profile override re-prices only that flat
def test_override_reprices_only_that_flat(D, gm):
    prof = requests.get(B + f"/masters/projects/{gm}/towers/C/flats/1102", headers=D, timeout=60).json()
    fid = prof.get("id") or prof["flat"]["id"]
    c0, _ = prices(D, gm, "C-1102")
    d0, _ = prices(D, gm, "D-1102")
    r = requests.patch(B + f"/masters/flats/{fid}/areas/MBR01", json={"L": 22, "W": 18}, headers=D, timeout=60)
    assert r.status_code == 200, r.text
    try:
        c1, v = prices(D, gm, "C-1102")
        d1, _ = prices(D, gm, "D-1102")
        print("C before", c0["minimal-1"], "after", c1["minimal-1"])
        assert d1 == d0
        assert c1 != c0, "price did not change after override"
    finally:
        rr = requests.patch(B + f"/masters/flats/{fid}/areas/MBR01", json={"reset": True}, headers=D, timeout=60)
        assert rr.status_code == 200
    c2, _ = prices(D, gm, "C-1102")
    assert c2 == c0


def test_override_validation(D, gm):
    prof = requests.get(B + f"/masters/projects/{gm}/towers/C/flats/1102", headers=D, timeout=60).json()
    fid = prof.get("id") or prof["flat"]["id"]
    assert requests.patch(B + f"/masters/flats/{fid}/areas/MBR01", json={"L": 100, "W": 1}, headers=D, timeout=60).status_code == 400
    assert requests.patch(B + f"/masters/flats/{fid}/areas/NOPE", json={"L": 10, "W": 10}, headers=D, timeout=60).status_code == 404


# Tower preview (no confirm) counts per type
def test_tower_preview_counts(D, gm):
    spec = {"code": "TESTP", "name": "TEST preview only", "floor_from": 1, "floor_to": 6, "flats_per_floor": 4,
            "stacks": {"01": "2A", "02": "3C", "03": "3D", "04": "2A"}}
    r = requests.post(B + f"/masters/projects/{gm}/towers", json=spec, headers=D, timeout=60)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["applied"] is False and j["total"] == 24
    assert j["counts"] == {"2A": 12, "3C": 6, "3D": 6}
    assert "24 flats — 12 × 2A, 6 × 3C, 6 × 3D" in j["message"]
    bad = requests.post(B + f"/masters/projects/{gm}/towers", json={**spec, "stacks": {"01": "ZZ"}}, headers=D, timeout=60)
    assert bad.status_code == 400


def test_regenerate_existing_tower_preview_protects_selected(D, gm):
    # preview on seeded tower B with different types — must not apply, flats with family selections listed as conflicts
    t = next(x for x in requests.get(B + f"/masters/projects/{gm}/towers", headers=D, timeout=60).json()["towers"] if x["code"] == "B")
    m = t.get("master") or {}
    spec = {"code": "B", "name": t["name"], **{k: m[k] for k in ("floor_from", "floor_to", "flats_per_floor", "skip", "special", "ground", "pattern") if k in m},
            "stacks": {k: "2A" for k in (m.get("stacks") or {"01": "2A"})}}
    r = requests.post(B + f"/masters/projects/{gm}/towers", json=spec, headers=D, timeout=60)
    assert r.status_code == 200, r.text
    j = r.json()
    print("diff", j["diff"])
    assert j["applied"] is False and j["diff"] is not None
