# M5.7g extra read-only checks (T1): DB status of MB-474/MB-123, ai_calls, library collection count
import json, requests, sys
sys.path.insert(0, "/app/backend/e1_tests")
from fm2_helpers import DB
BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/")
s = requests.Session()
t = s.post(f"{BASE}/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
s.headers["Authorization"] = f"Bearer {t}"
for c in ["MB-474", "MB-123"]:
    b = DB.boards.find_one({"code": c}, {"_id": 0, "code": 1, "name": 1, "name_was": 1, "mb23_status": 1, "hidden": 1, "review_reason": 1, "reason": 1, "mb23_reason": 1, "reject_reason": 1})
    print(b)
    full = DB.boards.find_one({"code": c}, {"_id": 0})
    print("  keys with reason:", {k: v for k, v in full.items() if "reason" in k.lower()})
pa = s.get(f"{BASE}/api/paid-ai").json()
print("paid-ai:", {k: v for k, v in pa.items() if k != "switches"}, pa.get("switches"))
lib = s.get(f"{BASE}/api/families/1741ed7d2279/posters").json()
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, list): print("list", path + "/" + k, len(v))
            walk(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o[:50]):
            if isinstance(v, dict) and ("collection" in v or "name" in v) and isinstance(v.get("posters", v.get("items")), list):
                print("  coll", v.get("collection", v.get("name")), len(v.get("posters", v.get("items"))))
walk(lib)
print("top keys", list(lib.keys()) if isinstance(lib, dict) else type(lib))
g = s.get(f"{BASE}/api/inspiration/boards", params={"q": "Goan Coastal"}).json()
print("search Goan Coastal:", g.get("total"), [x.get("code") for x in g.get("boards", g.get("items", []))][:20])
