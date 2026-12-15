# SIM2 helper: add a brand-new flat (unique room sizes → new flat type) to the run's tower, for the 'Getting designs ready…' UI check
import json
import os
import random
import sys

import requests

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
S = json.load(open("/tmp/sim2_state.json"))
code = sys.argv[1]
tok = requests.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
h = {"Authorization": f"Bearer {tok}"}
r1 = random.randint(10, 99) / 10
rooms = [{"tab": "living_dining", "name": "Living and Dining", "L": 16 + r1, "W": 12.25},
         {"tab": "kitchen", "name": "Kitchen", "L": 9.5, "W": 7.75},
         {"tab": "master", "name": "Master bedroom", "L": 12.5, "W": 11 + r1 / 10},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 10.5, "W": 10.0}]
r = requests.post(f"{API}/sim/towers/{S['tid']}/flats", json={"code": code, "rooms": rooms}, headers=h)
print(r.status_code, r.text[:200])
S.setdefault("new_flats", []).append(r.json().get("id"))
json.dump(S, open("/tmp/sim2_state.json", "w"))
