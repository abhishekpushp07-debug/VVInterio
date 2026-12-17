# Iteration 20 — Cycle 9A supplementary checks (usage exact rows, tree briefs, import messages, two-device 409, CC0 fresh import + cleanup, balance-pause wave cleanup)
import json
import time
import uuid
import urllib.request

import sys
sys.path.insert(0, "/app/backend")
import pytest
from smoke_api import A, call, login
from p7_fixture import db, fixture, op

SFX = str(int(time.time()) % 100000).zfill(5)


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


# Usage report: 24 rows, zero blanks, every section of the source JSON covered
def test_usage_24_rows_all_sections(tok):
    u = call("GET", "/research/usage", token=tok["owner"])[1]
    src = json.load(open(next((p for p in (f"/app/.vv_local/vv_source/VV_Interior_V3_Build_Data.json", f"/opt/vv_source/VV_Interior_V3_Build_Data.json") if __import__("os").path.exists(p)), f"/opt/vv_source/VV_Interior_V3_Build_Data.json")))
    assert u["total"] == 24 == len(src)
    assert {r["section"] for r in u["sections"]} == set(src)
    assert all(r["where"] and r["status"] in ("Used", "Parked") for r in u["sections"])
    for r in u["sections"]:
        if r["status"] == "Parked":
            assert r["reason"]
    for role in ("consultant", "designer"):
        assert call("GET", "/research/usage", token=tok[role])[0] == 403


# Topics/tree/discovery counts
def test_tree_briefs_keys(tok):
    tr = call("GET", "/research/tree", token=tok["designer"])[1]
    assert all(set(p["briefs"]) == {"Minimal", "Modern", "Luxe"} for p in tr["proposed"])
    assert sum(1 for p in tr["proposed"] if p["briefs"]["Luxe"]) >= 60
    d = call("GET", "/research/discovery", token=tok["designer"])[1]
    assert d["label"] == "Discovery only — open free page" and d["topic_searches"] > 0
    t = call("GET", "/research/topics", token=tok["designer"])[1]
    free = [f for x in t["topics"] for s in x.get("searches", {}).values() for f in s["free"]] + [f for x in t["topics"] for f in x.get("quick_search", [])]
    assert free and all(f["label"] == "Discovery only — open free page" for f in free)


def _up(fields, t):
    b = uuid.uuid4().hex
    parts = "".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
    body = parts + f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="x.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + open("/app/test_reports/cycle9a_concept1_product.png", "rb").read() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(A + "/research/discovery/import", data=body, method="POST", headers={"Authorization": f"Bearer {t}", "Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "vv-smoke/1.0"})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# Discovery import: no fields → 400 message lists all fields; bad URL → 400; owner allowed
def test_discovery_import_messages(tok):
    s, e = _up({}, tok["designer"])
    assert s == 400 and e["error"]["message"].startswith("Asset review template incomplete: ")
    for k in ("creator", "provider", "landing URL", "licence", "evidence", "permitted uses"):
        assert k in e["error"]["message"]
    full = {"creator": "TEST c", "provider": "P", "landing_url": "ftp://x", "licence": "L", "evidence": "E", "permitted_uses": "U"}
    assert _up(full, tok["designer"])[0] == 400
    full["landing_url"] = "https://example.com/p"
    s, r = _up(full, tok["owner"])
    try:
        assert s == 200 and r["classification"] == "unreviewed" and r["audience"] == "Private"
        a = db.assets.find_one({"id": r["id"]}, {"_id": 0, "rights": 1, "review": 1})
        assert a["rights"] == "Unreviewed" and a["review"]["landingURL"] == "https://example.com/p"
    finally:
        db.assets.delete_one({"id": r.get("id")})


# Unmatched: decision without suggestion/item → 400; reject works; restore
def test_unmatched_decision_no_paid(tok):
    u = call("GET", "/research/unmatched", token=tok["designer"])[1]
    x = u["images"][1]
    before = db.assets.find_one({"id": x["asset_id"]}, {"_id": 0, "meta": 1})["meta"]
    try:
        assert call("POST", f"/research/unmatched/{x['asset_id']}/decision", {"accept": True, "item_id": "nope"}, tok["designer"])[0] == 400
        r = call("POST", f"/research/unmatched/{x['asset_id']}/decision", {"accept": False}, tok["designer"])
        assert r[0] == 200 and r[1]["decision"]["accepted"] is False and r[1]["decision"]["item_id"] is None
        assert call("POST", f"/research/unmatched/{x['asset_id']}/decision", {"accept": False}, tok["consultant"])[0] == 403
        assert call("POST", "/research/unmatched/nope/decision", {"accept": False}, tok["designer"])[0] == 404
    finally:
        db.assets.update_one({"id": x["asset_id"]}, {"$set": {"meta": before}})


# Growth: settings access, queue access, targets gap
def test_growth_access(tok):
    assert call("PATCH", "/growth/settings", {"preapproval": True}, tok["designer"])[0] == 403
    assert call("PATCH", "/growth/settings", {"preapproval": True}, tok["consultant"])[0] == 403
    s = call("GET", "/growth/settings", token=tok["owner"])[1]
    assert s["preapproval"] in (True, False) and "daily_image_cap" in s
    assert call("GET", "/growth/queue", token=tok["consultant"])[0] == 403
    q = call("GET", "/growth/queue", token=tok["designer"])[1]["concepts"]
    assert len(q) >= 2 and all(i["label"] == "AI concept — VV Interio" for c in q for i in c.get("images", []))
    assert call("PATCH", "/growth/concepts/nope", {"level": "minimal", "approved": True}, tok["designer"])[0] == 404
    c = q[0]
    assert call("PATCH", f"/growth/concepts/{c['id']}", {"level": "bogus", "approved": True}, tok["designer"])[0] == 400
    assert call("POST", "/growth/waves", {"families": ["nope"], "level": "minimal"}, tok["designer"])[0] == 400
    assert call("POST", "/growth/waves", {"families": ["sofas"], "level": "luxe"}, tok["designer"])[0] == 400


# CC0: polyhaven / openverse invalid source; ambientcg fresh query imports private In review items, then cleanup
def test_cc0_fresh_and_cleanup(tok):
    assert call("POST", "/research/cc0/import", {"source": "unsplash"}, tok["designer"])[0] == 400
    assert call("POST", "/research/cc0/import", {"source": "ambientcg", "query": "wood"}, tok["consultant"])[0] == 403
    s, r = call("POST", "/research/cc0/import", {"source": "ambientcg", "query": "marble", "limit": 2}, tok["designer"])
    try:
        assert s == 200
        print("cc0 imported", r["imported"])
        for x in r["items"]:
            assert x["licence"] == "cc0" and x["landing_url"].startswith("https://ambientcg.com/") and x["status"] == "In review"
            a = db.assets.find_one({"id": x["asset_id"]}, {"_id": 0, "audience": 1, "classification": 1})
            assert a["audience"] == "Private" and a["classification"] == "in review"
    finally:
        for x in r.get("items", []):
            db.assets.delete_one({"id": x["asset_id"]})
            db.cc0_imports.delete_one({"id": x["id"]})


# Two-device conflict: a stale version still gets 409
def test_two_device_stale_409(tok):
    C = tok["consultant"]
    f = fixture(C, "TEST P9 Conflict", "91" + SFX + "843", swaps=0, extra=False)
    try:
        v = call("GET", f"/families/{f['id']}/customise", token=C)[1]["version"]
        assert call("PATCH", f"/families/{f['id']}/selection", {"version": v, "op": "board_flat", "value": db.boards.find_one({"type": "editorial"})["code"]}, C)[0] == 200
        s, _ = call("PATCH", f"/families/{f['id']}/selection", {"version": v, "op": "board_undo"}, C)
        assert s == 409
    finally:
        db.projects.delete_one({"id": f["id"]})
