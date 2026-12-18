# PDF1 UI test prep: tscheck society/tower + a 10-page PDF and a photo on disk
import sys
import uuid

import httpx

sys.path.insert(0, "/app/backend/e1_tests")
from pdf1_helpers import make_pdf, photo  # noqa: E402

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
tok = httpx.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": PW}).json()["token"]
c = httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {tok}"}, timeout=60)
sid = c.post("/sim/societies", json={"name": f"tscheck-pdf1-ui-{uuid.uuid4().hex[:5]}", "city": "Pune"}).json()["id"]
c.post(f"/sim/societies/{sid}/towers", json={"names": "T1-T2"})
tw = {t["code"]: t["id"] for t in c.get(f"/sim/societies/{sid}").json()["towers"]}
f = c.post(f"/sim/towers/{tw['T1']}/flats", json={"code": "101", "rooms": [{"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]}).json()["id"]
open("/tmp/tscheck_ui_catalogue.pdf", "wb").write(make_pdf(pages=10, seed=5))
open("/tmp/tscheck_ui_photo.jpg", "wb").write(photo(4242))
print(sid, tw["T1"], tw["T2"], f)
