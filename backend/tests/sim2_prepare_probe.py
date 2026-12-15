# SIM2 probe: how long a brand-new SIM flat takes to show designs in the meeting (designs-preparing path)
import os
import random
import time
import json
import requests

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
S = json.load(open("/tmp/sim2_state.json"))
tok = requests.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
s = requests.Session()
s.headers["Authorization"] = f"Bearer {tok}"
r1 = random.randint(10, 99) / 10
rooms = [{"tab": "living_dining", "name": "Living and Dining", "L": 19 + r1, "W": 12.75}, {"tab": "kitchen", "name": "Kitchen", "L": 9, "W": 8},
         {"tab": "master", "name": "Master bedroom", "L": 13 + r1 / 10, "W": 12}, {"tab": "bedroom", "name": "Bedroom 2", "L": 11, "W": 10.5}]
t0 = time.time()
u = s.post(f"{API}/sim/towers/{S['tid']}/flats", json={"code": f"80{random.randint(4, 9)}", "rooms": rooms}).json()
print("flat", u.get("id"), round(time.time() - t0, 2))
m = s.post(f"{API}/meetings/start", json={"unit_id": u["id"], "new_family": True, "name": f"tscheck-sim2-{S.get('run', 't1a9070')} Probe"})
print("start", m.status_code, round(time.time() - t0, 2))
fam = m.json()["family_id"]
for i in range(8):
    t1 = time.time()
    d = s.get(f"{API}/families/{fam}/indesign", params={"theme": "minimal", "unit_id": u["id"]}).json()
    print(f"indesign call {i}: {round(time.time() - t1, 2)}s styles={len(d.get('styles', []))} preparing={d.get('preparing')} fit={sum(1 for x in d.get('styles', []) if x.get('fit'))}")
    if d.get("styles") and not d.get("preparing"):
        break
    time.sleep(2)
f = s.get(f"{API}/families/{fam}/fit", params={"theme": "minimal", "unit_id": u["id"]}).json()
print("fit has_sizes", f.get("has_sizes"), "made_for_flat", [x["style_id"] for x in f.get("made_for_flat", [])])
print("UNIT", u["id"], "FAM", fam)
