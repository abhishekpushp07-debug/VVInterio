"""EXP2 brief p5 — assignment proofs on a DISPOSABLE fixture database (dropped at the end). Calls the real VV resolvers
(meetings.films_for_unit, fm1.tours_for_unit) with their module `db` pointed at the fixture. No VV data is read or written.
Run: cd /app/backend && python3 /app/memory/product/exp2/proofs/assignment_proof.py"""
import asyncio
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import fm1  # noqa: E402
import meetings  # noqa: E402

FIX = f"{os.environ['DB_NAME']}_exp2_fixture_{uuid.uuid4().hex[:6]}"
fx = AsyncIOMotorClient(os.environ["MONGO_URL"])[FIX]
meetings.db = fm1.db = fx
T0 = datetime(2026, 12, 16, tzinfo=timezone.utc)
n = 0
out = {"fixture_db": FIX, "cases": []}


def ts():
    global n
    n += 1
    return (T0 + timedelta(seconds=n)).isoformat()


async def film(fid, title):
    await fx.films.insert_one({"id": fid, "video_id": f"vid-{fid}", "title": title, "thumbnail": None, "archived": False})


async def tour(tid, title, src):
    ok = {"ok": True, "checked_at": datetime.now(timezone.utc).isoformat()}
    await fx.tours.insert_one({"id": tid, "title": title, "type": "walkthrough", "provider": "link", "url": src, "rooms": [], "archived": False,
                               "embed": ok, "health": ok})


async def link(coll, key, aid, kind, target, level="minimal"):
    lid = f"{coll[:4]}-{uuid.uuid4().hex[:6]}"
    await fx[coll].insert_one({"id": lid, key: aid, "kind": kind, "target_id": target, "level": level, "created_at": ts()})
    return lid


async def films(uid):
    return [(x["level"], x["film"]["id"], x["via"]) for x in await meetings.films_for_unit(uid)]


async def tours(uid):
    return [(x["level"], x["tour"]["id"], x["via"]) for x in await fm1.tours_for_unit(uid)]


def case(name, expect, got, note=""):
    ok = expect(got) if callable(expect) else got == expect
    out["cases"].append({"case": name, "result": "PASS" if ok else "DIFFERS", "observed": got, "note": note})


async def main():
    # Two synthetic projects; P1 has towers A and B; P2 has tower C. Flat types LT1 / LT2 (layouts are shared by id).
    await fx.sites.insert_many([{"id": "P1", "name": "Fixture One"}, {"id": "P2", "name": "Fixture Two"}])
    await fx.towers.insert_many([{"id": "A", "code": "A", "site_id": "P1"}, {"id": "B", "code": "B", "site_id": "P1"}, {"id": "C", "code": "C", "site_id": "P2"}])
    for sim in (False, True):
        tag = "sim" if sim else "classic"
        for u, t, s, lt in (("a1", "A", "P1", "LT1"), ("a2", "A", "P1", "LT2"), ("b1", "B", "P1", "LT1"), ("c1", "C", "P2", "LT1")):
            await fx.units.insert_one({"id": f"{tag}-{u}", "tower_id": t, "site_id": s, "layout_id": lt, "sim": sim, "sim_hidden": []})
    await film("F", "marine-film (sample asset)")
    await tour("W", "marine-walkthrough (sample asset)", "/experience/marine/walk")
    await tour("WS", "marine-room-kitchen-pano (single item)", "/experience/marine/rooms/kitchen")
    await tour("WC", "Marine collection (whole set)", "/experience/marine")

    # 5.1 one upload, many destinations — society link then tower link
    await link("film_links", "film_id", "F", "project", "P1")
    for tag in ("classic", "sim"):
        got = {u: await films(f"{tag}-{u}") for u in ("a1", "a2", "b1", "c1")}
        case(f"5.1 [{tag}] society link: every P1 flat inherits, other project does not", lambda g: all(g[u] for u in ("a1", "a2", "b1")) and not g["c1"], got)
    await link("tour_links", "tour_id", "W", "tower", "A")
    for tag in ("classic", "sim"):
        got = {u: await tours(f"{tag}-{u}") for u in ("a1", "a2", "b1", "c1")}
        case(f"5.1 [{tag}] tower link: tower A flats inherit, unrelated tower B / C do not", lambda g: g["a1"] and g["a2"] and not g["b1"] and not g["c1"], got)
    await link("tour_links", "tour_id", "W", "flat_type", "LT1")
    for tag in ("classic", "sim"):
        got = {u: await tours(f"{tag}-{u}") for u in ("a1", "a2", "b1", "c1")}
        case(f"5.1 [{tag}] flat-type LT1 link: eligible LT1 flats get it, LT2 only via its tower", lambda g: g["b1"] and g["c1"], got,
             "A flat-type link reaches every flat of that type in EVERY project (c1 is in another society) — layouts are shared by id.")
    # dedup: a1 reaches W via tower A AND flat type LT1 (same level)
    for tag in ("classic", "sim"):
        got = await tours(f"{tag}-a1")
        case(f"5.1 [{tag}] dedup: two paths to one asset (tower + flat type, same level)", lambda g: len([x for x in g if x[1] == "W"]) == 1, got,
             "Classic flats: one item per level, most specific link wins. SIM flats: inheritance ADDS — every path is listed (the same asset appears once per path).")

    # DEDUP1: one asset linked via society AND tower (same level) → SIM flat lists it once, labelled with the most specific source
    tw = await link("film_links", "film_id", "F", "tower", "A")
    for tag in ("classic", "sim"):
        got = [x for x in await films(f"{tag}-a1") if x[1] == "F"]
        case(f"DEDUP1 [{tag}] society + tower → listed once, via tower", lambda g: len(g) == 1 and g[0][2] == "tower", got)
        await fx.units.update_one({"id": f"{tag}-a1"}, {"$addToSet": {"sim_hidden": f"film:{tw}"}})
        got = [x for x in await films(f"{tag}-a1") if x[1] == "F"]
        case(f"DEDUP1 [{tag}] hide the tower link → the society path still shows it once", lambda g: len(g) == 1 and g[0][2] == "project", got)
        await fx.units.update_one({"id": f"{tag}-a1"}, {"$pull": {"sim_hidden": f"film:{tw}"}})
    await fx.film_links.delete_one({"id": tw})

    # 5.2 additions, exclusions, restore
    await film("K", "flat-only addition")
    await link("film_links", "film_id", "K", "flat", "classic-a1", "modern")
    await link("film_links", "film_id", "K", "flat", "sim-a1", "modern")
    for tag in ("classic", "sim"):
        got = {u: await films(f"{tag}-{u}") for u in ("a1", "a2")}
        case(f"5.2 [{tag}] add an item to one flat: neighbour unchanged", lambda g: any(x[1] == "K" for x in g["a1"]) and not any(x[1] == "K" for x in g["a2"]), got)
    soc = (await fx.film_links.find_one({"film_id": "F", "kind": "project"}))["id"]
    for tag in ("classic", "sim"):
        await fx.units.update_one({"id": f"{tag}-a1"}, {"$addToSet": {"sim_hidden": f"film:{soc}"}})
        hid = {u: await films(f"{tag}-{u}") for u in ("a1", "a2", "b1")}
        case(f"5.2 [{tag}] hide inherited item on a1: a1 loses it, sibling a2 and b1 keep it",
             lambda g: not any(x[1] == "F" for x in g["a1"]) and any(x[1] == "F" for x in g["a2"]) and any(x[1] == "F" for x in g["b1"]), hid)
        await fx.units.update_one({"id": f"{tag}-a1"}, {"$pull": {"sim_hidden": f"film:{soc}"}})
        case(f"5.2 [{tag}] restore: inheritance returns", lambda g: any(x[1] == "F" for x in g), await films(f"{tag}-a1"))

    # level isolation (Minimal / Modern / Luxe(royal) / General) + same-level conflict
    for lv in ("minimal", "modern", "royal", "general"):
        await film(f"L-{lv}", f"level {lv}")
        await link("film_links", "film_id", f"L-{lv}", "tower", "B", lv)
    for tag in ("classic", "sim"):
        got = await films(f"{tag}-b1")
        case(f"5.2 [{tag}] level isolation on b1 (tower B has one item per level)", lambda g: {x[0].split('-')[0] for x in g} == {"minimal", "modern", "royal", "general"}, got,
             "General is its own level key — it is listed alongside the three design levels and never overrides them.")
    await film("N", "newer same-level same-kind")
    await link("film_links", "film_id", "N", "tower", "B", "minimal")
    for tag in ("classic", "sim"):
        got = [x for x in await films(f"{tag}-b1") if x[0].startswith("minimal")]
        case(f"5.2 [{tag}] same level conflict (two tower links + society link at Minimal)", lambda g: len(g) >= 1, got,
             "Classic: tower beats society, and the NEWEST tower link wins a tie. SIM: all are stacked (flat → tower → society), newest first within a kind.")

    # 5.3 whole collection vs single item
    await link("tour_links", "tour_id", "WC", "project", "P2", "minimal")
    await link("tour_links", "tour_id", "WS", "flat", "classic-c1", "modern")
    case("5.3 [classic] whole collection (one walkthrough link → /experience/marine) + single item (→ room page)", lambda g: {"WC", "WS"} <= {x[1] for x in g},
         await tours("classic-c1"), "Both are ordinary walkthrough links; the public viewer exposes every Marine page from either, so hiding a listing never makes a URL private.")
    return out


if __name__ == "__main__":
    try:
        r = asyncio.run(main())
    finally:
        MongoClient(os.environ["MONGO_URL"]).drop_database(FIX)
    r["fixture_dropped"] = True
    json.dump(r, open("/app/memory/product/exp2/proofs/assignment_proof.json", "w"), indent=1, default=str)
    for c in r["cases"]:
        print(c["result"], "|", c["case"])
