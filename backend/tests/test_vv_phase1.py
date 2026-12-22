# VV Interio Phase 1 regression tests: auth, people, studio, imports, library, free pack, ledger, perf
import os
import shutil
import statistics
import time
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
BASE_URL = BASE_URL.rstrip("/")
API = BASE_URL + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
UA = {"User-Agent": "vv-pytest/1.0"}


def login(email, pw=PW):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw}, headers=UA, timeout=60)
    return r


def client(email):
    r = login(email)
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}")
    s = requests.Session()
    s.headers.update({**UA, "Authorization": "Bearer " + r.json()["token"]})
    return s


@pytest.fixture(scope="module")
def owner():
    return client("owner@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return client("consultant@vvinterio.test")


# --- Platform / auth ---
def test_health_and_openapi():
    # QA1 (c): under the full parallel run a heavy neighbour test can hold the single backend worker past 30 s
    assert requests.get(f"{API}/health", headers=UA, timeout=90).json()["ok"] is True  # REL3: health also carries host / origin_ok (LIVE2)
    r = requests.get(f"{API}/openapi.json", headers=UA, timeout=90)
    assert r.status_code == 200 and "paths" in r.json()


def test_login_owner_and_wrong_password():
    r = login("owner@vvinterio.test")
    assert r.status_code == 200
    d = r.json()
    assert d["user"]["role"] == "Owner" and d["user"]["first_name"] == "Meera"
    assert "vv_session" in r.cookies
    sc = r.headers.get("set-cookie", "").lower()
    assert "httponly" in sc and "secure" in sc
    bad = login("owner@vvinterio.test", "wrong")
    assert bad.status_code == 401
    assert bad.json()["error"]["message"] == "Email or password is incorrect"
    assert bad.json()["error"]["reference"].startswith("VV-")


def test_unauth_sweep_all_openapi_routes(owner):
    spec = requests.get(f"{API}/openapi.json", headers=UA, timeout=90).json()  # QA1 (c): slow under the full parallel run
    failures = []
    for path, ops in spec["paths"].items():
        if path in ("/api/auth/login", "/api/health") or path.startswith("/api/public/"):
            continue
        p = path.replace("{key}", "sofas:1").replace("{asset_id}", "x").replace("{variant}", "card")
        p = p.replace("{person_id}", "x").replace("{job_id}", "x").replace("{pocket_id}", "P01.01")
        p = p.replace("{kind}", "ceiling").replace("{code}", "R001").replace("{idea_id}", "x")
        for m in ops:
            r = requests.request(m.upper(), BASE_URL + p, json={}, headers=UA, timeout=90)  # QA1: the parallel run can slow one reply past 30 s
            ok = r.status_code == 401 and r.json().get("error", {}).get("reference")
            if not ok:
                failures.append((m, path, r.status_code))
    assert not failures, failures


def test_private_media_requires_session(owner):
    it = owner.get(f"{API}/library/items", params={"family": "sofas", "page_size": 5}).json()["items"]
    aid = it[0]["hero_asset"]
    r = requests.get(f"{API}/media/{aid}/card", headers=UA, timeout=30)
    assert r.status_code == 401 and r.json()["error"]["reference"]
    r2 = owner.get(f"{API}/media/{aid}/card")
    assert r2.status_code == 200 and r2.headers["content-type"] == "image/webp"


# --- People ---
def test_people_add_duplicate_consultant_denied_and_revoke(owner, consultant):
    email = f"test_asha.{uuid.uuid4().hex[:6]}@vvinterio.test"
    r = owner.post(f"{API}/people", json={"name": "TEST_Asha Rao", "email": email, "role": "Designer", "branch": "Main showroom"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["person"]["role"] == "Designer" and d["person"]["branch"] == "Main showroom"
    temp, pid = d["temporary_password"], d["person"]["id"]
    dup = owner.post(f"{API}/people", json={"name": "TEST_Asha Rao", "email": email.upper(), "role": "Designer", "branch": "Main showroom"})
    assert dup.status_code == 409 and dup.json()["error"]["message"] == "This email is already in the studio"
    rows = [p for p in owner.get(f"{API}/people").json()["people"] if p["email"] == email]
    assert len(rows) == 1
    c = consultant.get(f"{API}/people")
    assert c.status_code == 403 and c.json()["error"]["message"] == "Only the owner can manage people"
    # Asha signs in, then gets revoked
    lr = login(email, temp)
    assert lr.status_code == 200
    tok = lr.json()["token"]
    hdr = {**UA, "Authorization": "Bearer " + tok}
    assert requests.get(f"{API}/library/items", headers=hdr, timeout=30).status_code == 200
    assert owner.post(f"{API}/people/{pid}/revoke").status_code == 200
    r = requests.get(f"{API}/library/items", headers=hdr, timeout=30)
    assert r.status_code == 401
    assert login(email, temp).status_code == 401
    out = owner.get(f"{API}/outbox").json()
    assert any(m["to"] == email for m in out["messages"])


def test_people_bad_inputs(owner):
    r = owner.post(f"{API}/people", json={"name": "TEST_x", "email": "bad", "role": "Designer", "branch": "Main showroom"})
    assert r.status_code == 400
    r = owner.post(f"{API}/people", json={"name": "TEST_x", "email": "a@b.co", "role": "Boss", "branch": "Main showroom"})
    assert r.status_code == 400
    me = owner.get(f"{API}/auth/me").json()["user"]["id"]
    assert owner.post(f"{API}/people/{me}/revoke").status_code == 400


# --- Studio profile ---
def test_studio_update_and_validation(owner, consultant):
    orig = owner.get(f"{API}/studio").json()
    body = {"name": "TEST_VV Studio Edit", "branches": list(dict.fromkeys(orig["branches"] + ["Gurugram showroom"])),
            "business_hours": {"open": "10:00", "close": "19:00", "days": orig["business_hours"].get("days", "")},
            "issuer": {**orig.get("issuer", {}), "gstin": "07AAACV1234F1Z5"}}
    try:
        r = owner.put(f"{API}/studio", json=body)
        assert r.status_code == 200, r.text
        g = owner.get(f"{API}/studio").json()
        assert g["name"] == "TEST_VV Studio Edit" and "Gurugram showroom" in g["branches"]
        assert g["business_hours"]["open"] == "10:00" and g["issuer"]["gstin"] == "07AAACV1234F1Z5"
        assert "IST" in (g.get("updated_label") or "")
        bad = owner.put(f"{API}/studio", json={**body, "name": "  "})
        assert bad.status_code == 400 and bad.json()["error"]["message"] == "Studio name is required"
        assert owner.get(f"{API}/studio").json()["name"] == "TEST_VV Studio Edit"
        assert consultant.put(f"{API}/studio", json=body).status_code == 403
        assert owner.put(f"{API}/studio", json={**body, "business_hours": {"open": "19:00", "close": "10:00"}}).status_code == 400
    finally:
        restore = {"name": "VV Interio Test Studio", "branches": orig["branches"], "business_hours": orig["business_hours"],
                   "issuer": orig.get("issuer", {})}
        assert owner.put(f"{API}/studio", json=restore).status_code == 200


# --- Imports ---
def test_wholeflat_dry_run_writes_nothing(owner):
    before = owner.get(f"{API}/library/families").json()["total"]
    r = owner.post(f"{API}/imports/wholeflat/dry-run", json={}, timeout=180)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["written"] is False
    assert d["totals"]["families"] == 46 and d["totals"]["items"] == 1536 and d["totals"]["images"] == 3605
    assert owner.get(f"{API}/library/families").json()["total"] == before


def test_wholeflat_tampered_source_rejected(owner):
    src = next((p for p in (f"/app/.vv_local/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html", f"/opt/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html") if __import__("os").path.exists(p)), f"/opt/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html")
    tmp = f"/tmp/test_x_{uuid.uuid4().hex[:6]}.html"
    shutil.copyfile(src, tmp)
    try:
        with open(tmp, "r+b") as f:
            f.seek(1000)
            b = f.read(1)
            f.seek(1000)
            f.write(bytes([(b[0] + 1) % 256]))
        r = owner.post(f"{API}/imports/wholeflat/dry-run", json={"source_path": tmp}, timeout=180)
        assert r.status_code == 409 and r.json()["error"]["message"] == "Source file does not match the manifest"
        r = owner.post(f"{API}/imports/wholeflat/commit", json={"source_path": tmp}, timeout=180)
        assert r.status_code == 409
        r = owner.post(f"{API}/imports/wholeflat/dry-run", json={"source_path": "/etc/passwd"}, timeout=60)
        assert r.status_code == 400
    finally:
        os.remove(tmp)


def _wait(owner, job, limit=240):
    t0 = time.time()
    while time.time() - t0 < limit:
        j = owner.get(f"{API}/imports/jobs/{job['id']}").json()
        if j["state"] in ("completed", "failed", "interrupted"):
            return j
        time.sleep(3)
    pytest.fail("import job did not finish")


def test_ceiling_reimport_zero_new(owner):
    r = owner.post(f"{API}/imports/ceiling/commit", json={})
    assert r.status_code == 200
    j = _wait(owner, r.json())
    assert j["state"] == "completed", j.get("error")
    res = j["result"]
    flat = str(res)
    assert res.get("totals", res).get("new_designs", res.get("new_designs")) == 0, flat[:500]
    fams = {f["key"]: f for f in owner.get(f"{API}/library/families").json()["families"]}
    fc = [f for f in fams.values() if f["name"] == "False ceiling"]
    assert fc and fc[0]["count"] == 325


def test_consultant_cannot_import(consultant):
    r = consultant.post(f"{API}/imports/wholeflat/dry-run", json={})
    assert r.status_code == 403


# --- Library ---
def test_families_counts(owner):
    d = owner.get(f"{API}/library/families").json()
    by = {f["name"]: f["count"] for f in d["families"]}
    # Cycle 9B: approved AI concepts (source "concept") are published into their family; legacy counts exclude them
    from p7_fixture import db
    con = {f["key"]: db.items.count_documents({"family": f["key"], "source": "concept", "status": {"$ne": "draft"}}) for f in d["families"]}
    assert by.get("Sofas & Sectionals") - con.get("sofas", 0) == 50
    # Phase 2: studio designs (family "studio") also live in items, so total >= legacy 1861
    legacy = sum(f["count"] - con[f["key"]] for f in d["families"] if f["key"] != "studio")
    assert legacy == 1861 and d["total"] == sum(by.values())


def test_item_detail_sofas1(owner):
    d = owner.get(f"{API}/library/items/sofas:1").json()
    assert d["title"] == "Modern Bouclé Accent Armchair"
    assert d["source_room"] == "Reading Corner" and d["form"] == "Accent Chairs & Single Seats"
    assert d["finish"] and d["status"].lower() == "unreviewed" and d["theme"] == "unassigned"
    assert d.get("audience", "").lower() == "private"


def test_search_theme_room_filters(owner):
    d = owner.get(f"{API}/library/items", params={"q": "bouclé"}).json()
    assert any(i["title"] == "Modern Bouclé Accent Armchair" for i in d["items"]) and d["total"] >= 1
    d2 = owner.get(f"{API}/library/items", params={"q": "boucle"}).json()
    assert d2["total"] == d["total"]
    assert owner.get(f"{API}/library/items", params={"theme": "unassigned"}).json()["total"] > 0
    # Phase 2: approvals exist now; every modern-filtered item must be approved for modern
    assert all("modern" in (i.get("approved_themes") or ["modern"]) for i in owner.get(f"{API}/library/items", params={"theme": "modern"}).json()["items"])
    assert owner.get(f"{API}/library/items", params={"theme": "bogus"}).status_code == 400
    d = owner.get(f"{API}/library/items", params={"room": "Drawing Room", "page_size": 60}).json()
    titles = [i["title"] for i in d["items"]]
    assert all(i["source_room"] == "Drawing Room" for i in d["items"]), {i["source_room"] for i in d["items"]}
    allt = []
    for p in range(1, d["pages"] + 1):
        allt += [i["title"] for i in owner.get(f"{API}/library/items", params={"room": "Drawing Room", "page_size": 60, "page": p}).json()["items"]]
    assert "Classic Leather Club Chair" in allt, titles[:5]


def test_checklist_guides_boards(owner):
    c = owner.get(f"{API}/library/checklist").json()
    assert len(c["groups"]) == 14 and c["questions"] == 50
    lines = [l for g in c["groups"] for l in g["lines"] if l["question"] == "What should happen at the front door?"]
    assert lines
    assert lines[0]["answer_options"] == ["A seat for shoes", "A surface for keys", "Both, with clear passage"]
    assert "Benches" in str(lines[0]["family_links"]) and "Console Tables" in str(lines[0]["family_links"])
    g = owner.get(f"{API}/library/guides").json()["guides"]
    assert len(g) == 18
    foyer = [x for x in g if x["area"] == "Foyer and arrival"][0]
    assert [p["code"] for p in foyer["linked"]][:4] == ["EXT001", "EXT002", "EXT003", "EXT004"]
    b = owner.get(f"{API}/library/boards").json()
    assert b["total"] >= 60
    m01 = [x for x in b["boards"] if x["code"] == "M01"][0]
    assert m01["name"] == "Rice Paper"
    s = str(m01)
    for hx in ("#FAF6EC", "#E2D7C1", "#B59472", "#D6C5AC", "#555B4A"):
        assert hx.lower() in s.lower()


# --- Free starter pack + ideas ---
def test_free_pack(owner):
    rooms = owner.get(f"{API}/free/refs", params={"kind": "room"}).json()
    assert rooms["total"] == 96
    by = {r["code"]: r for r in rooms["refs"]}
    assert by["R002"]["name"] == "Deep charcoal corner sectional"
    assert by["R012"]["name"] == "Curved cove with integrated recessed lights"
    sw = owner.get(f"{API}/free/refs", params={"kind": "swatch"}).json()
    assert sw["total"] == 42
    t1 = [r for r in sw["refs"] if r["code"] == "T001"][0]
    assert "White Oak Veneer" in str(t1)
    m = owner.get(f"{API}/free/models").json()["models"]
    assert len(m) == 16 and m[0]["code"] == "MESH01" and m[-1]["code"] == "MESH16"


def test_ideas_save_and_list(owner):
    assert owner.post(f"{API}/ideas", json={"code": "R007", "note": " "}).status_code == 400
    r = owner.post(f"{API}/ideas", json={"code": "R007", "note": "TEST_idea facing sofas"})
    assert r.status_code == 200
    iid = r.json()["id"]
    try:
        ids = [i["id"] for i in owner.get(f"{API}/ideas").json()["ideas"]]
        assert iid in ids
    finally:
        assert owner.delete(f"{API}/ideas/{iid}").status_code == 200


# --- Ledger ---
def test_ledger(owner, consultant):
    d = owner.get(f"{API}/ledger").json()
    assert d["total"] == 800 and len(d["phases"]) == 32
    assert sum(d["counts"].values()) == 800
    pend = next(p for ph in d["phases"] for p in ph["pockets"] if p["status"] == "Pending")
    r = owner.patch(f"{API}/ledger/{pend['id']}", json={"status": "Verified", "note": ""})
    assert r.status_code == 400 and r.json()["error"]["message"] == "Evidence is required to verify a pocket"
    r = owner.patch(f"{API}/ledger/{pend['id']}", json={"status": "Blocked", "note": ""})
    assert r.status_code == 400 and r.json()["error"]["message"] == "Add the reason and missing input"
    assert consultant.patch(f"{API}/ledger/P01.01", json={"status": "Active", "note": "x"}).status_code == 403
    assert consultant.get(f"{API}/ledger").status_code == 403


# --- Performance (Q-6/Q-7) ---
def test_card_size_and_search_p95(owner):
    items = owner.get(f"{API}/library/items", params={"family": "sofas", "page_size": 12}).json()["items"]
    sizes = [len(owner.get(f"{API}/media/{i['hero_asset']}/card").content) for i in items if i.get("hero_asset")]
    assert statistics.mean(sizes) < 80 * 1024, statistics.mean(sizes)
    times = []
    for q in ["bouclé", "sofa", "oak", "bed", "chair"] * 4:
        t = time.time()
        assert owner.get(f"{API}/library/items", params={"q": q}).status_code == 200
        times.append(time.time() - t)
    times.sort()
    p95 = times[int(0.95 * len(times)) - 1]
    print("search p95", p95, "avg card", statistics.mean(sizes))
    assert p95 < 0.7, p95
