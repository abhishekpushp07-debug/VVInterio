"""MAS1 Q-782 (JRN-584/585): a flat in a 2nd project using a master flat type behaves in the meeting exactly like P-101 — same looks (HOT1), fitted options (FIT1),
films (PRES1 flat-type links) and 2D plan (mirrored for B-503). Usage: python reuse_check.py"""
import json

import requests
from dotenv import dotenv_values

E = dotenv_values("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
H = {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]}
P101 = "64591245f038"
MOBILE = "9000005503"


def g(p, **q):
    r = requests.get(f"{BASE}{p}", headers=H, params=q)
    return r.json()


def fam_for(unit):
    import os
    p = "/app/test_reports/mas1/reuse_family.txt"
    if os.path.exists(p):
        return open(p).read().strip()
    fid = requests.post(f"{BASE}/families", headers=H, json={"name": "MAS1 Reuse check family", "mobile": MOBILE, "unit_id": unit, "consent": True}).json()["id"]
    open(p, "w").write(fid)
    return fid


def view(fid, unit):
    v = {}
    st = g(f"/families/{fid}/indesign", theme="minimal", unit_id=unit)["styles"]
    v["indesign"] = sorted((s["style_id"], s["name"], s["prepared"]) for s in st)
    v["looks_rev"] = sorted(s["rev"] for s in st if s.get("rev"))
    fit = g(f"/families/{fid}/fit", theme="minimal", unit_id=unit)
    v["fit"] = sorted((x["style_id"], x["ok"], x["total"]) for x in fit.get("made_for_flat", []))
    yf = g(f"/families/{fid}/your-flat", unit_id=unit)
    v["films"] = sorted(json.dumps(x, sort_keys=True) for x in yf.get("films") or [])
    p = (yf.get("plans") or {}).get("plan2d") or {}
    v["plan"], v["plan_mirrored"] = p.get("asset_id"), p.get("mirrored")
    return v


if __name__ == "__main__":
    units = {u["label"]: u for u in g("/masters/projects/d119cef38f72/flats")["flats"]}
    b503 = units["B-503"]["id"]
    fid = fam_for(b503)
    p101_unit = g(f"/families/{P101}")["flats"][0]["unit_id"]
    a, b = view(P101, p101_unit), view(fid, b503)
    same = {k: a[k] == b[k] for k in ("indesign", "looks_rev", "fit", "plan")}
    same["flat_type_films"] = set(b["films"]) <= set(a["films"]) and len(a["films"]) - len(b["films"]) == 1  # P-101 also has 1 project-level film of its own project
    print(json.dumps({"family": fid, "same": same, "b503_plan_mirrored": b["plan_mirrored"], "p101": {k: (len(v) if isinstance(v, list) else v) for k, v in a.items()},
                      "b503": {k: (len(v) if isinstance(v, list) else v) for k, v in b.items()}}, indent=1))
