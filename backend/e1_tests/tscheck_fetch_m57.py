# T1 helper: download full-res gallery large renders of sample boards to /tmp/m57 (read-only)
import os, requests, json
from PIL import Image
from io import BytesIO
BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/")
s = requests.Session()
s.headers["Authorization"] = "Bearer " + s.post(f"{BASE}/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
os.makedirs("/tmp/m57", exist_ok=True)
for c in ["MB-348", "MB-359", "MB-363", "MB-364", "MB-392", "MB-432", "MB-474", "MB-123", "MB-001", "MB-219", "MB-216", "MB-200", "MB-365", "MB-384"]:
    x = s.get(f"{BASE}/api/inspiration/boards/{c}").json()
    u = x.get("large") or x.get("large_url")
    if not u:
        print(c, "keys", list(x.keys())); continue
    u = u.replace("/large", "/original"); r = s.get(BASE + u if u.startswith("/") else u)
    im = Image.open(BytesIO(r.content))
    im.save(f"/tmp/m57/{c}.png")
    print(c, x.get("render_id"), x.get("title"), x.get("room"), im.size, "credits" if x.get("credits") else "NO-CREDITS")
