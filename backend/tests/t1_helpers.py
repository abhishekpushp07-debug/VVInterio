# T1 helper: inspect / clean InDesign selection state for the test family (not a pytest module)
import os, sys, json, requests
B = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
FID = "1741ed7d2279"


def tok(email):
    return requests.post(f"{B}/auth/login", json={"email": email, "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]}).json()["token"]


def state(h, theme="minimal"):
    return requests.get(f"{B}/families/{FID}/indesign?theme={theme}", headers=h).json()


def op(h, body):
    d = state(h)
    r = requests.patch(f"{B}/families/{FID}/selection", headers=h, json={"version": d["version"], **body})
    return r.status_code, r.text[:200]


if __name__ == "__main__":
    h = {"Authorization": f"Bearer {tok('consultant@vvinterio.test')}"}
    cmd = sys.argv[1]
    if cmd == "show":
        d = state(h)
        print("compare", d["compare"])
        for s in d["styles"]:
            if s.get("reaction") or s.get("pic_reactions") or s.get("chosen") or s.get("compare"):
                print(s["style_id"], "react", s.get("reaction"), "pics", s.get("pic_reactions"), "chosen", s.get("chosen"), "cmp", s.get("compare"))
    elif cmd == "op":
        print(op(h, json.loads(sys.argv[2])))
