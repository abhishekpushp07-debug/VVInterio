"""GAL2: try every Confirm path and print what staff would see (status + message). In-process app on the preview DB, tscheck data only; faults injected by monkeypatch.
Run: python e1_tests/gal2_confirm_paths.py"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import httpx  # noqa: E402



async def main():
    from server import app
    import pre5
    import storage
    import book1_pdf
    from core import db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://localhost/api", timeout=300) as c:
        tok = (await c.post("/auth/login", json={"email": "owner@vvinterio.test", "password": os.environ["SEED_STAFF_PASSWORD"]})).json()["token"]
        c.headers["Authorization"] = f"Bearer {tok}"
        from conftest import client_for
        from gal2_borrow import borrow, give_back
        o = client_for("owner@vvinterio.test")
        b1, b2 = borrow(o, "confirm A"), borrow(o, "confirm B", model=False)  # inside the standing uitest GAL1 society

        async def session(b):
            return (await c.post(f"/vv/customers/{b['Olive']['customer']}/present", json={"unit_id": b["Olive"]["unit"]})).json()["id"]

        async def confirm(sid, label):
            r = await c.post(f"/card1/{sid}/confirm", json={"anyway": True})
            j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            print(f"{label:<44} → {r.status_code} {(j.get('error') or {}).get('message') or ('ok, v' + str(len(j.get('versions') or [])) if r.status_code == 200 else r.text[:80])}", flush=True)

        with_model = await session(b1)
        for card in ((await c.get(f"/card1/{with_model}/cards/designs")).json().get("cards") or [])[:3]:  # pictures in the book
            await c.post(f"/card1/{with_model}/heart", json={**{k: card.get(k) for k in ("key", "kind", "title", "asset_id", "img") if card.get(k) is not None}, "whole": True})
        await confirm(with_model, "VV flat with a model")
        await confirm(await session(b2), "VV flat without a model")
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

        def picky_render(book, paths, *a):
            if paths:
                raise OSError("cannot draw this picture")
            return orig_render(book, paths, *a)
        book1_pdf.render = picky_render
        r = await c.post(f"/card1/{with_model}/confirm", json={"anyway": True})
        print(f"{'A picture reportlab cannot draw':<44} → {r.status_code} {r.json().get('confirm_note') or r.text[:80]}", flush=True)
        book1_pdf.render = orig_render
        import book2
        orig_rich = book2.vv_rich

        async def boom_rich(*a, **k):
            raise ValueError("bad date")
        book2.vv_rich = boom_rich
        r = await c.post(f"/card1/{with_model}/confirm", json={"anyway": True})
        print(f"{'Rich book fails':<44} → {r.status_code} {r.json().get('confirm_note') or r.text[:80]}", flush=True)
        book2.vv_rich = orig_rich
        orig_paths = pre5.pdf_of

        async def missing_asset(book):
            book["pages"][0]["hero"] = "missing-asset-id"
            return await orig_paths(book)
        pre5.pdf_of = missing_asset
        await confirm(with_model, "Missing asset in the book")
        pre5.pdf_of = orig_paths
        give_back(b1)
        give_back(b2)  # tscheck data only — gone again
        print("dropped tscheck GAL2 confirm", flush=True)


asyncio.run(main())
