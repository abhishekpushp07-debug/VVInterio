# EXP2 tester helper: read / temporarily patch preview experience settings as Owner (usage: get | set key value)
import os, sys, json, requests
BASE = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
s = requests.Session()
r = s.post(BASE + "/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
r.raise_for_status()
s.headers["Authorization"] = "Bearer " + r.json()["token"]
if sys.argv[1] == "set":
    p = s.patch(BASE + "/api/site/settings", json={sys.argv[2]: sys.argv[3]})
    print("PATCH", p.status_code)
if sys.argv[1] == "set":
    print("PATCH_BODY", p.text[:300])
print("PUBLIC", requests.get(BASE + "/api/public/site?lang=en").json().get("experience"))
