# M5.7i: the no-spend composer respects the caps from what approved boards show (not from pools) and skips Rejected / reuse-blocked pictures
import json
import subprocess

from fm2_helpers import DB

PROBE = r'''
import asyncio, json, sys
sys.path.insert(0, "/app/backend"); sys.path.insert(0, "/app/backend/scripts")
from dotenv import load_dotenv; load_dotenv("/app/backend/.env")
from mbr3_rescue import CAP, compose_ok, usage
async def m():
    hero_use, used = await usage()
    a = json.loads(sys.argv[1])
    out = {"cap": CAP, "hero_max": max(hero_use.values()), "used_of": {p: used.get(p, 0) for p in a["ids"]}}
    for k, got in a["cases"].items():
        out[k] = await compose_ok(got, hero_use, used)
    print(json.dumps(out))
asyncio.run(m())
'''


def _shown():
    use = {}
    for b in DB.boards.find({"mb23": True, "mb23_status": "approved"}, {"mb23_credit_render": 1}):
        r = DB.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"used": 1}) or {}
        for v in (r.get("used") or {}).values():
            if v.startswith("picture:"):
                use[v[8:]] = use.get(v[8:], 0) + 1
    return use


def test_compose_caps_and_blocked():
    use = _shown()
    busy = next(p for p, n in use.items() if n >= 3)
    clean = next(p["id"] for p in DB.pictures.find({"status": "Approved", "reuse_blocked": {"$exists": False}, "asset_id": {"$exists": True}}, {"id": 1}) if p["id"] not in use)
    blocked = DB.pictures.find_one({"reuse_blocked": {"$exists": True}, "status": "Approved"}, {"id": 1})["id"]
    g = lambda *ids: {"hero": {"picture_id": ids[0]}, **{f"r{i}": {"picture_id": x} for i, x in enumerate(ids[1:])}}
    cases = {"clean": g(clean), "busy_hero": g(busy), "busy_tile": g(clean, busy), "rejected": g(clean, "c1dd55cefecc"), "blocked": g(clean, blocked)}
    out = json.loads(subprocess.run(["python", "-c", PROBE, json.dumps({"cases": cases, "ids": [busy, clean]})], capture_output=True, text=True, timeout=120).stdout)
    assert out["cap"] == 3 and out["used_of"][busy] == use[busy] >= 3 and out["used_of"][clean] == 0
    assert out["hero_max"] <= 3  # REQ-1130 holds today (mbr5/hero_over3_move2.json is empty)
    assert out["clean"] is True and not (out["busy_hero"] or out["busy_tile"] or out["rejected"] or out["blocked"])


def test_composers_use_the_caps():
    src = open("/app/backend/scripts/mbr3_fix.py").read() + open("/app/backend/scripts/mbr3_rescue.py").read()
    assert src.count("not await compose_ok(got, hero_use,") == 2 and "await usage(skip_code=code)" in src and '"reuse_blocked": {"$exists": False}' in src
    assert json.load(open("/app/memory/product/mbr5/hero_over3_move2.json"))["hero_over_3"] == {}
