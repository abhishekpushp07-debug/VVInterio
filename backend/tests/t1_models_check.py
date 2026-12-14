# T1 helper: OPS1 JRN-479 models status checks (run manually; batch POST only when env is missing)
import sys, requests
B = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
t = {e: requests.post(f"{B}/auth/login", json={"email": e, "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]}).json()["token"] for e in ["owner@vvinterio.test", "designer@vvinterio.test", "consultant@vvinterio.test"]}
H = lambda e: {"Authorization": f"Bearer {t[e]}"}
print("unauth", requests.get(f"{B}/pictures/models").status_code)
for e in t:
    r = requests.get(f"{B}/pictures/models", headers=H(e)); print(e, r.status_code, r.text[:120])
if len(sys.argv) > 1 and sys.argv[1] == "batch":
    r = requests.post(f"{B}/pictures/batch", headers=H("owner@vvinterio.test"), json={"cap": 1}); print("batch", r.status_code, r.text[:200])
    print("families", requests.get(f"{B}/families", headers=H("consultant@vvinterio.test")).status_code)
    print("indesign", requests.get(f"{B}/families/1741ed7d2279/indesign?theme=minimal", headers=H("consultant@vvinterio.test")).status_code)
