"""PRES4 Q-772: price leak scan of every meeting + TV API payload, on 3 flats, as Owner, Sales Manager and Consultant, with 'Allow prices in meetings' OFF.
Usage: python leak_scan.py"""
import json
import re

import requests
from dotenv import dotenv_values

E = dotenv_values("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
FAMS = {"P-101": "64591245f038", "P-102": "5e1f9f58459d", "C-1102": "1741ed7d2279"}
KEY = re.compile(r"price|budget|^range$|band|^low$|^high$|gst|rate_book", re.I)
MONEY = re.compile(r"^(total|amount|change|by_room)$", re.I)  # counts named 'total' (e.g. rooms that fit, posters) are not money
VAL = re.compile(r"₹|\bGST\b|\bprice|\bbudget|\blakh", re.I)
CHAPTERS = ["welcome", "flat", "indesign", "customise", "moodboards", "review"]


def tok(email):
    return {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": email, "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]}


def scan(x, path, hits):
    if isinstance(x, dict):
        for k, v in x.items():
            if KEY.search(str(k)) or (MONEY.search(str(k)) and isinstance(v, dict)):
                hits.append(f"{path}.{k}")
            scan(v, f"{path}.{k}", hits)
    elif isinstance(x, list):
        for i, v in enumerate(x[:200]):
            scan(v, f"{path}[{i}]", hits)
    elif isinstance(x, str) and VAL.search(x):
        hits.append(f"{path} = {x[:80]!r}")


def main():
    owner = tok("owner@vvinterio.test")
    assert requests.patch(f"{BASE}/settings/meeting-prices", headers=owner, json={"allowed": False}).status_code == 200
    report, calls = {}, 0
    for who in ("owner@vvinterio.test", "sales.manager@vvinterio.test", "consultant@vvinterio.test"):
        H = tok(who)
        for flat, fid in FAMS.items():
            hits = []
            g = lambda p, **q: requests.get(f"{BASE}{p}", headers=H, params=q)  # noqa: E731
            s = requests.post(f"{BASE}/families/{fid}/present", headers=H).json()
            unit = s.get("unit_id")
            payloads = {"present": s, "family": g(f"/families/{fid}", meeting="true").json(), "your_flat": g(f"/families/{fid}/your-flat", unit_id=unit).json()}
            for th in ("minimal", "modern", "royal"):
                payloads[f"indesign_{th}"] = g(f"/families/{fid}/indesign", theme=th, unit_id=unit).json()
                payloads[f"indesign_{th}_asking_prices"] = g(f"/families/{fid}/indesign", theme=th, unit_id=unit, prices="true").json()
                payloads[f"fit_{th}"] = g(f"/families/{fid}/fit", theme=th, unit_id=unit).json()
            payloads.update({"compare": g(f"/families/{fid}/indesign/compare", unit_id=unit).json(), "posters": g(f"/families/{fid}/posters", unit_id=unit).json(),
                             "inspiration": g(f"/families/{fid}/inspiration", theme="minimal").json(), "customise": g(f"/families/{fid}/customise", unit_id=unit).json(),
                             "colours": g(f"/families/{fid}/colours", unit_id=unit).json(), "review": g(f"/families/{fid}/review", unit_id=unit).json()})
            cz = payloads["customise"]
            if cz.get("rooms"):
                r = cz["rooms"][0]
                if r["lines"]:
                    payloads["options"] = g(f"/families/{fid}/customise/options", unit_id=unit, room_id=r["room_id"], slot_id=r["lines"][0]["slot_id"]).json()
                payloads["catalogue"] = g(f"/families/{fid}/catalogue", unit_id=unit, room_id=r["room_id"], q="sofa").json()
            sp = requests.patch(f"{BASE}/present/{s['id']}", headers=H, json={"show_prices": True})
            payloads["show_prices_attempt"] = {"status": sp.status_code}
            code = requests.post(f"{BASE}/present/{s['id']}/tv", headers=H).json()["code"]
            tv = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
            for ch in CHAPTERS:
                requests.patch(f"{BASE}/present/{s['id']}", headers=H, json={"chapter": ch})
                payloads[f"tv_{ch}"] = requests.get(f"{BASE}/public/tv/state", params={"token": tv}).json()
            requests.post(f"{BASE}/present/{s['id']}/tv/end", headers=H)
            for name, p in payloads.items():
                calls += 1
                scan(p, name, hits)
            report[f"{who.split('@')[0]} · {flat}"] = {"hits": hits, "show_prices_patch": sp.status_code}
    total = sum(len(v["hits"]) for v in report.values())
    json.dump({"calls": calls, "hits": total, "by": report}, open("/app/test_reports/pres4/leak_scan.json", "w"), indent=1)
    print(json.dumps({"payloads_scanned": calls, "price_hits": total, "examples": [h for v in report.values() for h in v["hits"]][:12],
                      "show_prices_patch": {k: v["show_prices_patch"] for k, v in report.items()}}, indent=1))


if __name__ == "__main__":
    main()
