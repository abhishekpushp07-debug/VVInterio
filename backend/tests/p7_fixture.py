"""Cycle 7 fixture: Green Meadows C-1102 family with chosen style, 2 swaps, 1 extra, retained Sofa, deferred Balcony."""
import os

from dotenv import load_dotenv
from pymongo import MongoClient
from smoke_api import call

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def op(tok, fid, body):
    v = call("GET", f"/families/{fid}/customise", token=tok)[1]["version"]
    s, r = call("PATCH", f"/families/{fid}/selection", {"version": v, **body}, tok)
    assert s == 200, r
    return r


def fixture(tok, name, mobile, swaps=2, extra=True):
    u = db.units.find_one({"label": "C-1102", "site_id": "dcd379aacebe"})
    s, f = call("POST", "/families", {"name": name, "mobile": mobile, "unit_id": u["id"], "brief": "Warm wood, calm linen"}, tok)
    assert s == 200, f
    fid, rooms = f["id"], f["flats"][0]["rooms"]
    liv = next(r for r in rooms if r["area_type"] == "living")
    bal = next(r for r in rooms if r["area_type"] == "balcony")
    call("PATCH", f"/families/{fid}/rooms", {"unit_id": u["id"], "room_id": liv["room_id"], "retained": "Sofa"}, tok)
    call("PATCH", f"/families/{fid}/rooms", {"unit_id": u["id"], "room_id": bal["room_id"], "scope": "deferred"}, tok)
    op(tok, fid, {"op": "choose", "style_id": "minimal-1"})
    cz = call("GET", f"/families/{fid}/customise", token=tok)[1]
    done, picked = 0, []
    for r in cz["rooms"]:
        for line in r["lines"]:
            if done >= swaps or line["retained"]:
                continue
            al = call("GET", f"/families/{fid}/customise/alternatives?room_id={r['room_id']}&slot_id={line['slot_id']}", token=tok)[1]
            alt = next((i for i in al["items"] if i["key"] != line["item"]["key"]), None)
            if alt:
                op(tok, fid, {"op": "swap", "room_id": r["room_id"], "slot_id": line["slot_id"], "item_key": alt["key"]})
                picked.append((r["room_id"], line["slot_id"], alt["key"]))
                done += 1
    if extra:
        r = cz["rooms"][0]
        op(tok, fid, {"op": "extra_add", "room_id": r["room_id"], "item_key": r["lines"][0]["item"]["key"]})
    return {"id": fid, "unit_id": u["id"], "living": liv["room_id"], "balcony": bal["room_id"], "swaps": picked}
