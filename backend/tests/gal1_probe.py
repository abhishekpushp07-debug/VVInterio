# GAL1 helper probe: print the meeting gallery labels for Olive (front desk) and Studio state
import sys
import requests
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
s = requests.Session()
s.headers["Authorization"] = "Bearer " + s.post(f"{BASE}/auth/login", json={"email": "frontdesk@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
sid = s.post(f"{BASE}/families/9db140579285/present").json()["id"]
g = s.get(f"{BASE}/present2/{sid}/gallery").json()
print("sid", sid, "total", g["total"], [i["label"] for i in g["items"]])
st = s.get(f"{BASE}/vv/models/8d9df80a4f88/gallery").json()
print("studio", len(st["items"]), [(i["short"], i["space"], i["skipped"], i["manual"]) for i in st["items"]], "unmapped", [r["room"] for r in st["unmapped"]])
if len(sys.argv) > 1 and sys.argv[1] == "reset":
    s.patch(f"{BASE}/present/{sid}", json={"chapter": "welcome", "gal": {"i": 0, "tab": "photos"}})
    print("reset session gal")
