"""FM2 one-off designer curation for OWNER-3BHK: pick only true library matches (room, furniture type, size band ≤ room, level) for empty options."""
import json
import os
import sys

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
API = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"] + "/api"
TOK = requests.post(f"{API}/auth/login", json={"email": "designer@vvinterio.test", "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]
H = {"Authorization": f"Bearer {TOK}"}
LID, TARGET, DRY = sys.argv[1], float(sys.argv[2]), "--dry" in sys.argv
P = float(os.environ.get("FM2_P", "0.5"))
EX = json.load(open(os.environ["FM2_EXCL"])) if os.environ.get("FM2_EXCL") else {"pairs": [], "oids": [], "pics": []}  # designer-rejected look-alikes
ONLY = set(os.environ.get("FM2_ONLY", "").split(",")) - {""}  # apply exactly these reviewed (oid:picture) choices
FIELD = {"Beds": "bed_type", "Sofa": "sofa_type", "Kitchen": "kitchen_shape", "False ceiling": "ceiling_type", "Storage": "storage_type"}
PRES = {"Beds": "bed", "Sofa": "sofa"}
SIZE = "SML"


def rooms_ok(room, cat, typ):
    n = room.lower()
    if cat == "Kitchen":
        return {"l-shaped": ["kitchen_l"], "u-shaped": ["kitchen_u"], "straight": ["kitchen_straight"], "parallel": ["kitchen_parallel"]}.get(typ.lower(), [])
    if cat == "False ceiling":
        base = ["living", "dining"] if "living" in n else ["master_bedroom", "bedroom"] if "bed" in n else []
        return base + ["ceiling"]
    if "living" in n:
        return ["living", "tv_wall"] if cat == "Storage" else ["living"]
    if "master" in n or "bedroom1" in n:
        return ["master_bedroom", "bedroom"] + (["wardrobe_wall"] if cat == "Storage" else [])
    if "bed" in n:
        return ["bedroom", "kids"] + (["wardrobe_wall"] if cat == "Storage" else [])
    return []


def band(size):
    import re
    ft = [int(a) + int(b or 0) / 12 for a, b in re.findall(r"(\d+)′(?:(\d+)″)?", size)]
    area = ft[0] * ft[1]
    return "S" if area < 110 else "M" if area < 180 else "L"


lay = requests.get(f"{API}/fit/layouts/{LID}", headers=H).json()
ops = [(r, c, o) for r in lay["rooms"] for c in r["categories"] for o in c["options"]]
used = {o["picture"].get("id") for _, _, o in ops if o["picture"]} | {str(o["picture"].get("src") or o["picture"].get("url")) for _, _, o in ops if o["picture"]}
have = sum(1 for _, _, o in ops if o["picture"])
cards = list(db.fit_cards.find({"kind": "db", "status": {"$in": ["Approved", "Pre-approved"]}}, {"_id": 0}))
cands = []
for r, c, o in ops:
    if o["picture"]:
        continue
    f, rb, rcs = FIELD[c["category"]], band(r["size"]), rooms_ok(r["name"], c["category"], o["type"])
    for x in cards:
        t, lv = x.get(f) or {}, x.get("level_clip") or {}
        tv = (t.get("v") or "").lower() == o["type"].lower() and t.get("p", 0) >= P
        tv2 = os.environ.get("FM2_V2") and (t.get("v2") or "").lower() == o["type"].lower() and t.get("p2", 0) >= P
        if x.get("room_class") not in rcs or not (tv or tv2):
            continue
        t = {"p": t.get("p") if tv else t.get("p2", 0)}
        if lv.get("v") != o["level"] or lv.get("p", 0) < 0.6 or SIZE.index(x.get("size_band") or "L") > SIZE.index(rb):
            continue
        pk = PRES.get(c["category"])
        if pk and (x.get("presence") or {}).get(pk, 0) < 0.5:
            continue
        cands.append((t["p"] * lv["p"], r, c, o, x))
cands.sort(key=lambda z: -z[0])
done, picked, taken = [], set(), set()
for score, r, c, o, x in cands:
    if have + len(done) >= TARGET * len(ops) / 100 and not DRY:
        break
    if o["id"] in picked or x["id"] in taken or x["id"] in used or [o["id"], x["id"]] in EX["pairs"] or o["id"] in EX["oids"] or x["id"] in EX["pics"]:
        continue
    if ONLY and f"{o['id']}:{x['id']}" not in ONLY:
        continue
    lib = requests.get(f"{API}/fm2/library", headers=H, params={"option": o["id"], "q": None, "room": x["room_class"], "level": o["level"]}).json()
    w = next((k["warnings"] for k in lib["cards"] if k["id"] == x["id"]), None)
    if w is None:  # not on the first page — check warnings via a dry choose is not possible; compute by asking the library for its exact room/size
        lib = requests.get(f"{API}/fm2/library", headers=H, params={"option": o["id"], "room": x["room_class"], "level": o["level"], "size": x.get("size_band")}).json()
        w = next((k["warnings"] for k in lib["cards"] if k["id"] == x["id"]), ["not checkable"])
    if w:
        continue
    picked.add(o["id"])
    taken.add(x["id"])
    row = {"oid": o["id"], "room": r["name"], "size": r["size"], "category": c["category"], "type": o["type"], "level": o["level_label"], "caption": o["caption"], "picture_id": x["id"],
           "card": {"room": x["room_class"], "size": x.get("size_band"), "type": (x.get(FIELD[c["category"]]) or {}).get("v"), "level": x["level_clip"]["v"]}, "score": round(score, 2)}
    if not DRY:
        res = requests.post(f"{API}/fm2/options/{o['id']}/choose", headers=H, json={"picture_id": x["id"]}).json()
        assert res.get("ok") and not res["warnings"], res
        row["also_used"] = res["also_used"]
    done.append(row)
print(json.dumps({"options": len(ops), "had": have, "new": len(done), "pct": round(100 * (have + len(done)) / len(ops), 1), "candidates": len(cands)}))
os.makedirs("/app/test_reports/fm2", exist_ok=True)
json.dump(done, open("/app/test_reports/fm2/curation_choices.json" if not DRY else "/tmp/curation_dry.json", "w"), indent=1, ensure_ascii=False)
