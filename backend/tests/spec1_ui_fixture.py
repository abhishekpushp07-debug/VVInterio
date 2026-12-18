# SPEC1 UI fixture: a tscheck society (T1-T2 × 101/201/301) + 10 JPGs + a .txt in /tmp/spec1ui; prints ids as JSON
import io, json, os, uuid
import requests
from PIL import Image

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"
s = requests.Session()
s.headers["Authorization"] = "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
sid = s.post(f"{BASE}/sim/societies", json={"name": f"tscheck-t1ui-{uuid.uuid4().hex[:5]}", "city": "Pune"}).json()["id"]
s.post(f"{BASE}/sim/societies/{sid}/towers", json={"names": "T1-T2"})
tw = {t["code"]: t["id"] for t in s.get(f"{BASE}/sim/societies/{sid}").json()["towers"]}
fl = {}
for c, tid in tw.items():
    for f in ("101", "201", "301"):
        fl[f"{c}-{f}"] = s.post(f"{BASE}/sim/towers/{tid}/flats", json={"code": f, "rooms": [{"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]}).json()["id"]
os.makedirs("/tmp/spec1ui", exist_ok=True)
for i in range(10):
    Image.new("RGB", (320, 240), ((i * 40 + 7) % 255, (i * 77) % 255, (i * 19 + 90) % 255)).save(f"/tmp/spec1ui/w{i}.jpg", "JPEG")
open("/tmp/spec1ui/notes.txt", "w").write("hello")
open("/tmp/spec1ui/x.heic", "wb").write(b"\x00\x00\x00 ftypheic")
print(json.dumps({"sid": sid, "towers": tw, "flats": fl}))
