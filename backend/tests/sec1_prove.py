"""SEC1 proof JRN-482..488 (API). Changes owner + consultant passwords, then restores both to the seed value so test logins keep working."""
import glob
import secrets
import sys

import requests
from dotenv import dotenv_values

UI = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/")
B = UI + "/api"
SEED = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER, CONS = "owner@vvinterio.test", "consultant@vvinterio.test"
NEW = "Sec1-" + secrets.token_hex(6)
ok, bodies = True, []


def check(name, cond, info=""):
    global ok
    ok &= bool(cond)
    print("PASS" if cond else "FAIL", name, info, flush=True)


def call(method, path, tok=None, **kw):
    r = requests.request(method, B + path, headers={"Authorization": f"Bearer {tok}"} if tok else {}, timeout=30, **kw)
    bodies.append((path, r.text))
    return r


def login(email, pw):
    r = call("POST", "/auth/login", json={"email": email, "password": pw})
    return r.json().get("token") if r.status_code == 200 else None, r


def msg(r):
    return r.json().get("error", {}).get("message") or r.json().get("message")


def change(tok, cur, new, conf=None):
    return call("POST", "/auth/password", tok, json={"current_password": cur, "new_password": new, "confirm_password": conf if conf is not None else new})


temp = None
open("/tmp/sec1_recover.txt", "w").write(NEW)  # recovery only, if the run dies mid-way
try:
    a, _ = login(OWNER, SEED)
    b, _ = login(OWNER, SEED)
    check("setup: owner signed in on two sessions (A, B)", a and b)
    # JRN-483
    r = change(a, "wrong-password-123", NEW)
    check("JRN-483 wrong current", r.status_code == 400 and msg(r) == "Current password is incorrect", f"{r.status_code} {msg(r)}")
    check("JRN-483 old password still works", login(OWNER, SEED)[0])
    # JRN-484
    r = change(a, SEED, "Abc123")
    check("JRN-484 6 chars", r.status_code == 400 and msg(r) == "Use at least 10 characters", f"{r.status_code} {msg(r)}")
    r = change(a, SEED, NEW, NEW + "x")
    check("JRN-484 mismatch", r.status_code == 400 and msg(r) == "Passwords do not match", f"{r.status_code} {msg(r)}")
    check("JRN-484 nothing changed", login(OWNER, SEED)[0])
    check("JRN-484 B still signed in", call("GET", "/auth/me", b).status_code == 200)
    # JRN-482 + JRN-485
    r = change(a, SEED, NEW)
    check("JRN-482 change", r.status_code == 200 and r.json()["message"] == "Password changed", f"{r.status_code} {r.json()}")
    check("JRN-485 browser A stays signed in", call("GET", "/auth/me", a).status_code == 200)
    rb = call("GET", "/auth/me", b)
    check("JRN-485 browser B session ended", rb.status_code == 401, f"{rb.status_code} {msg(rb)}")
    check("JRN-482 sign out A", call("POST", "/auth/logout", a).status_code == 200)
    t, r = login(OWNER, SEED)
    check("JRN-482 old password fails", not t and r.status_code == 401 and msg(r) == "Email or password is incorrect", f"{r.status_code} {msg(r)}")
    a, _ = login(OWNER, NEW)
    check("JRN-482 new password signs in", a)
    # JRN-486
    c_old, _ = login(CONS, SEED)
    people = call("GET", "/people", a).json()["people"]
    cid = next(p["id"] for p in people if p["email"] == CONS)
    r = call("POST", f"/people/{cid}/reset-password", a)
    temp = r.json().get("temporary_password")
    check("JRN-486 reset shows temp once", r.status_code == 200 and temp and len(temp) >= 10, f"{r.status_code} keys={sorted(r.json())}")
    check("JRN-486 consultant's open session ended", call("GET", "/auth/me", c_old).status_code == 401)
    check("JRN-486 consultant old password fails", login(CONS, SEED)[1].status_code == 401)
    c, _ = login(CONS, temp)
    check("JRN-486 consultant signs in with temp", c)
    # JRN-487
    did = next(p["id"] for p in people if p["email"] == "designer@vvinterio.test")
    r = call("POST", f"/people/{did}/reset-password", c)
    check("JRN-487 consultant reset → 403", r.status_code == 403 and msg(r) == "Only the Owner can reset passwords", f"{r.status_code} {msg(r)}")
    check("JRN-487 designer untouched", login("designer@vvinterio.test", SEED)[0])
    # restore seed values (test logins)
    check("restore consultant → seed", change(c, temp, SEED).status_code == 200)
    check("restore owner → seed", change(a, NEW, SEED).status_code == 200)
    check("restored logins work", login(OWNER, SEED)[0] and login(CONS, SEED)[0])
    # JRN-488
    leaks = [(p, v) for p, t in bodies for v, n in ((SEED, "seed"), (NEW, "new")) if v in t]
    tleaks = [p for p, t in bodies if temp in t and not p.endswith("/reset-password")]
    check("JRN-488 no password in API responses (except temp in reset response)", not leaks and not tleaks, f"{len(bodies)} responses scanned")
    logs = "".join(open(f, errors="ignore").read() for f in glob.glob("/var/log/supervisor/backend*.log"))
    check("JRN-488 no password in backend logs", not any(v in logs for v in (SEED, NEW, temp)), f"{len(logs)} log bytes scanned")
    check("JRN-488 no password hash in responses", not any("password_hash" in t or "$2b$" in t for _, t in bodies))
finally:
    print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
