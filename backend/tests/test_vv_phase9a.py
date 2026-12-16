import time

import sys
sys.path.insert(0, "/app/backend")
import pytest
from smoke_api import call, login
from p7_fixture import db


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def test_x901_usage_report_owner_only_no_blanks(tok):
    s, u = call("GET", "/research/usage", token=tok["owner"])
    assert s == 200 and u["blanks"] == [] and u["total"] >= 24
    assert all(r["status"] == "Used" or (r["status"] == "Parked" and r["reason"]) for r in u["sections"])
    assert {"designResearchQueue", "growthPolicy", "freePack", "unresolvedLinkPlan", "bedSizingFromSource"} <= {r["section"] for r in u["sections"]}
    assert call("GET", "/research/usage", token=tok["consultant"])[0] == 403


def test_x902_904_research_queue_tree(tok):
    t = call("GET", "/research/topics", token=tok["consultant"])[1]
    kinds = [x["kind"] for x in t["topics"]]
    assert t["total"] == 250 and kinds.count("source family") == 46 and kinds.count("proposed family") == 72 and kinds.count("proposed subcategory") == 132
    sofa = next(x for x in t["topics"] if x["key"] == "sofas")
    assert sofa["shot_brief"] and sofa["target10x"] == 10 * sofa["source_count"] and set(sofa["searches"]) == {"minimal", "modern", "royal"}
    tr = call("GET", "/research/tree", token=tok["consultant"])[1]
    assert len(tr["proposed"]) == 72 and all(p["state"] == "Proposed" and "Luxe" in p["briefs"] for p in tr["proposed"])
    assert tr["quota_denominators"] == 118 and tr["subcategories_placed"] == 132 and not tr["subcategories_unplaced"]
    assert all(s["counts_toward_quota"] is False for f in tr["source"] for s in f["subcategories"])
    # re-seed is idempotent
    assert db.research_topics.count_documents({}) == 250


def test_x905_discovery_only_and_import_requires_template(tok):
    d = call("GET", "/research/discovery", token=tok["consultant"])[1]
    assert len(d["links"]) == 120 and all(x["label"] == "Discovery only — open free page" and x["auto_download"] is False for x in d["links"])
    import uuid, urllib.request, json
    from smoke_api import A
    def up(fields, t):
        b = uuid.uuid4().hex
        parts = "".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
        body = parts + f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="x.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + open("/app/test_reports/cycle9a_concept1_product.png", "rb").read() + f"\r\n--{b}--\r\n".encode()
        req = urllib.request.Request(A + "/research/discovery/import", data=body, method="POST", headers={"Authorization": f"Bearer {t}", "Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "vv-smoke/1.0"})
        try:
            r = urllib.request.urlopen(req, timeout=60)
            return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    s, e = up({"creator": "A", "provider": "Pexels"}, tok["designer"])
    assert s == 400 and "landing URL" in e["error"]["message"]
    full = {"creator": "TEST creator", "provider": "Pexels", "landing_url": "https://www.pexels.com/photo/x", "licence": "Pexels licence", "evidence": "page checked", "permitted_uses": "staffReference"}
    assert up(full, tok["consultant"])[0] == 403
    s, r = up(full, tok["designer"])
    try:
        assert s == 200 and r["classification"] == "unreviewed" and r["audience"] == "Private"
        assert call("GET", f"/public/media/{r['id']}/card")[0] == 404
    finally:
        db.assets.delete_one({"id": r.get("id")})


def test_x906_907_routes_and_fit_data(tok):
    r = {x["key"]: x["targets"] for x in call("GET", "/research/routes", token=tok["consultant"])[1]["routes"]}
    assert r == {"rugs": ["SUB081", "SUB082"], "curtains": ["Curtains and blinds"], "blinds": ["Curtains and blinds"], "windowhardware": ["SUB079"], "roomjoinery": ["SUB035"]}
    f = {x["id"]: x for x in call("GET", "/research/fit-data", token=tok["consultant"])[1]["fit"]}
    assert f["beds"]["use"] == "planning only" and f["beds"]["mattress_cm"]["queen"] == [152, 198, 22] and f["bench_spec"]["label"] == "Planning only"


@pytest.mark.skipif(__import__("os").environ.get("VV_ALLOW_PAID_TESTS") != "1", reason="PAID live AI call (Universal Key) — set VV_ALLOW_PAID_TESTS=1 to run")
def test_x908_unmatched_review(tok):
    u = call("GET", "/research/unmatched", token=tok["designer"])[1]
    assert u["total"] == 80 and all(x["reason"] for x in u["images"])
    assert call("GET", "/research/unmatched", token=tok["consultant"])[0] == 403
    x = next(i for i in u["images"] if i["kind"] == "orphaned")
    before = db.assets.find_one({"id": x["asset_id"]}, {"_id": 0, "meta": 1})["meta"]
    try:
        s, sug = call("POST", f"/research/unmatched/{x['asset_id']}/suggest", token=tok["designer"])
        assert s == 200 and "reason" in sug
        assert call("POST", f"/research/unmatched/{x['asset_id']}/decision", {"accept": False}, tok["designer"])[1]["decision"]["accepted"] is False
        assert call("POST", f"/research/unmatched/{x['asset_id']}/decision", {"accept": True, "item_id": "nope"}, tok["designer"])[0] == 400
    finally:
        db.assets.update_one({"id": x["asset_id"]}, {"$set": {"meta": before}})


def test_x910_targets(tok):
    f = call("GET", "/growth/targets", token=tok["consultant"])[1]["families"]
    assert len(f) == 46 and all(r["gap"] == max(0, r["target10x"] - r["baseline"] - r["approved"]) for r in f)


def test_x912_count_once_guard():
    # QA1 (isolation): the app's Motor client binds to the first event loop in a worker; run the guard in its own process
    import json
    import subprocess
    c = db.concepts.find_one({}, {"_id": 0, "family": 1, "name": 1, "form": 1, "mechanism": 1})
    code = ("import asyncio, json, sys; sys.path.insert(0, '/app/backend'); from dotenv import load_dotenv; load_dotenv('/app/backend/.env'); import growth\n"
            "c = json.loads(sys.argv[1])\n"
            "async def go():\n"
            "    return [await growth.guard(c['family'], {'name': 'Another ' + c['name'], 'form': c['form'], 'mechanism': c['mechanism']}),\n"
            "            await growth.guard(c['family'], {'name': 'Hanging pod chair', 'form': 'suspended pod', 'mechanism': 'ceiling hook swivel'})]\n"
            "print(json.dumps(asyncio.run(go())))")
    p = subprocess.run(["python3", "-c", code, json.dumps(c)], capture_output=True, text=True, timeout=120, cwd="/app/backend")
    dup, new = json.loads(p.stdout.strip().splitlines()[-1])
    assert dup and dup.startswith("Duplicate — count once") and new is None


def test_x913_916_concepts_waves_caps_and_balance_pause(tok):
    c = db.concepts.find_one({"images.1": {"$exists": True}}, {"_id": 0})
    assert c and {i["kind"] for i in c["images"]} == {"product", "room"} and all(i["label"] == "AI concept — VV Interio" for i in c["images"])
    a = db.assets.find_one({"id": c["images"][0]["asset_id"]}, {"_id": 0, "audience": 1})
    assert a["audience"] == "Private" and call("GET", f"/public/media/{c['images'][0]['asset_id']}/card")[0] == 404
    assert call("PATCH", "/growth/settings", {"preapproval": False}, tok["designer"])[0] == 403
    assert call("POST", "/growth/waves", {"families": ["sofas"], "level": "modern"}, tok["consultant"])[0] == 403
    import json, urllib.request
    from smoke_api import A
    req = urllib.request.Request(A + "/growth/waves", data=json.dumps({"families": ["sofas"], "level": "minimal", "per_family": 1, "cap": 1}).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {tok['designer']}", "Content-Type": "application/json", "X-VV-Force-Balance-Exhausted": "1", "User-Agent": "vv-smoke/1.0"})
    w = json.loads(urllib.request.urlopen(req, timeout=60).read())
    for _ in range(60):
        cur = db.growth_waves.find_one({"id": w["id"]}, {"_id": 0})
        if cur["status"] != "running":
            break
        time.sleep(2)
    assert cur["status"] == "paused" and cur["message"] == "Paused — add Universal Key balance (Profile → Universal Key → Add balance)" and cur["images"] == 0
    assert not db.concepts.find_one({"wave": w["id"]})
    db.growth_waves.delete_one({"id": w["id"]})


def test_x914_review_level_only(tok):
    c = db.concepts.find_one({"status": "review"}, {"_id": 0}) or db.concepts.find_one({}, {"_id": 0})
    before = {k: c.get(k) for k in ("approved_levels", "status", "approved_by", "approval_label")}
    try:
        assert call("PATCH", f"/growth/concepts/{c['id']}", {"level": c["level"], "approved": True}, tok["consultant"])[0] == 403
        r = call("PATCH", f"/growth/concepts/{c['id']}", {"level": c["level"], "approved": True}, tok["designer"])[1]
        assert r["approved_levels"] == [c["level"]] and r["status"] == "approved"
        r = call("PATCH", f"/growth/concepts/{c['id']}", {"level": c["level"], "approved": False}, tok["designer"])[1]
        assert r["approved_levels"] == [] and r["status"] == "rejected"
    finally:
        db.concepts.update_one({"id": c["id"]}, {"$set": before})


def test_x915_dashboard(tok):
    d = call("GET", "/growth/dashboard", token=tok["consultant"])[1]
    assert d["goal10x"] == 15360 and d["stretch20x"] == 30720 and d["baseline"] == 1536 and d["total_unique"] >= 1536 and len(d["families"]) == 46
    assert {"images_generated", "rejects", "duplicates_caught", "waves", "settings"} <= set(d)


def test_x917_cc0_official_api_only(tok):
    assert call("POST", "/research/cc0/import", {"source": "pexels", "query": "sofa"}, tok["designer"])[0] == 400
    s, r = call("POST", "/research/cc0/import", {"source": "ambientcg", "query": "wood", "limit": 1}, tok["designer"])
    assert s == 200
    try:
        assert r["imported"] >= 1
        for x in r["items"]:
            assert x["licence"] in ("cc0", "pdm") and x["landing_url"] and x["status"] == "In review"
            assert db.assets.find_one({"id": x["asset_id"]}, {"_id": 0, "audience": 1})["audience"] == "Private"
    finally:
        for x in r.get("items", []):
            db.assets.delete_one({"id": x["asset_id"]})
            db.cc0_imports.delete_one({"id": x["id"]})
