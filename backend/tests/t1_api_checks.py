# T1 helper: JRN-474 boards, JRN-466 coverage, visits look field, Selection PDF list
import json, requests
B = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
tk = lambda e: {"Authorization": "Bearer " + requests.post(f"{B}/auth/login", json={"email": e, "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]}).json()["token"]}
D = tk("designer@vvinterio.test")
b = requests.get(f"{B}/posters/boards", headers=D).json()["boards"]
import re
des = [x for x in b if re.match(r"^(MIN|MOD|LUX)-\d+$", x.get("code", "")) and int(x["code"].split("-")[1]) >= 6]
print("design boards", len(des), "statuses", {s: sum(1 for x in des if x.get("status") == s) for s in set(x.get("status") for x in des)})
l13 = next((x for x in des if x["code"] == "LUX-13"), None); print("LUX-13", l13 and {k: l13.get(k) for k in ("status", "latest")})
print("sample keys", list(des[0].keys())[:15])
cov = requests.get(f"{B}/designs/coverage", headers=D).json(); print("coverage", json.dumps(cov)[:400])
o = requests.get(f"{B}/openapi.json").json()
print("ConfirmIn has look:", "look" in json.dumps(o["components"]["schemas"].get("ConfirmIn", {})))
