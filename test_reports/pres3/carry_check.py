"""PRES3 Q-769: make 10 changes (off / add / custom / swap) on the P-101 proof family, then check the new Selection PDF (dry run, nothing saved) matches Review exactly.
Usage: python carry_check.py [--check | --revert]"""
import asyncio
import os
import re
import sys

import requests
from dotenv import dotenv_values

sys.path.insert(0, "/app/backend")
E = dotenv_values("/app/backend/.env")
for k, v in E.items():
    os.environ.setdefault(k, v)
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
FID = "64591245f038"
H = {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]}


def cz():
    return requests.get(f"{BASE}/families/{FID}/customise", headers=H).json()


def op(**b):
    r = requests.patch(f"{BASE}/families/{FID}/selection", headers=H, json={"version": cz()["version"], **b})
    assert r.status_code == 200, r.text
    return r.json()


def changes():
    d = cz()
    room = {r["room_id"]: r for r in d["rooms"]}
    op(op="item_off", target_id="BED01:side-tables", value="off")
    op(op="item_off", target_id="MBR01:dresser", value="off")
    op(op="item_off", target_id=room["MBR01"]["touches"][4]["key"], value="off")
    fr = requests.get(f"{BASE}/families/{FID}/catalogue", headers=H, params={"room_id": "KIT01", "q": "fridge"}).json()["items"][0]
    op(op="lib_add", room_id="KIT01", item_key=fr["key"])
    lamp = requests.get(f"{BASE}/families/{FID}/catalogue", headers=H, params={"room_id": "LIV01", "family": "ottoman"}).json()["items"][1]
    op(op="lib_add", room_id="LIV01", item_key=lamp["key"])
    op(op="custom_add", room_id="LIV01", value="Swing jhula", note="Brass chain, 4 ft")
    op(op="custom_add", room_id="BAL01", value="Planter stand", note="Three tiers, powder-coated")
    cid = next(x["id"] for r in cz()["rooms"] if r["room_id"] == "LIV01" for x in r["custom"] if x["name"] == "Swing jhula")
    op(op="custom_edit", target_id=cid, note="Brass chain, 4 ft · teak seat")
    alt = requests.get(f"{BASE}/families/{FID}/customise/options", headers=H, params={"room_id": "BED02", "slot_id": "bed"}).json()
    pick = next(o for o in alt["matches"] + alt["more"] if o["key"] != (room["BED02"]["lines"][0]["item"] or {}).get("key"))
    op(op="swap", room_id="BED02", slot_id="bed", item_key=pick["key"])
    op(op="item_off", target_id=room["LIV01"]["touches"][0]["key"], value="off")


def revert():
    d = cz()
    for r in d["rooms"]:
        for x in r["custom"]:
            op(op="custom_remove", target_id=x["id"])
        for e in r["extras"]:
            if e.get("source") == "add":
                op(op="extra_remove", target_id=e["id"])
        for x in r["lines"] + r["touches"]:
            if x["off"]:
                op(op="item_off", target_id=x["key"], value="on")
        for x in r["lines"]:
            if x["changed"]:
                op(op="restore", room_id=r["room_id"], slot_id=x["slot_id"])


async def pdf_text():
    import pymupdf
    from selection import context
    from selreview import snapshot
    from selpdf_v2 import build_v2
    c = await context(FID)
    s = await snapshot(c, {"name": "Carry check"})
    s["date"] = "dry run"
    data, _ = await build_v2({**s, "rooms": [dict(r) for r in s["rooms"]]}, "SEL-DRYRUN", "https://example.invalid", None)
    open("/app/test_reports/pres3/carry_check.pdf", "wb").write(data)
    return " ".join(p.get_text() for p in pymupdf.open("pdf", data)), s


def norm(t):
    return re.sub(r"\s+", " ", t).lower()


if __name__ == "__main__":
    if "--revert" in sys.argv:
        revert()
        print("reverted")
        raise SystemExit
    if "--check" not in sys.argv:
        changes()
    rv = requests.get(f"{BASE}/families/{FID}/review", headers=H).json()
    text, snap = asyncio.run(pdf_text())
    t = norm(text)
    wrong = []
    for r in rv["rooms"]:
        for g in r["groups"]:
            for x in g["items"]:
                title = norm(x["title"])[:28]
                if not x["off"] and title not in t:
                    wrong.append(f"missing in PDF: {r['room']} · {x['title']}")
                if x["off"] and norm(x["title"]) not in norm(" ".join(next(s for s in snap["rooms"] if s["room"] == r["room"])["not_taking"])):
                    wrong.append(f"off item not listed as not taking: {x['title']}")
                if x.get("remarks") and norm(x["remarks"])[:20] not in t:
                    wrong.append(f"remarks missing: {x['title']}")
    n = sum(len(g["items"]) for r in rv["rooms"] for g in r["groups"])
    off = sum(x["off"] for r in rv["rooms"] for g in r["groups"] for x in g["items"])
    print({"review_items": n, "not_taking": off, "pdf_pages": text.count("SEL-DRYRUN"), "wrong": wrong})
