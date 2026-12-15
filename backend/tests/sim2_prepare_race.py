# SIM2 probe: brand-new flat → immediate meetings/start (timed) → poll /indesign for 'preparing' until designs fill in
import json
import os
import random
import time

import requests

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
S = json.load(open("/tmp/sim2_state.json"))
ns = os.environ["NS"]
tok = requests.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
h = {"Authorization": f"Bearer {tok}"}
r1 = random.randint(10, 99) / 10
rooms = [{"tab": "living_dining", "name": "Living and Dining", "L": 14 + r1, "W": 10.75},
         {"tab": "kitchen", "name": "Kitchen", "L": 7.5, "W": 6.75},
         {"tab": "master", "name": "Master bedroom", "L": 11.5, "W": 10 + r1 / 10},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 9.25, "W": 8.5}]
code = os.environ.get("CODE", "804")
t0 = time.time()
r = requests.post(f"{API}/sim/towers/{S['tid']}/flats", json={"code": code, "rooms": rooms}, headers=h)
print("create", r.status_code, round(time.time() - t0, 2))
u = r.json()["id"]
t0 = time.time()
m = requests.post(f"{API}/meetings/start", json={"unit_id": u, "new_family": True, "name": f"{ns} race", "place": "Home"}, headers=h)
print("start", m.status_code, round(time.time() - t0, 2))
d = m.json()
S.setdefault("fams", []).append(d["family_id"])
json.dump(S, open("/tmp/sim2_state.json", "w"))
print("SID", d["id"])
t0 = time.time()
for i in range(30):
    t1 = time.time()
    v = requests.get(f"{API}/families/{d['family_id']}/indesign", params={"theme": "minimal", "unit_id": u}, headers=h).json()
    print(f"t={round(time.time()-t0,1)} req={round(time.time()-t1,2)} preparing={v.get('preparing')} n={len(v.get('styles') or [])}")
    if v.get("styles") and not v.get("preparing"):
        break
    time.sleep(1)
