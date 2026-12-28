"""CONF3 fixture 'uitest CONF3' — a production-shaped VV flat (test-only): tower Olive, model with "Living Room & Dining Area" 17′ × 9′ 11″,
Master Bedroom and Balcony; UPPER-CASE categories, unnamed defaults ("Product" / "Pattern"), shared tower categories / products / patterns
("From tower"), a Balcony whose only pattern is a shared unnamed one; family A hearts the "Ivory Neo-classical" vibe as the Living room look
(+ one product) — the Owner's live screen. Family B: the same flat shape, nothing hearted. 0 paid AI.
Run: python e1_tests/uitest_conf3_fixture.py   ·   --drop"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop as drop_card1, pics  # noqa: E402

NAME = "uitest CONF3"
OUT = "/app/memory/product/conf3/fixture.json"
LIVING, MASTER, BALC = "Living Room & Dining Area", "Master Bedroom", "Balcony"


def drop():
    drop_card1(NAME)


def cats(o, mid, sid, names):
    return {c["name"]: c["id"] for c in o.post(f"/vv/models/{mid}/spaces/{sid}/categories", json={"names": names}).json()["categories"]}


def make():
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": NAME}).json()
    ol = next(t["id"] for t in p["towers"] if t["name"] == "Olive")
    o.post(f"/vv/towers/{ol}/paste", json={"text": "1101\n1102"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{ol}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{ol}/models", json={"ref_unit_id": fl["1101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": LIVING, "size_l": 17, "size_w": 9 + 11 / 12}, {"name": MASTER, "size_l": 13, "size_w": 11},
                                                                {"name": BALC, "size_l": 8, "size_w": 4}]}).json()
    mid, sp = m["id"], {s["name"]: s["id"] for s in m["spaces"]}
    o.post(f"/vv/models/{mid}/spaces/{sp[LIVING]}/patterns", files=pics(3, 510))  # unnamed; first in order = default "Pattern"
    o.post(f"/vv/models/{mid}/spaces/{sp[MASTER]}/patterns", files=pics(3, 520))
    o.post(f"/vv/shared/tower/{ol}/patterns", params={"space": BALC}, files=pics(1, 530))  # Balcony: only a shared, unnamed pattern
    lc = cats(o, mid, sp[LIVING], ["TV FEATURE WALL", "FALSE CEILING", "SOFA FEATURE WALL", "SEATING CONFIGURATION", "LOUNGE CHAIR", "CHAIRS"])
    bc = cats(o, mid, sp[BALC], ["TEAK LATTICE", "FALSE CEILING"])
    mc = cats(o, mid, sp[MASTER], ["BED", "WARDROBE"])
    seed = 600
    for cid in list(lc.values()) + list(bc.values()) + [mc["BED"]]:  # WARDROBE left empty → "1 to choose"
        seed += 10
        o.post(f"/vv/categories/{cid}/products", files=pics(2, seed))
    for cname in ("TV FEATURE WALL", "SOFA FEATURE WALL"):  # named like the live defaults
        it = db.vv_items.find_one({"kind": "product", "cat_id": lc[cname]}, sort=[("order", 1)])
        o.patch(f"/vv/products/{it['id']}", json={"name": f"OLIVE / {cname.split()[0]} WALLS".replace("SOFA", "FEATURE").replace("TV", "TV")})
    sh = o.post(f"/vv/shared/tower/{ol}/categories", json={"space": LIVING, "names": ["FALSE CEILING"]})
    every = o.get("/vb1/boards").json()["every"]
    board = next((b for b in every if b.get("title") == "Ivory Neo-classical"), None)
    out = {"project": p["project"]["id"], "tower": ol, "model": mid, "spaces": sp, "shared_status": sh.status_code, "board": board and board.get("code"), "families": {}}
    for case, code in (("A", "1101"), ("B", "1102")):
        f = o.post("/families", json={"name": f"{NAME} {case}", "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}", "unit_id": fl[code], "consent": True}).json()
        fid = f.get("id") or f.get("family", {}).get("id")
        db.projects.update_one({"id": fid, "kind": "family"}, {"$set": {"project_scope": p["project"]["id"]}})  # a VV customer, like live
        s = o.post(f"/families/{fid}/present").json()
        out["families"][case] = {"family": fid, "flat": code, "present": f"/present/{s['id']}", "session": s["id"]}
    sid = out["families"]["A"]["session"]
    if board:
        r = o.post(f"/card1/{sid}/heart", json={"key": f"board:{board['code']}", "kind": "board", "title": board.get("title") or "Ivory Neo-classical",
                                                  "asset_id": board.get("asset_id"), "rooms": [sp[LIVING]], "look": True, "source": "Vibe Board", "planner": "vb1"})
        out["look_heart"] = r.status_code
    it = db.vv_items.find_one({"kind": "product", "cat_id": lc["CHAIRS"]}, sort=[("order", -1)])
    r = o.post(f"/card1/{sid}/heart", json={"key": f"product:{it['id']}", "kind": "product", "title": it.get("name") or "", "asset_id": it.get("asset_id"),
                                              "rooms": [sp[LIVING]], "category_id": lc["CHAIRS"]})
    out["product_heart"] = r.status_code
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1)
    return out


if __name__ == "__main__":
    drop()
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
