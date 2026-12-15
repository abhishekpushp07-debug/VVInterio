"""PRES3 Q-764 / Q-765 / Q-770: over 3 flats, every slot's options — counts per slot, independent FIT1 re-check of every offered option, open time.
Usage: python fit_audit.py"""
import asyncio
import json
import os
import re
import statistics
import sys
import time

import requests
from dotenv import dotenv_values

sys.path.insert(0, "/app/backend")
E = dotenv_values("/app/backend/.env")
for k, v in E.items():
    os.environ.setdefault(k, v)
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
H = {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]}
FLATS = {"P-101 Owner 3BHK": "64591245f038", "C-1102 3 BHK Type C": "1741ed7d2279", "A-1001 2 BHK Type B": "98956ddac128"}
KEY = ("bed", "sofa", "wardrobe", "dining", "tv")
ORDER = ["single", "4-foot", "queen", "king"]


async def caps_and_items(fid, keys):
    from core import db
    import fit
    from selection import context
    c = await context(fid)
    d = await fit.fit_of(c["lay"]["id"])
    caps = await fit.room_caps(d["rooms"])
    items = {i["key"]: i async for i in db.items.find({"key": {"$in": keys}}, {"_id": 0, "key": 1, "title": 1, "dimension_text": 1, "form": 1, "family": 1})}
    sp = {s["key"]: s async for s in db.design_specs.find({"key": {"$in": keys}}, {"_id": 0})}
    return caps, items, sp, c["rooms"]


def breaks(o, i, spec, cap, room):
    import fit
    t = i.get("dimension_text") or ""
    m = re.search(r"Mattress\s+(\d+)", t)
    if m and "bed" in cap:
        w = int(m.group(1))
        size = "king" if w >= 175 else "queen" if w >= 145 else "4-foot" if w >= 115 else "single"
        if ORDER.index(size) > cap["bed"]:
            return f"{size} bed in a room that fits up to {ORDER[cap['bed']]}"
    wall = max(room["L"], room["W"]) * 304.8
    if (spec or {}).get("width_mm") and spec["width_mm"] > wall:
        return f"{spec['width_mm']} mm wide > wall {round(wall)} mm"
    tt = f"{i['title']} {i.get('form') or ''}".lower()
    if i["family"] == "sofas" and "sofa" in cap and re.search(r"l-shape|sectional|corner|chaise", tt) and fit.sofa_kind(i) not in cap["sofa"]:
        return f"{fit.sofa_kind(i)} does not fit"
    return None


def main():
    out, times, bad, pend = {}, [], [], []
    for name, fid in FLATS.items():
        cz = requests.get(f"{BASE}/families/{fid}/customise", headers=H).json()
        rows, offered = [], []
        for r in cz["rooms"]:
            for ln in r["lines"]:
                if ln["retained"]:
                    continue
                t0 = time.perf_counter()
                d = requests.get(f"{BASE}/families/{fid}/customise/options", headers=H, params={"room_id": r["room_id"], "slot_id": ln["slot_id"]}).json()
                times.append(time.perf_counter() - t0)
                opts = d["matches"] + d["more"]
                offered += [(r["room_id"], o) for o in opts]
                rows.append({"room": r["name"], "slot": ln["slot"], "slot_id": ln["slot_id"], "matches": len(d["matches"]), "more": len(d["more"]), "hidden": d["hidden"],
                             "tbc": sum(o["fit"] == "tbc" for o in opts), "sources": sorted({o["source"] for o in opts})})
        pend.append((name, fid, offered))
        key = [x for x in rows if x["slot_id"] in KEY or x["slot_id"].startswith(KEY)]
        out[name] = {"slots": len(rows), "median_key_slots": statistics.median([x["matches"] + x["more"] for x in key]) if key else None, "rows": rows}
    async def check():
        for name, fid, offered in pend:
            caps, items, sp, rooms = await caps_and_items(fid, [o["key"] for _, o in offered if not o["key"].startswith("ref:")])
            for rid, o in offered:
                i = items.get(o["key"])
                why = i and breaks(o, i, sp.get(o["key"]), caps.get(rid, {}), rooms[rid])
                if why:
                    bad.append(f"{name} · {rooms[rid]['name']} · {o['title']}: {why}")
    asyncio.run(check())
    res = {"flats": out, "fit_breaks": bad, "open_s": {"median": round(statistics.median(times), 3), "max": round(max(times), 3), "runs": len(times)}}
    json.dump(res, open("/app/test_reports/pres3/fit_audit.json", "w"), indent=1)
    for name, v in out.items():
        print(name, "slots", v["slots"], "median options (bed/sofa/wardrobe/dining/tv)", v["median_key_slots"])
        for x in v["rows"]:
            if x["slot_id"] in KEY:
                print("   ", x["room"], x["slot"], x["matches"], "+", x["more"], "hidden", x["hidden"], "tbc", x["tbc"], x["sources"])
    print("fit breaks", len(bad), bad[:5], "open", res["open_s"])


if __name__ == "__main__":
    main()
