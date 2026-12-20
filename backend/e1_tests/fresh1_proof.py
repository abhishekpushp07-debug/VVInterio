"""FRESH1 proof — ONLY on the throwaway Mongo (127.0.0.1:27019 / fresh_proof, a copy of preview). Never the preview or real database.
Run: python e1_tests/fresh1_proof.py > /tmp/fresh1_proof.log"""
import asyncio
import hashlib
import json
import os
import sys
import time

os.environ["MONGO_URL"], os.environ["DB_NAME"] = "mongodb://127.0.0.1:27019", "fresh_proof"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import dotenv_values  # noqa: E402

for k, v in dotenv_values(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")).items():
    if k not in ("MONGO_URL", "DB_NAME"):
        os.environ.setdefault(k, v)
import bson  # noqa: E402
import httpx  # noqa: E402
from pymongo import MongoClient  # noqa: E402

assert os.environ["MONGO_URL"].endswith(":27019") and os.environ["DB_NAME"] == "fresh_proof"
raw = MongoClient(os.environ["MONGO_URL"])["fresh_proof"]
assert raw.sites.count_documents({}) > 0, "throwaway copy missing"
SKIP = {"fresh_start_runs", "boot_meta"}
VV = "ffc6b02ece33"  # the uitest VVC1 society stands in for the real Veena Vatika on this copy
LIB = ["layouts", "layout_revs", "packages", "package_revs", "fit_cards", "fit_layouts", "fit_kits", "look_films", "boards", "room_styles", "pictures", "eng0_pictures",
       "items", "vv_items", "vv_categories", "hj_items", "guides", "tours", "films", "store_files", "assets", "spec_items", "plan_files", "pdf_jobs", "themes", "tags", "tag_usage", "categories"]


def say(*a):
    print(*a, flush=True)


def snapshot():
    return {c: {d["_id"]: hashlib.sha1(bson.encode(d)).hexdigest() for d in raw[c].find({})} for c in raw.list_collection_names() if c not in SKIP}


async def main():
    raw.sites.update_one({"id": VV}, {"$set": {"name": "Veena Vatika", "test_only": False}})
    raw.paid_ai_switch.update_many({}, {"$set": {"on": False}})
    from server import app
    t = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=t, base_url="http://localhost/api", timeout=300) as c:
        tok = (await c.post("/auth/login", json={"email": "owner@vvinterio.test", "password": os.environ["SEED_STAFF_PASSWORD"]})).json()["token"]
        c.headers["Authorization"] = f"Bearer {tok}"
        cons = (await c.post("/auth/login", json={"email": "consultant@vvinterio.test", "password": os.environ["SEED_STAFF_PASSWORD"]})).json()["token"]
        r = await c.get("/fresh-start", headers={"Authorization": f"Bearer {cons}"})
        say("consultant → /fresh-start:", r.status_code)
        r = await c.post("/fresh-start/run", json={"groups": ["demo"], "societies": [], "phrase": "FRESH START"}, headers={"Authorization": f"Bearer {cons}"})
        say("consultant → run:", r.status_code)

        async def flow(tag):
            taken = {x["unit_id"] for f in raw.projects.find({"flats": {"$ne": []}}, {"flats": 1}) for x in f.get("flats") or []}
            unit = next(u for u in raw.units.find({"site_id": VV, "model_id": {"$ne": None}}, {"_id": 0, "id": 1, "model_id": 1, "label": 1}) if u["id"] not in taken)
            mob = "9" + str(int(time.time() * 1000))[-9:]
            r = await c.post(f"/vv/projects/{VV}/customers", json={"name": f"Fresh proof {tag}", "mobile": mob, "unit_id": unit["id"]})
            assert r.status_code == 200, r.text[:300]
            fid = r.json().get("id") or r.json()["customer"]["id"]
            r = await c.post(f"/vv/customers/{fid}/present", json={"unit_id": unit["id"]})
            assert r.status_code == 200, r.text[:300]
            sid = r.json()["id"]
            out = {"flat": unit["label"]}
            for tab in ["designs", "inspiration", "vibe", "rooms", "colours"]:
                r = await c.get(f"/card1/{sid}/cards/{tab}")
                out[tab] = len(r.json().get("cards") or []) if r.status_code == 200 else r.status_code
            r = await c.get(f"/card1/{sid}/woa")
            out["woa_groups"] = len(r.json().get("groups") or []) if r.status_code == 200 else r.status_code
            r = await c.get(f"/hj3/{sid}/store", params={"room": "whole"})
            out["jewels"] = len(r.json().get("items") or []) if r.status_code == 200 else r.status_code
            for m in raw.models.find({"site_id": VV}, {"_id": 0, "id": 1, "name": 1}):
                r = await c.get(f"/vv/models/{m['id']}/indesign-type")
                j = r.json() if r.status_code == 200 else {}
                out[f"indesign:{m['name']}"] = [j.get("label"), len(j.get("options") or [])]
                if j.get("layout_id"):
                    out[f"designs_of_type:{j.get('label')}"] = raw.packages.count_documents({"layout_id": j["layout_id"], "active_rev": {"$ne": None}})
            opts = j.get("options") or []
            out["designs_per_type_total"] = sum(raw.packages.count_documents({"layout_id": o["id"], "active_rev": {"$ne": None}}) for o in opts)
            out["type_labels"] = sorted(o["name"] for o in opts)[:3] + [f"… {len(opts)} types"]
            for path in ["fit", "inspiration", "colours"]:
                r = await c.get(f"/families/{fid}/{path}")
                out[f"family_{path}"] = r.status_code
            cards = (await c.get(f"/card1/{sid}/cards/designs")).json().get("cards") or []
            if cards:
                k = cards[0]
                r = await c.post(f"/card1/{sid}/heart", json={**{kk: k.get(kk) for kk in ("key", "kind", "title", "asset_id", "img") if k.get(kk) is not None}, "whole": True})
                out["heart"] = r.status_code if r.status_code == 200 else (r.status_code, r.text[:160])
                out["hearts_listed"] = len((await c.get(f"/vv/customers/{fid}/hearts")).json().get("hearts") or [])
            out["book"] = (await c.get(f"/book2/{sid}/book")).status_code
            r = await c.get(f"/book2/{sid}/draft.pdf")
            out["draft_pdf"] = (r.status_code, r.headers.get("content-type"))
            out["end"] = (await c.post(f"/present/{sid}/end")).status_code
            out["meetings"] = len((await c.get(f"/vv/customers/{fid}/meetings")).json().get("meetings") or [])
            return out

        before_flow = await flow("before")
        say("BEFORE flow:", json.dumps(before_flow, default=str))
        lib_before = {x: raw[x].count_documents({"scope": {"$ne": "family"}} if x == "plan_files" else {}) for x in LIB}  # family-scoped plan uploads are customer data
        pv = (await c.get("/fresh-start")).json()
        say("PREVIEW groups:", [(g["key"], g["count"], g["default"]) for g in pv["groups"]])
        say("PREVIEW societies ticked:", sum(s["default"] for s in pv["societies"]), "of", len(pv["societies"]),
            "| kept/locked:", [(s["name"], s["reason"]) for s in pv["societies"] if s["locked"] or not s["default"]])
        say("PREVIEW society keeps library:", [(s["name"], s["library"]) for s in pv["societies"] if s["keeps_library"]][:12])
        say("PREVIEW kept:", [(k["label"], k["count"]) for k in pv["kept"]])
        say("snapshot…")
        t0 = time.time()
        snap = snapshot()
        say("snapshot", sum(len(v) for v in snap.values()), "docs in", len(snap), "collections,", round(time.time() - t0), "s")
        r = await c.post("/fresh-start/run", json={"groups": ["customers", "demo"], "societies": [s["id"] for s in pv["societies"] if s["default"]], "phrase": "nope"})
        say("wrong phrase:", r.status_code)
        r = await c.post("/fresh-start/run", json={"groups": [], "societies": [VV], "phrase": "FRESH START"})
        say("locked VV society:", r.status_code)
        r = await c.post("/fresh-start/run", json={"groups": [g["key"] for g in pv["groups"] if g["default"]], "societies": [s["id"] for s in pv["societies"] if s["default"]], "phrase": "FRESH START"})
        assert r.status_code == 200, r.text[:300]
        rid = r.json()["id"]
        say("RUN", rid, "total", r.json()["total"], json.dumps(r.json()["counts"]))
        while True:
            run = (await c.get(f"/fresh-start/runs/{rid}")).json()
            if run["phase"] in ("done", "failed"):
                break
            await asyncio.sleep(1)
        say("RUN phase", run["phase"], run.get("error"), run["progress"])
        say("AFTER counts:", {x: raw[x].count_documents({}) for x in ["projects", "present_sessions", "card1_selections", "pre5_versions", "quotations", "enquiries", "tv_links"]},
            "| sites", raw.sites.count_documents({}), "library-only", raw.sites.count_documents({"library_only": True}), "| VV flats", raw.units.count_documents({"site_id": VV}),
            "| units", raw.units.count_documents({}), "| users", raw.users.count_documents({}), "owners", raw.users.count_documents({"role": "Owner"}))
        lib_after = {x: raw[x].count_documents({"scope": {"$ne": "family"}} if x == "plan_files" else {}) for x in LIB}
        say("LIBRARY counts identical:", lib_before == lib_after, {k: (lib_before[k], lib_after[k]) for k in LIB if lib_before[k] != lib_after[k]})
        empty = {p: (await c.get(p)).status_code for p in ["/vv/customers", "/families", "/quotations", "/leads", "/masters/projects", "/vv1/home", f"/vv/customers/{VV}" if False else "/vv/customers.csv"]}
        say("EMPTY-STATE pages:", empty)
        say("Society lists:", [s.get("name") for s in (await c.get("/masters/projects")).json().get("projects", [])])
        after_flow = await flow("after")
        say("AFTER flow:", json.dumps(after_flow, default=str))
        same = {k: (before_flow[k], after_flow.get(k)) for k in before_flow if k not in ("flat", "meetings") and before_flow[k] != after_flow.get(k)}
        say("FLOW counts identical:", not same, same)
        pv2 = (await c.get("/fresh-start")).json()
        say("PREVIEW after: last run", pv2["last_run"]["phase"], "societies removed", len(pv2["last_run"]["society_names"]), pv2["last_run"]["society_names"][:6], "… | societies now", [s["name"] for s in pv2["societies"]])
        say("PREVIEW after kept:", [(k["label"], k["count"]) for k in pv2["kept"]])
        # restart: every startup seed / importer step, with the preview seed switch on
        os.environ["VV_SEED_TEST_ACCOUNTS"] = "1"
        import boot, cus1, pictures_pack, prod_pack, seed, seed_p4, seed_p4b  # noqa: E401
        pre = {x: raw[x].count_documents({}) for x in ["sites", "towers", "units", "projects", "users", "layouts", "packages"]}
        for name, fn in [("seed", seed.seed), ("phase4", seed_p4.seed_phase4), ("phase4b", seed_p4b.seed_phase4b), ("cus1", cus1.boot), ("bundle", boot.import_bundle),
                         ("prod pack", prod_pack.import_pack), ("pictures pack", pictures_pack.import_pack)]:
            try:
                await fn()
            except Exception as e:  # noqa: BLE001
                say("  step", name, "raised", type(e).__name__, str(e)[:120])
        post = {x: raw[x].count_documents({}) for x in pre}
        say("RESTART reseed check (no demo back):", pre == post, {k: (pre[k], post[k]) for k in pre if pre[k] != post[k]}, "marker", bool(raw.boot_meta.find_one({"id": "fresh_start"})))
        r = await c.post(f"/fresh-start/runs/{rid}/restore", json={"phrase": "RESTORE"})
        assert r.status_code == 200, r.text[:300]
        while (run := (await c.get(f"/fresh-start/runs/{rid}")).json())["restore"].get("phase") == "running":
            await asyncio.sleep(1)
        say("RESTORE", run["restore"].get("phase"), run["restore"].get("error"), json.dumps(run["restore"].get("counts"))[:1500])
        again = snapshot()
        bad, missing, total = {}, {}, 0
        for col, docs in snap.items():
            for _id, h in docs.items():
                total += 1
                g = again.get(col, {}).get(_id)
                if g is None:
                    missing[col] = missing.get(col, 0) + 1
                elif g != h:
                    bad[col] = bad.get(col, 0) + 1
        extra = {col: len(set(again.get(col, {})) - set(docs)) for col, docs in snap.items() if set(again.get(col, {})) - set(docs)}
        say("COMPARE", total, "pre-wipe docs: missing", missing, "| changed", bad, "| new since (kept):", extra)
        say("marker after restore", bool(raw.boot_meta.find_one({"id": "fresh_start"})))


asyncio.run(main())
