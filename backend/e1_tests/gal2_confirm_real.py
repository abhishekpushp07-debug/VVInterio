"""GAL2: the Owner's Confirm anyway on a real-size VV flat (real Olive plan PDFs as the model's 2D / 3D plan, hearts across rooms, 3 Master bedroom items not chosen).
In-process app on the preview DB, tscheck data only (dropped at the end). Run: python e1_tests/gal2_confirm_real.py"""
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import httpx  # noqa: E402

SPACES = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Study", "Balconies"]


async def main():
    from server import app
    from core import db
    from storage import get_object
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://localhost/api", timeout=600) as c:
        tok = (await c.post("/auth/login", json={"email": "owner@vvinterio.test", "password": os.environ["SEED_STAFF_PASSWORD"]})).json()["token"]
        c.headers["Authorization"] = f"Bearer {tok}"
        p = (await c.post("/vv/projects", json={"name": f"tscheck GAL2 real {int(time.time())}"})).json()
        tw = {t["name"]: t["id"] for t in p["towers"]}
        await c.post(f"/vv/towers/{tw['Olive']}/paste", json={"text": "116", "anyway": True})
        unit = (await db.units.find_one({"tower_id": tw["Olive"]}, {"_id": 0, "id": 1}))["id"]
        m = (await c.post(f"/vv/towers/{tw['Olive']}/models", json={"ref_unit_id": unit})).json()
        await c.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": x, "size_l": 10, "size_w": 12} for x in SPACES]})
        for kind, name in (("2d", "Olive_Plan.pdf"), ("3d", "Olive_360_Plan.pdf")):
            f = await db.gal1_files.find_one({"name": name, "size": {"$gt": 100000}}, {"_id": 0, "path": 1})
            data, _ = get_object(f["path"])
            r = await c.post(f"/vv/models/{m['id']}/plans/{kind}", files={"file": (name, data, "application/pdf")})
            print("upload", kind, name, len(data), r.status_code, r.text[:120] if r.status_code != 200 else "", flush=True)
        await c.post(f"/vv/towers/{tw['Olive']}/apply-model", json={"ids": [unit], "model_id": m["id"]})
        cu = (await c.post(f"/vv/projects/{p['project']['id']}/customers", json={"name": "tscheck Shankar Kumar", "mobile": f"63{int(time.time() * 1000) % 10**8:08d}", "unit_id": unit})).json()
        sid = (await c.post(f"/vv/customers/{cu['id']}/present", json={"unit_id": unit})).json()["id"]
        spaces = {s["name"]: s["id"] for s in (await c.get(f"/card1/{sid}/spaces")).json().get("spaces", [])} if (await c.get(f"/card1/{sid}/spaces")).status_code == 200 else {}
        n = 0
        for tab in ("designs", "inspiration", "vibe"):
            for card in ((await c.get(f"/card1/{sid}/cards/{tab}")).json().get("cards") or [])[:6]:
                body = {k: card.get(k) for k in ("key", "kind", "title", "asset_id", "img") if card.get(k) is not None}
                rooms = [v for k, v in spaces.items() if k != "Master bedroom"][: 1 + n % 3]
                r = await c.post(f"/card1/{sid}/heart", json={**body, **({"rooms": rooms} if rooms else {"whole": True})})
                n += r.status_code == 200
        print("hearts", n, "spaces", list(spaces), flush=True)
        hub = await c.get(f"/card1/{sid}/hub")
        print("hub", hub.status_code, (hub.json().get("missing") if hub.status_code == 200 else hub.text[:200]), flush=True)
        r = await c.post(f"/card1/{sid}/confirm", json={"anyway": False})
        print("confirm", r.status_code, r.text[:200], flush=True)
        t = time.time()
        r = await c.post(f"/card1/{sid}/confirm", json={"anyway": True})
        print("confirm anyway", r.status_code, round(time.time() - t, 1), "s", r.text[:300], flush=True)
        r = await c.get(f"/book2/{sid}/draft.pdf")
        print("draft pdf", r.status_code, len(r.content), flush=True)
        from uitest_gal1_fixture import drop
        drop(p["project"]["name"])
        print("dropped", flush=True)


asyncio.run(main())
