"""GAL2: try every Confirm path and print what staff would see (status + message). In-process app on the preview DB, tscheck data only; faults injected by monkeypatch.
Run: python e1_tests/gal2_confirm_paths.py"""
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import httpx  # noqa: E402

NAME = "tscheck GAL2 confirm"
SUGGEST = ["Living room", "Kitchen", "Master bedroom"]


async def main():
    from server import app
    import pre5
    import storage
    import book1_pdf
    from core import db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://localhost/api", timeout=300) as c:
        tok = (await c.post("/auth/login", json={"email": "owner@vvinterio.test", "password": os.environ["SEED_STAFF_PASSWORD"]})).json()["token"]
        c.headers["Authorization"] = f"Bearer {tok}"
        p = (await c.post("/vv/projects", json={"name": f"{NAME} {int(time.time())}"})).json()
        tw = {t["name"]: t["id"] for t in p["towers"]}
        await c.post(f"/vv/towers/{tw['Olive']}/paste", json={"text": "101\n102", "anyway": True})
        units = {u["number"]: u["id"] async for u in db.units.find({"tower_id": tw["Olive"]}, {"_id": 0, "id": 1, "number": 1})}
        m = (await c.post(f"/vv/towers/{tw['Olive']}/models", json={"ref_unit_id": units["101"]})).json()
        await c.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": x, "size_l": 10, "size_w": 12} for x in SUGGEST]})
        await c.post(f"/vv/towers/{tw['Olive']}/apply-model", json={"ids": [units["101"]], "model_id": m["id"]})

        async def session(unit, tag):
            cu = (await c.post(f"/vv/projects/{p['project']['id']}/customers", json={"name": f"{NAME} {tag}", "mobile": f"64{int(time.time() * 1000) % 10**8:08d}", "unit_id": unit})).json()
            return (await c.post(f"/vv/customers/{cu['id']}/present", json={"unit_id": unit})).json()["id"]

        async def confirm(sid, label):
            r = await c.post(f"/card1/{sid}/confirm", json={"anyway": True})
            j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            print(f"{label:<44} → {r.status_code} {(j.get('error') or {}).get('message') or ('ok, v' + str(len(j.get('versions') or [])) if r.status_code == 200 else r.text[:80])}", flush=True)

        with_model = await session(units["101"], "A")
        await confirm(with_model, "VV flat with a model")
        await confirm(await session(units["102"], "B"), "VV flat without a model")
        older = await db.present_sessions.find_one({"family_id": "06e0990c8389", "ended_at": None}, {"_id": 0, "id": 1})
        if older:
            await confirm(older["id"], "Older family pressing Confirm")
        orig_put, orig_render = storage.put_object, book1_pdf.render

        def boom_put(*a, **k):
            raise RuntimeError("storage down")
        storage.put_object = boom_put
        await confirm(with_model, "Storage failure while saving the PDF")
        storage.put_object = orig_put

        def boom_render(*a, **k):
            raise ValueError("render failed")
        book1_pdf.render = boom_render
        await confirm(with_model, "PDF render exception")
        r = await c.get(f"/book2/{with_model}/draft.pdf", headers={"Origin": os.environ.get("APP_URL") or "http://localhost:3000"})
        print(f"{'Draft PDF with render exception':<44} → {r.status_code} {r.json()['error']['message']} | cors={r.headers.get('access-control-allow-origin')}", flush=True)
        book1_pdf.render = orig_render
        orig_paths = pre5.pdf_of

        async def missing_asset(book):
            book["pages"][0]["hero"] = "missing-asset-id"
            return await orig_paths(book)
        pre5.pdf_of = missing_asset
        await confirm(with_model, "Missing asset in the book")
        pre5.pdf_of = orig_paths
        from uitest_gal1_fixture import drop
        drop(p["project"]["name"])  # tscheck data only — gone again
        print("dropped", p["project"]["name"], flush=True)


asyncio.run(main())
