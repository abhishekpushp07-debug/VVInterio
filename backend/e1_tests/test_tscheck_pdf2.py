# PDF2: catalogue PDFs → products / patterns (REQ-1750..1759) on a tscheck project; real PDF1 worker, generated catalogues; AI only with a fake caller (never real).
import asyncio
import os
import re
import sys
import time
import uuid

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import client_for
from pdf2_catalogue import catalogue, scanned

load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
TMP = "/tmp/pdf2_tests"


@pytest.fixture(scope="module")
def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def ctx(owner, mdb):
    os.makedirs(TMP, exist_ok=True)
    cat, scan = catalogue(f"{TMP}/cat14.pdf", 14), scanned(f"{TMP}/scan3.pdf", 3)
    p = owner.post("/vv/projects", json={"name": f"tscheck PDF2 {uuid.uuid4().hex[:6]}"}).json()
    sid = p["project"]["id"]
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    owner.post(f"/vv/towers/{aq}/paste", json={"text": "101\n102"})
    fl = {x["code"]: x["id"] for f in owner.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = owner.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = owner.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n} for n in m["suggestions"]]}).json()
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    cats = {c["name"]: c["id"] for c in owner.post(f"/vv/models/{m['id']}/spaces/{sp['Living room']}/categories", json={"names": ["Sofa", "TV cabinet"]}).json()["categories"]}
    yield {"sid": sid, "mid": m["id"], "sp": sp, "cats": cats, "cat": cat, "scan": scan, "jobs": {}}
    jids = [j["id"] for j in mdb.pdf_jobs.find({"site_id": sid})]
    aids = [a for x in mdb.vv_items.find({"site_id": sid}, {"asset_id": 1}) for a in [x.get("asset_id")] if a]
    mdb.assets.delete_many({"id": {"$in": aids}, "source": {"$in": ["prod1", "pat1"]}})
    mdb.pdf_candidates.delete_many({"job_id": {"$in": jids}})
    mdb.pdf2_pages.delete_many({"job_id": {"$in": jids}})
    mdb.ai_calls.delete_many({"kind": "pdf_ai", "job_id": {"$in": jids}, "mock": True})
    for c in ("pdf_jobs", "vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models"):
        mdb[c].delete_many({"site_id": sid})
    mdb.sites.delete_one({"id": sid, "test_only": True})


def upload(owner, ctx, path, target, space, cat=""):
    with open(path, "rb") as f:
        r = owner.post(f"/vv/models/{ctx['mid']}/pdfs", data={"target": target, "space_id": ctx["sp"][space], "cat_id": cat}, files={"file": (os.path.basename(path), f, "application/pdf")})
    assert r.status_code == 200, r.text
    return r.json()


def wait(owner, jid, s=240):
    for _ in range(s):
        r = owner.get(f"/vv/pdfs/{jid}").json()
        if r["job"]["status"] in ("done", "failed"):
            assert r["job"]["status"] == "done", r["job"]
            return r
        time.sleep(1)
    raise AssertionError("PDF not read in time")


def cards(r):
    return [c for g in r["pages"] for c in g["candidates"] if c["kind"] == "embedded"]


def test_free_processor_pure():  # REQ-1751/1757
    import pdf2_text as t
    assert t.size_of("W 2100 × D 900 × H 850 mm") == {"w": 210.0, "d": 90.0, "h": 85.0}
    assert t.size_of("210 x 90 cm") == {"w": 210.0, "d": 90.0} and t.size_of("Size 72 × 36 in") == {"w": 182.9, "d": 91.4}
    assert t.size_of("₹ 45,000") is None and t.size_of("Call 98765 43210") is None
    for price in ("₹ 45,000", "MRP Rs. 52,000/-", "Price: 12,500", "Rs 9999", "45,000"):
        assert not re.search(r"\d", t.no_prices(price)), price
    assert t.singular("Sofas") == "Sofa" and t.singular("TV cabinets") == "TV cabinet" and t.singular("Benches") == "Bench" and t.singular("Accessories") == "Accessory"
    idx = t.index_map({2: ["Contents", "Sofas .......... 3–8", "TV cabinets ...... 9–12", "About us 13"]})
    assert idx[3] == idx[8] == "Sofa" and idx[9] == "TV cabinet" and 2 not in idx


def test_sort_catalogue_suggestions(ctx, owner):  # REQ-1750/1751/1752 (JRN-1320/1321)
    j = upload(owner, ctx, ctx["cat"], "sort", "Living room")
    assert j["status"] == "queued" and j["pages"] == 14 and "Sort into categories" in j["into"]
    r = wait(owner, j["id"])
    ctx["jobs"]["sort"] = j["id"]
    cs = cards(r)
    assert len(cs) == 18  # 9 product pages × 2
    sofa = [c for c in cs if c["pick"]["category"] == "Sofa"]
    assert sofa and all(c["suggested"]["from"] == "index" for c in sofa)
    first = next(c for c in cs if c["page"] == 3 and c["pick"]["name"] and c["pick"]["name"].endswith("3a"))
    assert first["pick"]["size"] == {"w": 210.0, "d": 90.0, "h": 85.0} and first["pick"]["size_ft"] == "6′10¾″ × 2′11½″ × 2′9½″"
    filtered = [c["reason"] for g in r["pages"] for c in g["filtered"]]
    assert any(x.startswith("Repeats on") for x in filtered)  # the logo on every page
    assert {x["category"] for x in r["by_category"]} >= {"Sofa", "TV cabinet", "Wardrobe"}
    assert r["pages"][0]["page"] <= r["pages"][-1]["page"]


def test_no_prices_anywhere(ctx, owner, mdb):  # REQ-1757 (JRN-1326)
    jid = ctx["jobs"]["sort"]
    words = " ".join(p["words"] for p in mdb.pdf2_pages.find({"job_id": jid}))
    assert "45,000" not in words and "52,000" not in words and "₹" not in words
    blob = str(owner.get(f"/vv/pdfs/{jid}").json())
    assert "45,000" not in blob and "₹" not in blob


def test_add_products_once_dup_and_limit(ctx, owner, mdb):  # REQ-1753 (JRN-1322)
    jid = ctx["jobs"]["sort"]
    r = owner.get(f"/vv/pdfs/{jid}").json()
    sofa = [c for c in cards(r) if c["pick"]["category"] == "Sofa"]
    p = owner.patch(f"/vv/pdfs/candidates/{sofa[0]['id']}", json={"name": "Aria 3-seater (fixed)"}).json()
    assert p["pick"]["name"] == "Aria 3-seater (fixed)"
    assert owner.post(f"/spec-pdf/candidates/{sofa[1]['id']}/crop", json={"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.8}).status_code == 200
    out = owner.post(f"/vv/pdfs/{jid}/add", json={"ids": [c["id"] for c in sofa]}).json()
    assert out["added"] == len(sofa) and out["as"] == "products" and not out["refused"]
    items = list(mdb.vv_items.find({"cat_id": ctx["cats"]["Sofa"], "deleted_at": None}, {"_id": 0}))
    assert len(items) == len(sofa) and any(x["name"] == "Aria 3-seater (fixed)" for x in items)
    assert all(re.fullmatch(r"cat14\.pdf · p\.\d+", x["from_pdf"]) for x in items) and all("price" not in x for x in items)
    assert any(x["w"] == 210.0 and x["h"] == 85.0 for x in items)
    again = owner.post(f"/vv/pdfs/{jid}/add", json={"ids": [sofa[0]["id"]]}).json()
    assert again["added"] == 0 and again["refused"][0]["reason"] == "Already added"
    tv = [c for c in cards(r) if c["pick"]["category"] == "TV cabinet"]
    owner.post(f"/vv/pdfs/{jid}/assign", json={"ids": [tv[0]["id"]], "category": "Centre table"})
    out = owner.post(f"/vv/pdfs/{jid}/add", json={"ids": [tv[0]["id"]]}).json()
    assert out["added"] == 1 and mdb.vv_categories.find_one({"owner_id": ctx["mid"], "name": "Centre table", "deleted_at": None})  # created in Living room
    # a second PDF with the same pictures → 'Already in Sofa'; then the 100 limit
    j2 = upload(owner, ctx, ctx["cat"], "products", "Living room", ctx["cats"]["Sofa"])
    r2 = wait(owner, j2["id"])
    same = [c["id"] for c in cards(r2) if c["page"] == 3]  # p.3 = Sofas: one picture added as is before (duplicate), one added cropped (different picture)
    dup = owner.post(f"/vv/pdfs/{j2['id']}/add", json={"ids": same}).json()
    assert dup["added"] == 1 and [x["reason"] for x in dup["refused"]] == ["Already in Sofa"]
    raw = mdb.vv_categories.find_one({"id": ctx["cats"]["Sofa"]}, {"_id": 0})
    have = mdb.vv_items.count_documents({"cat_id": raw["id"], "deleted_at": None, "archived_at": None})
    mdb.vv_items.insert_many([{"id": uuid.uuid4().hex, "kind": "product", "owner_kind": "model", "owner_id": ctx["mid"], "space_id": raw["space_id"], "space_key": raw["space_key"],
                               "cat_id": raw["id"], "cat_key": raw["cat_key"], "site_id": ctx["sid"], "asset_id": "tscheck", "sha": uuid.uuid4().hex, "order": 500 + i,
                               "hidden_units": [], "archived_at": None, "deleted_at": None} for i in range(99 - have)])
    rest = [c["id"] for c in cards(r2) if c["page"] in (5, 6, 7, 8)][:3]
    out = owner.post(f"/vv/pdfs/{j2['id']}/add", json={"ids": rest}).json()
    assert out["added"] == 1 and [x["reason"] for x in out["refused"]] == ["Sofa already has 100 products"] * 2
    st = {c["id"]: c["status"] for c in cards(owner.get(f"/vv/pdfs/{j2['id']}").json())}
    assert sum(st[i] == "added" for i in rest) == 1 and sum(st[i] == "candidate" for i in rest) == 2


def test_undo_reopens_pdf_pictures(ctx, owner):  # iteration_98: Undo of a PDF add lets those pictures be added again
    jid = ctx["jobs"]["sort"]
    row = next(c for c in owner.get(f"/vv/projects/{ctx['sid']}/changes").json()["changes"] if c["text"].startswith("Centre table: 1 product added from cat14.pdf") and c["can_undo"])
    assert "1 products removed" in owner.post(f"/vv/changes/{row['id']}/undo").json()["message"]
    back = [c for c in cards(owner.get(f"/vv/pdfs/{jid}").json()) if c["pick"]["category"] == "Centre table" and c["status"] == "candidate"]
    assert back and back[0]["item_id"] is None
    assert owner.post(f"/vv/pdfs/{jid}/add", json={"ids": [back[0]["id"]]}).json()["added"] == 1
    m = owner.get(f"/vv/models/{ctx['mid']}").json()
    assert any(c["text"].startswith("Centre table: 1 product added") and c["can_undo"] for c in m["changes"])  # model page lists (and can undo) it


def test_patterns_target_and_limit(ctx, owner, mdb):  # REQ-1753 (JRN-1323)
    j = upload(owner, ctx, ctx["cat"], "patterns", "Kitchen")
    r = wait(owner, j["id"])
    ids = [c["id"] for c in cards(r)]
    out = owner.post(f"/vv/pdfs/{j['id']}/add", json={"ids": ids[:3]}).json()
    assert out["added"] == 3 and out["as"] == "patterns"
    pats = list(mdb.vv_items.find({"kind": "pattern", "owner_id": ctx["mid"], "space_id": ctx["sp"]["Kitchen"], "deleted_at": None}, {"_id": 0}))
    assert len(pats) == 3 and all(x["from_pdf"].startswith("cat14.pdf · p.") for x in pats)
    out = owner.post(f"/vv/pdfs/{j['id']}/add", json={"ids": ids[3:12]}).json()
    assert out["added"] == 7 and [x["reason"] for x in out["refused"]] == ["Kitchen already has 10 patterns"] * 2


def test_view_only_roles(ctx):  # REQ-1758 (JRN-1327)
    for who in ("consultant@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(who)
        jid = ctx["jobs"]["sort"]
        assert c.get(f"/vv/models/{ctx['mid']}/pdfs").status_code == 403
        assert c.get(f"/vv/pdfs/{jid}").status_code == 403 and c.get(f"/vv/pdfs/{jid}/ai").status_code == 403
        assert c.post(f"/vv/pdfs/{jid}/add", json={"ids": ["x"]}).status_code == 403
        with open(ctx["scan"], "rb") as f:
            assert c.post(f"/vv/models/{ctx['mid']}/pdfs", data={"target": "sort", "space_id": ctx["sp"]["Living room"]}, files={"file": ("s.pdf", f, "application/pdf")}).status_code == 403


def test_ai_estimate_then_mocked_run_and_cap(ctx, owner, mdb):  # REQ-1754/1755/1756 (JRN-1324/1325) — fake caller only
    j = upload(owner, ctx, ctx["scan"], "sort", "Living room")
    wait(owner, j["id"])
    e = owner.get(f"/vv/pdfs/{j['id']}/ai").json()
    assert e["estimate"]["calls"] >= 1 and e["estimate"]["scanned_batches"] >= 1 and 0 < e["estimate"]["dollars"] < 0.5 and e["state"] is None
    assert mdb.ai_calls.count_documents({"kind": "pdf_ai", "job_id": j["id"]}) == 0  # estimate never calls
    big = ctx["jobs"]["sort"]
    import pdf2_ai
    seen = []

    async def fake(text, images):
        seen.append((len(text), len(images)))
        ids = re.findall(r"pc-[0-9a-f]{12}", text)
        return '{"items": [' + ",".join(f'{{"id": "{i}", "category": "Sofa", "name": "AI sofa", "size_cm": [200, 90, 80], "price": 45000}}' for i in ids) + "]}"

    async def go():
        with pytest.raises(RuntimeError):
            await pdf2_ai.real_call("x", [])  # never from tests
        a = await pdf2_ai.run(j["id"], {"name": "tscheck"}, call=fake)
        pdf2_ai.TEXT_BATCH = 2  # several batches on the small test PDF, so the cap stops after the first
        plan = pdf2_ai.batches(*await pdf2_ai.material(big), await pdf2_ai.allowed_for(await pdf2_ai.db.pdf_jobs.find_one({"id": big})))
        assert len(plan) >= 2
        one = plan[0]["est"]
        b = await pdf2_ai.run(big, {"name": "tscheck"}, call=fake, cap=one * 1.5)
        return a, b, one
    loop = pdf2_ai.db.client.get_io_loop()  # Motor stays bound to the first loop used in this process
    a, b, one = asyncio.run(go()) if loop.is_closed() else loop.run_until_complete(go())
    assert a["status"] == "done" and a["calls"] >= 1 and a["pictures"] >= 1 and all(n <= 4 for _, n in seen[:a["calls"]])
    assert b["status"] == "stopped" and b["calls"] == 1 and b["message"] == f"Stopped at ${one * 1.5:.2f} for this PDF"
    assert b["spent"] <= one * 1.5
    r = owner.get(f"/vv/pdfs/{j['id']}").json()
    ai = [c["ai"] for c in cards(r) if c["ai"]]
    assert ai and ai[0]["category"] == "Sofa" and "price" not in ai[0]
    led = list(mdb.ai_calls.find({"kind": "pdf_ai", "job_id": {"$in": [j["id"], big]}}, {"_id": 0}))
    assert led and all(x["mock"] is True and x["cost_usd"] <= 0.5 for x in led)
    assert owner.post(f"/vv/pdfs/{j['id']}/assign", json={"ids": [c["id"] for c in cards(r)], "use_ai": True}).json()["updated"] >= 1


def test_pdf1_specific_flow_still_routes(owner):  # REQ-1759: PDF1 routes untouched (its own suites run separately)
    spec = owner.get("/openapi.json").json()["paths"]
    assert "/api/spec-pdf/{kind}/{pid}" in spec and "/api/spec-pdf/jobs/{jid}/add" in spec and "/api/vv/pdfs/{jid}/ai/run" in spec
