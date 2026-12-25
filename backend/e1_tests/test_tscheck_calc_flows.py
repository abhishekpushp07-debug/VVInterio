from conftest import BASE
import httpx

def calc(flow, inputs):
    return httpx.post(f"{BASE}/public/calc", json={"flow": flow, "inputs": inputs}, timeout=60)

def col(r, k):
    return next(c for c in r["levels"] if c["key"] == k)

U = {"shape": "u", "walls": {"a": 10, "b": 8, "c": 8}, "loft": True, "tall_units": 1, "city": "pune"}

def test_kitchen_l_and_u():
    r = calc("kitchen", {"shape": "l", "walls": {"a": 10, "b": 8}, "city": "pune"}).json()
    assert r["quantities"]["base_run_rft"] == 16
    assert col(r, "minimal")["total"] == {"low": 10300000, "high": 13800000}
    u = calc("kitchen", U).json()
    assert col(u, "modern")["total"] == {"low": 27600000, "high": 38800000}
    assert calc("kitchen", {**U, "island": True}).json()["quantities"]["base_run_rft"] == 28
    a = calc("kitchen", {**U, "appliances": {"chimney": 1}}).json()
    assert "Appliances" in a["included"]
    bad = calc("kitchen", {**U, "walls": {"a": 45, "b": 8, "c": 8}})
    assert bad.status_code == 400 and "Enter a wall length between 3 and 30 ft" in bad.text

def test_wardrobe_living_ceiling():
    w = calc("wardrobe", {"wardrobe_type": "sliding", "width": 8, "height": "ceiling", "loft": True, "level": "modern"}).json()
    assert w["quantities"]["shutter"] == 71.68 and w["quantities"]["loft"] == 16
    bad = calc("wardrobe", {"width": 25})
    assert bad.status_code == 400 and "Enter a width between 2 and 20 ft" in bad.text
    l = calc("living", {"L": 14, "W": 18, "tv_style": "wall_panel", "tv_width": 8, "false_ceiling": True, "loose": {"sofa_3_2": 1}}).json()
    q = {x["key"]: x["qty"] for x in col(l, "modern")["lines"]}
    assert q["ceiling"] == 252 and q["tv"] == 56 and "Loose furniture" in l["included"]
    c = calc("ceiling", {"area": 150, "ceiling_design": "falseceiling:prem-001"}).json()
    assert col(c, "minimal")["total"] == {"low": 1700000, "high": 2600000}

def test_full_home():
    r = calc("full_home", {"bhk": "3"}).json()
    assert r["quantities"]["carpet_sqft"] == 1300
    bad = calc("full_home", {"bhk": "3", "carpet": 120})
    assert bad.status_code == 400 and "Enter a carpet area between 250 and 10,000 sq ft" in bad.text
    off = {k["key"]: False for k in r["quantities"]["rooms"]}
    b2 = calc("full_home", {"bhk": "3", "rooms": off})
    assert b2.status_code == 400 and "Pick at least one room" in b2.text

def test_exposure_no_internal_fields():
    r = calc("kitchen", U).json()
    for c in r["levels"]:
        assert 1 <= len(c["photos"]) <= 3
        assert all(p["label"] == "Illustration" for p in c["photos"])  # WEB2 REQ-2828: site imagery, never catalogue pictures
    s = str(r)
    assert "storage_path" not in s and "created_by" not in s and "rights" not in s.lower().replace("illustrative","")
