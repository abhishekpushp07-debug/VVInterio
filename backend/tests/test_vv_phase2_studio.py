# Phase 2 regression: design studio (categories, fields, uploads, designs, approvals, preview, tree), Live Helper, login throttle
import io
import json
import os
import time
import uuid

import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
API = BASE_URL.rstrip("/") + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
RUN = uuid.uuid4().hex[:6]
STATE = {}


def sess(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return sess("owner@vvinterio.test")


@pytest.fixture(scope="module")
def designer():
    return sess("designer@vvinterio.test")


@pytest.fixture(scope="module")
def publisher():
    return sess("publisher@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return sess("consultant@vvinterio.test")


def png(color=(120, 80, 40), size=(64, 48)):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


def err(r):
    try:
        j = r.json()
    except Exception:
        return r.text
    e = j.get("error") or j.get("detail") or j
    return e.get("message") if isinstance(e, dict) else str(e)


# ---- platform / auth ----
def test_openapi_and_unauth():
    r = requests.get(f"{API}/openapi.json", timeout=30)
    assert r.status_code == 200
    paths = r.json()["paths"]
    assert any(p.startswith("/api/studio/") for p in paths)
    assert any(p.startswith("/api/helper/") for p in paths)
    assert "/api/client/preview" in paths
    for m, p in [("get", "/studio/categories"), ("get", "/client/preview"), ("get", "/helper/messages"),
                 ("post", "/helper/ask"), ("post", "/studio/designs"), ("get", "/library/items/sofas:1/readiness")]:
        rr = requests.request(m, API + p, json={}, timeout=30)
        assert rr.status_code == 401, (p, rr.status_code)


def test_login_throttle_throwaway():
    email = f"test_throttle_{RUN}@nowhere.test"
    codes = [requests.post(f"{API}/auth/login", json={"email": email, "password": "bad"}, timeout=30).status_code for _ in range(5)]
    assert codes == [401] * 5
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": "bad"}, timeout=30)
    assert r.status_code == 429
    assert "Too many attempts — try again in 15 minutes" in err(r)


# ---- categories ----
def test_tree_and_similar(owner):
    r = owner.get(f"{API}/studio/categories")
    assert r.status_code == 200
    cats = r.json()["categories"]
    sofas = next(c for c in cats if c.get("legacy_family") == "sofas")
    assert sofas["state"] == "Active" and sofas["design_count"] > 0
    s = owner.get(f"{API}/studio/categories/similar", params={"name": "Sofa"}).json()["similar"]
    assert any("Sofa" in c["name"] for c in s)
    r = owner.post(f"{API}/studio/categories", json={"name": "Sofa"})
    assert r.status_code == 409


def test_consultant_cannot_create_category(consultant):
    r = consultant.post(f"{API}/studio/categories", json={"name": f"TEST_cons_{RUN}", "confirm_new": True})
    assert r.status_code == 403


def test_create_draft_category(designer, owner):
    r = designer.post(f"{API}/studio/categories", json={
        "name": f"TEST_Panel {RUN}", "confirm_new": True, "choice_type": "Kit", "segment": "Both", "supply": "Configurable",
        "units": ["Piece", "Sq ft"], "placements": [{"theme": "modern", "label": f"TEST Panels {RUN}", "sequence": 2, "rooms_include": ["Living"]},
                                                     {"theme": "royal", "sequence": 3}]})
    assert r.status_code == 200, r.text
    c = r.json()
    STATE["cat"] = c["id"]
    assert c["state"] == "Draft" and c["design_count"] == 0 and c["choice_type"] == "Kit"
    prev = owner.get(f"{API}/client/preview", params={"theme": "modern"}).json()
    assert all(x["id"] != c["id"] for x in prev["categories"])
    bad = designer.post(f"{API}/studio/categories", json={"name": f"TEST_x{RUN}", "confirm_new": True, "choice_type": "Bogus"})
    assert bad.status_code == 400


def test_fields_versioning(designer):
    cid = STATE["cat"]
    c = designer.get(f"{API}/studio/categories/{cid}").json()
    v0 = c["fields_version"]
    r = designer.post(f"{API}/studio/categories/{cid}/fields", json={"label": "Width", "type": "number", "unit": "mm", "min": 100, "max": 3000, "required_quote": True})
    assert r.status_code == 200, r.text
    c = r.json()
    assert c["fields_version"] == v0 + 1
    STATE["f_width"] = next(f["id"] for f in c["fields"] if f["label"] == "Width")
    r = designer.post(f"{API}/studio/categories/{cid}/fields", json={"label": "Lit", "type": "switch"})
    STATE["f_lit"] = next(f["id"] for f in r.json()["fields"] if f["label"] == "Lit")
    r = designer.post(f"{API}/studio/categories/{cid}/fields", json={"label": "Light colour", "type": "choice", "options": ["Warm", "Cool"],
                                                                    "condition_field": STATE["f_lit"], "condition_value": "True", "internal": True})
    assert r.status_code == 200
    c = r.json()
    STATE["f_light"] = next(f["id"] for f in c["fields"] if f["label"] == "Light colour")
    assert c["fields_version"] == v0 + 3
    assert designer.post(f"{API}/studio/categories/{cid}/fields", json={"label": "Bad", "type": "choice"}).status_code == 400


# ---- uploads ----
def test_upload_and_duplicate_and_media(designer, consultant):
    data = png((10, 20, 200 - len(RUN)))
    r = designer.post(f"{API}/studio/uploads", files={"file": (f"FLI-01_hero.png", data, "image/png")}, timeout=60)
    assert r.status_code == 200, r.text
    j = r.json()
    assert "storage_path" not in json.dumps(j) and "path" not in j
    STATE["asset"] = j["asset_id"]
    r2 = designer.post(f"{API}/studio/uploads", files={"file": ("FLI-01_copy.png", data, "image/png")}, timeout=60)
    assert r2.json()["duplicate"] is True and r2.json()["duplicate_message"] == "Same file already in library"
    m = designer.get(f"{API}/media/{STATE['asset']}/original", timeout=60)
    assert m.status_code == 200 and m.content == data and m.headers["content-type"].startswith("image/png")
    assert requests.get(f"{API}/media/{STATE['asset']}/card", timeout=60).status_code == 401
    bad = designer.post(f"{API}/studio/uploads", files={"file": ("x.pdf", b"%PDF-1.4 hi", "application/pdf")}, timeout=60)
    assert bad.status_code == 400
    assert consultant.post(f"{API}/studio/uploads", files={"file": ("y.png", png((1, 2, 3)), "image/png")}, timeout=60).status_code == 403
    det = designer.get(f"{API}/studio/assets/{STATE['asset']}").json()
    assert det["meta"]["filename"] == "FLI-01_hero.png" and len(det["sha256"]) == 64 and det["rights"] == "Unknown"
    assert "variants" not in det
    r3 = designer.post(f"{API}/studio/uploads", files={"file": ("FLI-01_v2.png", png((200, 10, 10)), "image/png")}, timeout=60)
    STATE["asset2"] = r3.json()["asset_id"]


# ---- designs ----
def test_untitled_design_is_draft(designer):
    r = designer.post(f"{API}/studio/designs", json={"category_id": STATE["cat"], "views": [{"asset_id": STATE["asset"], "role": "Hero"}]})
    assert r.status_code == 200, r.text
    d = r.json()
    STATE["key"] = d["key"]
    assert d["key"].startswith("studio:") and d["status"] == "draft"
    assert d["context"]["theme"] == "modern" and d["context"]["room"] == "Living"
    assert "Width" in d["missing_required"]
    c = designer.get(f"{API}/studio/categories/{STATE['cat']}").json()
    row = next(x for x in c["designs"] if x["key"] == d["key"])
    assert "Width" in row["missing_required"]


def test_field_validation_and_conditional(designer):
    k = STATE["key"]
    r = designer.patch(f"{API}/studio/designs/{k}", json={"field_values": {STATE["f_width"]: 5000}})
    assert r.status_code == 400 and "Width must be at most 3000 mm" in err(r)
    r = designer.patch(f"{API}/studio/designs/{k}", json={"title": f"TEST Fluted {RUN}", "form": "Fluted walnut panel",
                                                         "dimension_text": "2400 x 1200", "dimension_accuracy": "Measured",
                                                         "samples": [{"ref": "S-1", "verified": False}],
                                                         "field_values": {STATE["f_width"]: 1200, STATE["f_lit"]: False, STATE["f_light"]: "Warm"}})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "unreviewed" and d["missing_required"] == []
    assert STATE["f_light"] not in d["field_values"]  # conditional field dropped when condition not met
    assert d["dimension_accuracy"] == "Measured" and d["samples"][0]["verified"] is False
    g = designer.get(f"{API}/studio/designs/{k}").json()
    assert g["title"] == f"TEST Fluted {RUN}" and g["form"] == "Fluted walnut panel"


def test_asset_rights_audience(designer):
    a = STATE["asset"]
    r = designer.patch(f"{API}/studio/assets/{a}", json={"audience": "Showroom"})
    assert r.status_code == 400 and "Rights must be confirmed before release" in err(r)
    r = designer.patch(f"{API}/studio/assets/{a}", json={"rights": "Own photo"})
    STATE["rights_only_status"] = (r.status_code, err(r) if r.status_code != 200 else "")
    if r.status_code != 200:
        r = designer.patch(f"{API}/studio/assets/{a}", json={"rights": "Own photo", "audience": "Private"})
    assert r.status_code == 200
    assert r.json()["rights"] == "Own photo"
    assert STATE["rights_only_status"][0] == 200, f"PATCH rights only fails: {STATE['rights_only_status']}"


def test_approval_roles_and_theme_isolation(designer, consultant, publisher, owner):
    k = STATE["key"]
    for s in (designer, consultant):
        r = s.post(f"{API}/library/items/{k}/approve", json={"theme": "modern"})
        assert r.status_code == 403 and "Only a publisher or the owner can approve designs" in err(r)
    r = publisher.post(f"{API}/library/items/{k}/approve", json={"theme": "modern"})
    assert r.status_code == 200, r.text
    assert r.json()["approved_themes"] == ["modern"]
    pm = owner.get(f"{API}/client/preview", params={"theme": "modern"}).json()
    cat = next((x for x in pm["categories"] if x["id"] == STATE["cat"]), None)
    assert cat and any(d["key"] == k for d in cat["designs"]) and cat["label"] == f"TEST Panels {RUN}"
    pr = owner.get(f"{API}/client/preview", params={"theme": "royal"}).json()
    assert all(d["key"] != k for x in pr["categories"] for d in x["designs"])
    # room exclusion: category placement includes only Living
    pk = owner.get(f"{API}/client/preview", params={"theme": "modern", "room": "Kitchen"}).json()
    assert all(x["id"] != STATE["cat"] for x in pk["categories"])


def test_approve_blocked_without_form(designer, publisher):
    r = designer.post(f"{API}/studio/designs", json={"category_id": STATE["cat"], "title": f"TEST noform {RUN}", "views": [{"asset_id": STATE["asset"]}]})
    k = r.json()["key"]
    STATE["key2"] = k
    rd = designer.get(f"{API}/library/items/{k}/readiness").json()["themes"]
    assert any("Add a form description first" in x for t in rd for x in t["reasons"])
    r = publisher.post(f"{API}/library/items/{k}/approve", json={"theme": "modern"})
    assert r.status_code == 400 and "Add a form description first" in err(r)


def test_legacy_sofas1_approve_then_revert(publisher):
    r = publisher.post(f"{API}/library/items/sofas:1/approve", json={"theme": "modern"})
    assert r.status_code == 200, r.text
    assert "modern" in r.json()["approved_themes"]
    u = publisher.post(f"{API}/library/items/sofas:1/unapprove", json={"theme": "modern"})
    assert u.status_code == 200


def test_replace_versions(designer):
    k = STATE["key"]
    d = designer.get(f"{API}/studio/designs/{k}").json()
    vid = d["images"][0]["view_id"]
    r = designer.post(f"{API}/studio/designs/{k}/replace", json={"view_id": vid, "asset_id": STATE["asset2"]})
    assert r.status_code == 200 and r.json()["images"][0]["pending"] == STATE["asset2"]
    r = designer.post(f"{API}/studio/designs/{k}/approve-replacement", json={"view_id": vid, "themes": ["royal"]})
    im = r.json()["images"][0]
    assert im["overrides"] == {"royal": STATE["asset2"]} and im["asset_id"] == STATE["asset"]
    r = designer.post(f"{API}/studio/designs/{k}/replace", json={"view_id": vid, "asset_id": STATE["asset2"]})
    r = designer.post(f"{API}/studio/designs/{k}/approve-replacement", json={"view_id": vid, "all_placements": True})
    im = r.json()["images"][0]
    assert im["asset_id"] == STATE["asset2"] and STATE["asset"] in im["history"]
    r = designer.post(f"{API}/studio/designs/{k}/restore-version", json={"view_id": vid, "asset_id": STATE["asset"]})
    assert r.status_code == 200 and r.json()["images"][0]["asset_id"] == STATE["asset"]
    wu = designer.get(f"{API}/studio/assets/{STATE['asset']}").json()["where_used"]
    assert any(w["key"] == k for w in wu)


def test_images_patch_focal_and_hide_public(designer, owner):
    k = STATE["key"]
    d = designer.get(f"{API}/studio/designs/{k}").json()
    ims = [{**im, "focal": {"x": 20, "y": 80}, "caption": "TEST cap", "role": "Hero"} for im in d["images"]]
    r = designer.patch(f"{API}/studio/designs/{k}", json={"images": ims, "hidden_public": True})
    assert r.status_code == 200 and r.json()["images"][0]["focal"] == {"x": 20, "y": 80}
    pm = owner.get(f"{API}/client/preview", params={"theme": "modern"}).json()
    assert all(d["key"] != k for x in pm["categories"] for d in x["designs"])
    designer.patch(f"{API}/studio/designs/{k}", json={"hidden_public": False})


def test_fixed_supply_blocks_replace(designer):
    c = designer.get(f"{API}/studio/categories/{STATE['cat']}").json()
    body = {k: c[k] for k in ("name", "parent_id", "aliases", "choice_type", "segment", "units", "placements")}
    r = designer.put(f"{API}/studio/categories/{STATE['cat']}", json={**body, "supply": "Fixed supply"})
    assert r.status_code == 200 and r.json()["supply"] == "Fixed supply"
    d = designer.get(f"{API}/studio/designs/{STATE['key']}").json()
    r = designer.post(f"{API}/studio/designs/{STATE['key']}/replace", json={"view_id": d["images"][0]["view_id"], "asset_id": STATE["asset2"]})
    assert r.status_code == 400
    designer.put(f"{API}/studio/categories/{STATE['cat']}", json={**body, "supply": "Configurable"})


def test_clone_merge_alias_retire(designer):
    r = designer.post(f"{API}/studio/categories/{STATE['cat']}/clone")
    assert r.status_code == 200
    cl = r.json()
    STATE["clone"] = cl["id"]
    assert cl["name"].startswith("Copy of")
    assert all(d["status"] == "draft" for d in cl["designs"])
    STATE["clone_state"] = cl["state"]
    r = designer.post(f"{API}/studio/categories", json={"name": f"TEST_Dup {RUN}", "confirm_new": True})
    dup = r.json()["id"]
    r = designer.post(f"{API}/studio/categories/{dup}/merge", json={"into": STATE["cat"]})
    assert r.status_code == 200 and r.json()["id"] == STATE["cat"]
    g = designer.get(f"{API}/studio/categories/{dup}").json()
    assert g["id"] == STATE["cat"] and g["resolved_from"] == dup
    imp = designer.get(f"{API}/studio/categories/{STATE['clone']}/impact").json()
    assert imp["design_count"] >= 1 and "Modern" in imp["placements"]
    assert designer.post(f"{API}/studio/categories/{STATE['clone']}/retire").status_code == 200
    assert STATE["clone_state"] == "Draft", f"cloned branch state is {STATE['clone_state']} (expected Draft copy)"


def test_tree_publish_versions(designer, consultant):
    r = designer.post(f"{API}/studio/tree/publish")
    assert r.status_code == 200
    n = r.json()["number"]
    v = designer.get(f"{API}/studio/tree/versions").json()
    assert v["current_version"] == n and v["versions"][0]["number"] == n
    assert consultant.post(f"{API}/studio/tree/publish").status_code == 403


# ---- Live Helper ----
def ask(s, msg, **kw):
    r = s.post(f"{API}/helper/ask", json={"message": msg, **kw}, stream=True, timeout=120)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    evs = [json.loads(line[6:]) for line in r.iter_lines(decode_unicode=True) if line and line.startswith("data: ")]
    return evs


def test_helper_flow(designer, owner):
    designer.delete(f"{API}/helper/messages")
    evs = ask(designer, "walnut bed")
    deltas = [e for e in evs if "delta" in e]
    done = evs[-1]
    assert done.get("done"), evs[-1]
    assert len(deltas) > 1
    assert done["cards"], done["text"]
    for c in done["cards"]:
        assert owner.get(f"{API}/library/items/{c['key']}").status_code == 200
        assert not any(k in c for k in ("cost", "supplier_cost", "field_values"))
    evs = ask(designer, "titanium underwater sofa")
    assert evs[-1]["text"] == "I couldn't find a matching design in the catalogue"
    evs = ask(designer, "walnut bed", simulate_failure=True)
    assert evs[-1].get("error") == "Live Helper is unavailable right now — try again"
    msgs = designer.get(f"{API}/helper/messages").json()["messages"]
    assert len(msgs) >= 6
    others = owner.get(f"{API}/helper/messages").json()["messages"]
    assert not any(m["text"] == "titanium underwater sofa" and m.get("at") == msgs[2].get("at") for m in others)
    assert designer.delete(f"{API}/helper/messages").status_code == 200
    assert designer.get(f"{API}/helper/messages").json()["messages"] == []


def test_zz_cleanup(designer):
    # no delete endpoint for categories/designs: retire the test category
    if STATE.get("cat"):
        assert designer.post(f"{API}/studio/categories/{STATE['cat']}/retire").status_code == 200
