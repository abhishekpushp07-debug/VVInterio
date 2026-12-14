# Phase 2 iteration-3 retest: rights/audience, helper recall & drafts, clone branch, safe restore, 404s, draft filters, similar, switch conditions, internal field stripping
import io
import json
import os
import uuid

import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = BASE_URL + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
RUN = uuid.uuid4().hex[:6]
STATE = {"cats": []}


def sess(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def designer():
    return sess("designer@vvinterio.test")


@pytest.fixture(scope="module")
def owner():
    return sess("owner@vvinterio.test")


def png(color, size=(64, 48)):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


def upload(s, color):
    r = s.post(f"{API}/studio/uploads", files={"file": (f"TEST_{RUN}.png", png(color), "image/png")}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["asset_id"]


def msg(r):
    j = r.json()
    e = j.get("error") or j.get("detail") or j
    return e.get("message") if isinstance(e, dict) else str(e)


def new_cat(s, name, **kw):
    r = s.post(f"{API}/studio/categories", json={"name": name, "confirm_new": True, **kw}, timeout=60)
    assert r.status_code == 200, r.text
    STATE["cats"].append(r.json()["id"])
    return r.json()


def ask(s, m):
    r = s.post(f"{API}/helper/ask", json={"message": m}, stream=True, timeout=120)
    assert r.status_code == 200
    return [json.loads(l[6:]) for l in r.iter_lines(decode_unicode=True) if l and l.startswith("data: ")]


# (1) rights / audience
def test_upload_private_and_rights_flow(designer):
    a = upload(designer, (11, 22, int(RUN[:2], 16)))
    d = designer.get(f"{API}/studio/assets/{a}").json()
    assert d["audience"] == "Private" and d["rights"] == "Unknown"
    r = designer.patch(f"{API}/studio/assets/{a}", json={"audience": "Showroom"})
    assert r.status_code == 400 and msg(r) == "Rights must be confirmed before release"
    r = designer.patch(f"{API}/studio/assets/{a}", json={"rights": "Own photo"})
    assert r.status_code == 200 and r.json()["rights"] == "Own photo"
    r = designer.patch(f"{API}/studio/assets/{a}", json={"audience": "Showroom"})
    assert r.status_code == 200 and r.json()["audience"] == "Showroom"
    STATE["asset"] = a


# (6) 404s
def test_unknown_ids_404(designer):
    assert designer.delete(f"{API}/studio/categories/nope{RUN}/fields/x").status_code == 404
    assert designer.post(f"{API}/studio/categories/nope{RUN}/retire").status_code == 404
    c = new_cat(designer, f"TEST_P3 field404 {RUN}")
    assert designer.delete(f"{API}/studio/categories/{c['id']}/fields/nofield").status_code == 404


# (8) similar
def test_similar_sofa_focused(designer):
    names = [c["name"] for c in designer.get(f"{API}/studio/categories/similar", params={"name": "Sofa"}).json()["similar"]]
    print("similar Sofa:", names)
    assert names and len(names) <= 5
    assert all("sofa" in n.lower() for n in names)


# (3) clone branch with children
def test_clone_branch_draft_with_children(designer):
    p = new_cat(designer, f"TEST_P3 Parent {RUN}")
    ch = new_cat(designer, f"TEST_P3 Child {RUN}", parent_id=p["id"])
    r = designer.post(f"{API}/studio/categories/{p['id']}/clone")
    assert r.status_code == 200
    cl = r.json()
    STATE["cats"].append(cl["id"])
    assert cl["state"] == "Draft"
    tree = designer.get(f"{API}/studio/categories").json()["categories"]
    kids = [c for c in tree if c.get("parent_id") == cl["id"]]
    STATE["cats"] += [k["id"] for k in kids]
    assert len(kids) == 1 and kids[0]["name"] == ch["name"] and kids[0]["state"] == "Draft"


# (7) + (2) draft designs excluded from library and helper
def test_draft_design_hidden(designer):
    word = f"zqx{RUN}"
    c = new_cat(designer, f"TEST_P3 {word}")
    d = designer.post(f"{API}/studio/designs", json={"category_id": c["id"], "views": [{"asset_id": STATE["asset"], "role": "Hero"}]}).json()
    assert d["status"] == "draft"
    STATE["draft_key"] = d["key"]
    lib = designer.get(f"{API}/library/items", params={"q": word}).json()
    assert lib["total"] == 0
    fam_before = designer.get(f"{API}/library/families").json()
    fam_counts = {f["key"]: f["count"] for f in fam_before["families"]}
    # studio family counts exclude drafts — verify via DB-independent check: studio family count equals non-draft studio items in grid
    grid = designer.get(f"{API}/library/items", params={"family": "studio", "page_size": 1}).json()
    assert fam_counts.get("studio", 0) == grid["total"]
    evs = ask(designer, word)
    assert evs[-1]["text"] == "I couldn't find a matching design in the catalogue", evs[-1]


# (2) helper recall
def test_helper_walnut_bed_and_sofa(designer):
    evs = ask(designer, "walnut bed")
    cards = evs[-1].get("cards", [])
    print("walnut bed:", [(c["key"], c["title"]) for c in cards])
    assert cards and all(c["key"].startswith(("bframe:", "beds:")) for c in cards)
    evs = ask(designer, "sofa")
    cards = evs[-1].get("cards", [])
    print("sofa:", [(c["key"], c["title"], c["family_name"]) for c in cards])
    assert cards and all("sofa" in f"{c['title']} {c['family_name']} {c['form']}".lower() for c in cards)
    evs = ask(designer, "titanium underwater spaceship")
    assert evs[-1]["text"] == "I couldn't find a matching design in the catalogue"


# (9) switch as condition
def test_switch_condition(designer):
    c = new_cat(designer, f"TEST_P3 Switch {RUN}")
    c = designer.post(f"{API}/studio/categories/{c['id']}/fields", json={"label": "Lit", "type": "switch"}).json()
    sw = c["fields"][0]["id"]
    c = designer.post(f"{API}/studio/categories/{c['id']}/fields", json={"label": "Bulb", "type": "text", "condition_field": sw, "condition_value": "true"}).json()
    c = designer.post(f"{API}/studio/categories/{c['id']}/fields", json={"label": "Reason unlit", "type": "text", "condition_field": sw, "condition_value": "false"}).json()
    ids = {f["label"]: f["id"] for f in c["fields"]}
    d = designer.post(f"{API}/studio/designs", json={"category_id": c["id"], "title": f"TEST_P3 lamp {RUN}"}).json()
    r = designer.patch(f"{API}/studio/designs/{d['key']}", json={"field_values": {sw: True, ids["Bulb"]: "LED", ids["Reason unlit"]: "x"}})
    fv = r.json()["field_values"]
    assert fv.get(ids["Bulb"]) == "LED" and ids["Reason unlit"] not in fv
    r = designer.patch(f"{API}/studio/designs/{d['key']}", json={"field_values": {sw: False, ids["Bulb"]: "LED", ids["Reason unlit"]: "decor"}})
    fv = r.json()["field_values"]
    assert ids["Bulb"] not in fv and fv.get(ids["Reason unlit"]) == "decor"
    STATE["switch_off_default"] = (c["id"], sw, ids)


def test_switch_off_default_unset(designer):
    # switch never toggled (unset) should behave as Off
    cid, sw, ids = STATE["switch_off_default"]
    d = designer.post(f"{API}/studio/designs", json={"category_id": cid, "title": f"TEST_P3 lamp2 {RUN}"}).json()
    r = designer.patch(f"{API}/studio/designs/{d['key']}", json={"field_values": {ids["Reason unlit"]: "decor"}})
    assert r.json()["field_values"].get(ids["Reason unlit"]) == "decor", "unset switch is not treated as Off: Off-conditional value dropped"


# (11) internal field stripping
@pytest.mark.parametrize("email,sees", [("owner@vvinterio.test", True), ("designer@vvinterio.test", True), ("estimator@vvinterio.test", True),
                                        ("consultant@vvinterio.test", False), ("publisher@vvinterio.test", False), ("frontdesk@vvinterio.test", False)])
def test_internal_fields_stripped(email, sees):
    s = sess(email)
    key = "studio:fa7642bf"
    cat = s.get(f"{API}/studio/categories/6cd499b621bc").json()
    internal = [f["id"] for f in cat["fields"] if f.get("internal")]
    assert internal
    for url in (f"{API}/library/items/{key}", f"{API}/studio/designs/{key}"):
        r = s.get(url)
        assert r.status_code == 200, (url, r.status_code)
        fv = r.json().get("field_values") or {}
        has = any(i in fv for i in internal)
        assert has == sees, (email, url, fv)
        if not sees:
            assert "12000" not in r.text


# (4) safe restore: publish, create category after, restore -> new one Retired, not deleted
def test_restore_retires_new(designer):
    n = designer.post(f"{API}/studio/tree/publish").json()["number"]
    before = len(designer.get(f"{API}/studio/categories").json()["categories"])
    c = new_cat(designer, f"TEST_P3 AfterSnap {RUN}")
    r = designer.post(f"{API}/studio/tree/versions/{n}/restore")
    assert r.status_code == 200 and r.json()["current_version"] == n
    allc = designer.get(f"{API}/studio/categories", params={"include_retired": True}).json()["categories"]
    mine = next((x for x in allc if x["id"] == c["id"]), None)
    assert mine is not None and mine["state"] == "Retired"
    after = [x for x in designer.get(f"{API}/studio/categories").json()["categories"] if x["state"] != "Retired"]
    print("non-retired before/after", before, len(after))


def test_zz_cleanup(designer):
    for cid in STATE["cats"]:
        designer.post(f"{API}/studio/categories/{cid}/retire")
