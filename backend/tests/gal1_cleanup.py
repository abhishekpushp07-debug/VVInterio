# GAL1 helper: clean up what the T1 UI run created on the Olive meeting (gallery hearts, TV link)
import requests
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
SID = "48cf87d07d21"
s = requests.Session()
s.headers["Authorization"] = "Bearer " + s.post(f"{BASE}/auth/login", json={"email": "frontdesk@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
g = s.get(f"{BASE}/present2/{SID}/gallery").json()
for k in list(g["hearts"]):
    print("unheart", k, s.post(f"{BASE}/card1/{SID}/unheart", json={"key": k}).status_code)
print("tv end", s.post(f"{BASE}/present/{SID}/tv/end").status_code)
print("patch", s.patch(f"{BASE}/present/{SID}", json={"chapter": "welcome", "gal": {"i": 0, "tab": "photos"}}).status_code)
print("hearts left", s.get(f"{BASE}/present2/{SID}/gallery").json()["hearts"])
