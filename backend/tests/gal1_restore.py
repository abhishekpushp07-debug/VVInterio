# GAL1 helper: restore the Olive model gallery to the fixture (remove manual photos, rooms back to Automatic)
import requests
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
M = "8d9df80a4f88"
s = requests.Session()
s.headers["Authorization"] = "Bearer " + s.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
g = s.get(f"{BASE}/vv/models/{M}/gallery").json()
for i in g["items"]:
    if i["manual"]:
        print("remove manual", i["id"], s.delete(f"{BASE}/vv/models/{M}/gallery/photos/{i['id']}").status_code)
for r in g["rooms"]:
    if r["mapped"] == "staff" or r["skipped"]:
        print("auto", r["room"], s.put(f"{BASE}/vv/models/{M}/gallery/map", json={"room": r["room"]}).status_code)
g = s.get(f"{BASE}/vv/models/{M}/gallery").json()
print(len(g["items"]), [i["short"] for i in g["items"]], "unmapped", [r["room"] for r in g["unmapped"]], g["import"]["url"])
