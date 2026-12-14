"""OPS1 JRN-477/479 smoke: login, Families, InDesign, Selection PDF download, public /designs/minimal-06, picture models status."""
import hashlib
import sys

import requests
from dotenv import dotenv_values

UI = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/")
B = UI + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
ok = True


def check(name, cond, info=""):
    global ok
    ok &= bool(cond)
    print(("PASS" if cond else "FAIL"), name, info, flush=True)


r = requests.post(f"{B}/auth/login", json={"email": "consultant@vvinterio.test", "password": PW}, timeout=30)
check("login", r.status_code == 200, r.status_code)
H = {"Authorization": "Bearer " + r.json()["token"]}
fams = requests.get(f"{B}/families", headers=H, timeout=30).json()["families"]
check("families", len(fams) > 0, f"{len(fams)} families")
conf = next(f for f in fams if f["status"] == "Confirmed")
i = requests.get(f"{B}/families/{conf['id']}/indesign", headers=H, timeout=60)
check("indesign", i.status_code == 200, f"{i.status_code} {len(i.content)} bytes")
rv = requests.get(f"{B}/families/{conf['id']}/review", headers=H, timeout=30).json()
v = rv["version"] if isinstance(rv["version"], list) else rv.get("versions") or rv["version"]
ref = (v[-1] if isinstance(v, list) else v)["ref"]
p = requests.get(f"{B}/families/{conf['id']}/selections/{ref}/pdf", headers=H, timeout=90)
check("selection_pdf", p.status_code == 200 and p.content[:4] == b"%PDF", f"{p.status_code} {len(p.content)} bytes sha256={hashlib.sha256(p.content).hexdigest()[:16]}")
d = requests.get(f"{B}/public/designs/minimal-06", timeout=30)
check("public_design_api", d.status_code == 200, d.status_code)
w = requests.get(f"{UI}/designs/minimal-06", timeout=30)
check("public_design_page", w.status_code == 200, w.status_code)
o = requests.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": PW}, timeout=30).json()["token"]
m = requests.get(f"{B}/pictures/models", headers={"Authorization": f"Bearer {o}"}, timeout=30).json()
print("INFO pictures/models", m)
if len(sys.argv) > 1:
    check("models_expected", m["installed"] == (sys.argv[1] == "installed"), sys.argv[1])
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
