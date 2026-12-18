# PDF1 load re-check: /api/health p95 before vs during a 100-page job (public URL)
import sys
import time
import uuid

import httpx

sys.path.insert(0, "/app/backend/e1_tests")
from pdf1_helpers import make_pdf  # noqa: E402

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
tok = httpx.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": PW}).json()["token"]
c = httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {tok}"}, timeout=120)


def p95(xs):
    xs = sorted(xs)
    return xs[int(len(xs) * 0.95) - 1]


def sample(n):
    out = []
    for _ in range(n):
        t = time.perf_counter()
        c.get("/health")
        out.append((time.perf_counter() - t) * 1000)
        time.sleep(0.1)
    return out


sid = c.post("/sim/societies", json={"name": f"tscheck-pdf1-load-{uuid.uuid4().hex[:5]}", "city": "Pune"}).json()["id"]
c.post(f"/sim/societies/{sid}/towers", json={"names": "T1"})
tid = c.get(f"/sim/societies/{sid}").json()["towers"][0]["id"]
base = sample(40)
pdf = make_pdf(pages=100, seed=7)
t0 = time.time()
jid = c.post(f"/spec-pdf/tower/{tid}", files={"file": ("tscheck load 100.pdf", pdf, "application/pdf")}).json()["id"]
during, st = [], None
while time.time() - t0 < 200:
    during += sample(5)
    j = c.get(f"/spec-pdf/jobs/{jid}").json()["job"]
    st = j["status"]
    if st in ("done", "failed"):
        break
print("job", jid, st, j.get("counts"), "secs", round(time.time() - t0, 1), j.get("error"))
print("baseline p95", round(p95(base), 1), "during p95", round(p95(during), 1), "n", len(during))
