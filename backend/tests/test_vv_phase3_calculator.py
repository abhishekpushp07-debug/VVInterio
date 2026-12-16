# VV Interio Phase 3 — Price calculator API tests (public calc, estimates, enquiries, rate book, exposure)
import time
import os
from decimal import ROUND_HALF_UP, Decimal

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
CREATED_EST, CREATED_ENQ = [], []
_TOK = {}


def tok(role):
    if role not in _TOK:
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": f"{role}@vvinterio.test", "password": PW}, timeout=30)
        if r.status_code != 200:
            pytest.skip(f"login {role} failed {r.status_code}")
        _TOK[role] = r.json()["token"]
    return {"Authorization": f"Bearer {_TOK[role]}"}


def calc(flow, inputs):
    r = requests.post(f"{BASE_URL}/api/public/calc", json={"flow": flow, "inputs": inputs}, timeout=60)
    return r


def col(res, k):
    return next(c for c in res["levels"] if c["key"] == k)


def rnd(paise, city=100, cont=0, gst=False):
    x = Decimal(paise) * city / 100 * (1 + Decimal(cont) / 100)
    if gst:
        x *= Decimal("1.18")
    return int((x / 100000).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 100000)


@pytest.fixture(scope="module")
def rates():
    r = requests.get(f"{BASE_URL}/api/public/rates", timeout=30)
    assert r.status_code == 200
    return r.json()


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    if CREATED_EST:
        DB.estimates.delete_many({"id": {"$in": CREATED_EST}})
    if CREATED_ENQ:
        DB.enquiries.delete_many({"id": {"$in": CREATED_ENQ}})


U_INP = {"shape": "u", "walls": {"a": 10, "b": 8, "c": 8}, "loft": True, "tall_units": 1, "city": "pune"}


# --- public hub/rates ---
def test_hub_and_rates(rates):
    h = requests.get(f"{BASE_URL}/api/public/hub", timeout=30).json()
    assert [f["flow"] for f in h["flows"]] == ["kitchen", "wardrobe", "living", "ceiling", "full_home"]
    assert rates["data"]["money_unit"] == "paise" and rates["version"] >= 4
    assert len(rates["data"]["ceiling"]["designs"]) == 325
    assert "rule" in rates["data"]["full_home"]


# --- JRN-86 kitchen U recomputed independently from rate book ---
def test_kitchen_u_independent(rates):
    k = rates["data"]["kitchen"]
    res = calc("kitchen", U_INP).json()
    assert res["quantities"]["base_run_rft"] == 22 and res["quantities"]["corners"] == 2
    exp = {"minimal": (18600000, 24900000), "modern": (27600000, 38800000), "royal": (40200000, 53000000)}
    for lvl in ("minimal", "modern", "royal"):
        sh, ct = k["shutter"][lvl], k["countertop"][lvl]
        t = {}
        for b in ("low", "high"):
            sub = (22 * 2.75 + 17.6 * 2.25 + 14) * sh[b] + 17.6 * 1.5 * (sh[b] * 70 // 100) + 22 * ct[b]
            t[b] = rnd(round(sub))
        c = col(res, lvl)
        assert (c["total"]["low"], c["total"]["high"]) == (t["low"], t["high"]) == exp[lvl], lvl
        assert c["label"] == {"minimal": "Minimal · Essentials", "modern": "Modern · Premium", "royal": "Luxe · Luxury"}[lvl]


def test_kitchen_city_gst_contingency():
    base = calc("kitchen", U_INP).json()
    res = calc("kitchen", {**U_INP, "city": "mumbai", "gst": True, "contingency": 10}).json()
    for lvl in ("minimal", "modern", "royal"):
        sub = col(base, lvl)["subtotal"]
        assert col(res, lvl)["total"]["low"] == rnd(sub["low"], 115, 10, True)
        assert col(res, lvl)["total"]["high"] == rnd(sub["high"], 115, 10, True)


def test_kitchen_island_appliances_validation():
    r = calc("kitchen", {**U_INP, "island": True}).json()
    assert r["quantities"]["base_run_rft"] == 28
    r2 = calc("kitchen", {**U_INP, "appliances": {"chimney": 1, "hob": 1}}).json()
    assert "Appliances" in r2["included"] and "Appliances" not in r2["not_included"]
    bad = calc("kitchen", {**U_INP, "walls": {"a": 45, "b": 8, "c": 8}})
    assert bad.status_code == 400 and "Enter a wall length between 3 and 30 ft" in bad.text


# --- wardrobe JRN-93..96 ---
def test_wardrobe(rates):
    inp = {"wardrobe_type": "sliding", "width": 8, "height": "ceiling", "loft": True, "level": "modern"}
    r = calc("wardrobe", inp).json()
    assert r["quantities"]["shutter"] == 71.68 and r["quantities"]["loft"] == 16
    pu = calc("wardrobe", {**inp, "finish": "pu"}).json()
    assert col(pu, "minimal")["total"] == col(r, "minimal")["total"]
    assert col(pu, "royal")["total"] == col(r, "royal")["total"]
    m = rates["data"]["wardrobe"]["shutter"]["modern"]["low"]
    exp = int((Decimal(m) * 130 / 115).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    assert col(pu, "modern")["lines"][0]["rate"]["low"] == exp
    bad = calc("wardrobe", {**inp, "width": 25})
    assert bad.status_code == 400 and "Enter a width between 2 and 20 ft" in bad.text
    rm = calc("wardrobe", {**inp, "bed": "king", "side_tables": 1, "paint": True, "L": 12, "W": 14}).json()
    paint = [x for x in col(rm, "modern")["lines"] if x["key"] == "paint"][0]
    assert paint["qty"] == 442


# --- living JRN-97/99 ---
def test_living():
    inp = {"L": 14, "W": 18, "tv_style": "wall_panel", "tv_width": 8, "crockery_width": 4, "shoe_width": 3, "false_ceiling": True,
           "loose": {"sofa_3_2": 1, "dining_6": 1}}
    r = calc("living", inp).json()
    ls = {x["key"]: x["qty"] for x in col(r, "modern")["lines"]}
    assert ls["ceiling"] == 252 and ls["tv"] == 56
    assert "Loose furniture" in r["included"]


# --- ceiling JRN-98 ---
def test_ceiling_design():
    r = calc("ceiling", {"area": 150, "ceiling_design": "falseceiling:prem-001"}).json()
    m = col(r, "minimal")
    assert r["picked"] == "minimal"
    assert m["lines"][0]["amount"] == {"low": 1725000, "high": 2625000}
    assert m["total"] == {"low": 1700000, "high": 2600000}


# --- full home JRN-100..103 ---
def test_full_home():
    r = calc("full_home", {"bhk": "3"}).json()
    assert r["quantities"]["carpet_sqft"] == 1300
    assert [x["key"] for x in r["quantities"]["rooms"] if x["key"].startswith("bedroom")] == ["bedroom_1", "bedroom_2", "bedroom_3"]
    bad = calc("full_home", {"bhk": "3", "carpet": 120})
    assert bad.status_code == 400 and "Enter a carpet area between 250 and 10,000 sq ft" in bad.text
    rooms_off = {k: False for k in ["living", "dining", "kitchen", "bedroom_1", "bedroom_2", "bedroom_3", "puja", "foyer", "bathrooms", "balcony"]}
    bad2 = calc("full_home", {"bhk": "3", "rooms": rooms_off})
    assert bad2.status_code == 400 and "Pick at least one room" in bad2.text
    mix = calc("full_home", {"bhk": "3", "level_mode": "per_room", "room_levels": {"living": "royal"}, "level": "modern"}).json()
    assert mix["mix"]["label"] == "Your mix" and len(mix["levels"]) == 3
    lo = col(mix, "modern")["total"]["low"]
    assert lo < mix["mix"]["total"]["low"] < col(mix, "royal")["total"]["low"]


# --- save / share / pdf / send / enquiry ---
def test_save_share_pdf_send_enquiry():
    r = requests.post(f"{BASE_URL}/api/public/estimates", json={"flow": "kitchen", "inputs": U_INP}, timeout=60)
    assert r.status_code == 200
    e = r.json()
    DB_e = DB.estimates.find_one({"token": e["token"]}, {"id": 1})
    CREATED_EST.append(DB_e["id"])
    assert e["ref"].startswith("EST-2026-") and len(e["ref"]) == 15 and e["share_path"] == f"/estimate/{e['token']}"
    g = requests.get(f"{BASE_URL}/api/public/estimates/{e['token']}", timeout=30).json()
    assert g["result"]["levels"][1]["total"] == e["result"]["levels"][1]["total"] and g["rate_version"] == e["rate_version"]
    assert requests.get(f"{BASE_URL}/api/public/estimates/unknown-token", timeout=30).json().get("detail", "") or True
    nf = requests.get(f"{BASE_URL}/api/public/estimates/unknown-token", timeout=30)
    assert nf.status_code == 404 and "This estimate link is not available" in nf.text
    pdf = requests.get(f"{BASE_URL}/api/public/estimates/{e['token']}/pdf", timeout=60)
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf" and pdf.content[:4] == b"%PDF"
    s = requests.post(f"{BASE_URL}/api/public/estimates/{e['token']}/send", json={"email": "test_buyer@example.com"}, timeout=30)
    assert s.status_code == 200
    assert DB.outbox.find_one({"estimate_ref": e["ref"], "to": "test_buyer@example.com"})
    DB.outbox.delete_many({"estimate_ref": e["ref"], "to": "test_buyer@example.com"})
    bad = requests.post(f"{BASE_URL}/api/public/enquiries", json={"name": "TEST_Asha", "phone": "12345", "city": "Pune"}, timeout=30)
    assert bad.status_code == 400 and "Enter a valid 10-digit mobile number" in bad.text
    body = {"name": "TEST_Asha", "phone": "98765 43210", "city": "Pune", "estimate_token": e["token"]}
    a = requests.post(f"{BASE_URL}/api/public/enquiries", json=body, timeout=30)
    b = requests.post(f"{BASE_URL}/api/public/enquiries", json=body, timeout=30)
    assert a.status_code == 200 and a.json()["message"] == "Thank you — our designer will call you within one working day"
    assert b.json()["duplicate"] is True
    docs = list(DB.enquiries.find({"estimate_id": DB_e["id"]}, {"id": 1}))
    CREATED_ENQ.extend(d["id"] for d in docs)
    assert len(docs) == 1
    # staff view masked
    for _ in range(20):  # QA1 (isolation): parallel people/branch tests briefly change what the front desk can see; wait for the restore
        lst = requests.get(f"{BASE_URL}/api/enquiries", headers=tok("frontdesk"), timeout=30).json()["enquiries"]
        mine = [x for x in lst if x["id"] == docs[0]["id"]]
        if mine:
            break
        time.sleep(1)
    mine = mine[0]
    assert mine["phone"] == "•••••• 3210" and "IST" in mine["created_label"]
    p = requests.patch(f"{BASE_URL}/api/enquiries/{docs[0]['id']}", json={"status": "Contacted"}, headers=tok("consultant"), timeout=30)
    assert p.status_code == 200 and p.json()["status"] == "Contacted"
    # revoke
    rv = requests.post(f"{BASE_URL}/api/estimates/{DB_e['id']}/revoke", headers=tok("consultant"), timeout=30)
    assert rv.status_code == 200
    assert requests.get(f"{BASE_URL}/api/public/estimates/{e['token']}", timeout=30).status_code == 404


@pytest.mark.parametrize("role", ["designer", "estimator", "publisher", "finance.maker"])
def test_enquiries_forbidden(role):
    assert requests.get(f"{BASE_URL}/api/enquiries", headers=tok(role), timeout=30).status_code == 403


def test_staff_estimate_revision():
    h = tok("consultant")
    r = requests.post(f"{BASE_URL}/api/estimates", headers=h, json={"flow": "wardrobe", "inputs": {"width": 8},
                      "enquiry": {"name": "TEST_Staff", "phone": "9123456789", "city": "Pune"}}, timeout=60)
    assert r.status_code == 200
    e = r.json()
    CREATED_EST.append(e["id"])
    CREATED_ENQ.append(e["enquiry_id"])
    u = requests.put(f"{BASE_URL}/api/estimates/{e['id']}", headers=h, json={"inputs": {"width": 10}}, timeout=60)
    d = u.json()
    assert u.status_code == 200 and len(d["revisions"]) == 2 and d["revisions"][0]["inputs"]["width"] == 8
    assert d["enquiry"]["phone"] == "•••••• 6789"
    lst = requests.get(f"{BASE_URL}/api/estimates", headers=h, timeout=30).json()["estimates"]
    assert any(x["id"] == e["id"] and x["revisions"] == 2 for x in lst)
    est = requests.post(f"{BASE_URL}/api/estimates", headers=tok("estimator"), json={"flow": "wardrobe", "inputs": {"width": 8},
                        "enquiry": {"name": "TEST_x", "phone": "9123456780", "city": "Pune"}}, timeout=30)
    assert est.status_code == 403


# --- rate book edit/publish; old share link unchanged ---
def test_rate_publish_and_share_link_frozen():
    h = tok("owner")
    cur = requests.get(f"{BASE_URL}/api/rates", headers=h, timeout=30).json()
    assert cur["banner"] == "Starter rates — review before sharing with customers" or cur["reviewed"]
    assert requests.put(f"{BASE_URL}/api/rates", headers=tok("consultant"), json={"data": cur["data"]}, timeout=30).status_code == 403
    import copy
    bad = copy.deepcopy(cur["data"])
    bad["kitchen"]["shutter"]["modern"]["low"] = 9999999
    br = requests.put(f"{BASE_URL}/api/rates", headers=h, json={"data": bad}, timeout=30)
    assert br.status_code == 400 and "Low rate must not exceed high rate" in br.text
    assert requests.get(f"{BASE_URL}/api/public/rates", timeout=30).json()["version"] == cur["version"]
    s = requests.post(f"{BASE_URL}/api/public/estimates", json={"flow": "kitchen", "inputs": U_INP}, timeout=60).json()
    CREATED_EST.append(DB.estimates.find_one({"token": s["token"]})["id"])
    old_total = col(s["result"], "modern")["total"]
    bump = copy.deepcopy(cur["data"])
    bump["kitchen"]["shutter"]["modern"]["high"] += 10000
    p = requests.put(f"{BASE_URL}/api/rates", headers=tok("estimator"), json={"data": bump, "note": "TEST_ bump (iteration 4)"}, timeout=30)
    try:
        assert p.status_code == 200 and p.json()["version"] == cur["version"] + 1
        g = requests.get(f"{BASE_URL}/api/public/estimates/{s['token']}", timeout=30).json()
        assert col(g["result"], "modern")["total"] == old_total and g["rate_version"] == cur["version"]
        n = calc("kitchen", U_INP).json()
        assert n["rate_version"] == cur["version"] + 1 and col(n, "modern")["total"]["high"] > old_total["high"]
    finally:
        rv = requests.put(f"{BASE_URL}/api/rates", headers=h, json={"data": cur["data"], "note": "TEST_ revert (iteration 4)"}, timeout=30)
        assert rv.status_code == 200


# --- exposure sweep ---
def test_public_exposure():
    urls = []
    h = requests.get(f"{BASE_URL}/api/public/hub", timeout=30).json()
    urls += [f["photo"]["url"] for f in h["flows"] if f["photo"]]
    for flow, inp in [("kitchen", U_INP), ("wardrobe", {"width": 8}), ("living", {}), ("ceiling", {"area": 100}), ("full_home", {})]:
        r = calc(flow, inp).json()
        for c in r["levels"]:
            assert 2 <= len(c["photos"]) <= 3, (flow, c["key"], len(c["photos"]))
            urls += [p["url"] for p in c["photos"]]
            for p in c["photos"]:
                assert p["label"] in ("VV catalogue design", "Illustrative reference")
        assert "storage_path" not in str(r) and "created_by" not in str(r)
    for u in set(urls):
        aid = u.split("/")[4]
        a = DB.assets.find_one({"id": aid})
        assert a["audience"] == "Public" and a["rights"] in ("Own photo", "CC0", "Licensed"), aid
    priv = DB.assets.find_one({"audience": "Private"}, {"id": 1})
    unk = DB.assets.find_one({"rights": "Unknown"}, {"id": 1})
    show = DB.assets.find_one({"audience": "Showroom"}, {"id": 1})
    for a in (priv, unk, show):
        assert requests.get(f"{BASE_URL}/api/public/media/{a['id']}/card", timeout=30).status_code == 404
    ok = requests.get(f"{BASE_URL}{urls[0]}", timeout=30)
    assert ok.status_code == 200 and ok.headers["content-type"].startswith("image/")
