"""Production content pack (add-only, insert by id): FIT1 picture cards + the Owner's own flat type OWNER-3BHK in the flat-type LIBRARY
(no project, no flats, no families) with its 2D plan and judge-passed VV visualisation pictures. Fitted options and HOT1 looks for it are built
at boot from these records. Export (preview): python prod_pack.py export → seed_data/production_pack.json.gz"""
import gzip
import os

from bson import json_util

PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_data", "production_pack.json.gz")
SHIPPED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_data", "shipped_v8_ids.json")  # v14: ids of the last pack production imported
VERSION = 15  # v15: M5.7h guarded fixes for 9 shipped boards: MB-216 rejected (hidden), and 8 "Goan Coastal Porch" boards retitled to their room (name_was kept), shipped with their "-n1" render; replaced only where production still holds the v8 copy; their FOOT1/TITLE1 swaps are superseded. v14: MBR5 full-resolution fix (M5.7) — rows no pack ever shipped (production holds v8: seed_data/shipped_v8_ids.json) travel as their live reviewed copy, and rejected ones are left out; shipped rows stay add-only; + TITLE1 guarded swaps chained after the FOOT1 swap (arch titles clear of the swatches, pixel-identical outside the title band). v13: + the 21 boards approved in MBR5 (Master bedroom / Living / Dining) with their AI pictures, add-only; v12 swaps + MB-002 fix kept. v12: + FOOT1 guarded render swaps — the reviewed posters re-rendered with the single "MB-xxx" footer (pixel-identical outside the footer); production's credited render is swapped only where its board still matches the copy this pack leaves, never over an Owner edit; add-only otherwise. v11: + the 30 boards approved in MBR4 (AI photos for the remaining held boards), add-only; v10 rules (incl. the guarded MB-002 fix) kept. v10: + one guarded fix — MB-002 (shipped in v8) recomposed in the MBR3 content re-check: replaced only where production still holds the exact v8 copy (never over an Owner edit); v9: + MBR3 approved boards (AI-made photos for Pooja / Kitchen / Kids room / Study), their reviewed renders, and the cited AI pictures + their assets (add-only); v8: + MBR2 rescued / edge-fixed approved boards and their reviewed renders (add-only); v7: + TOUR1 library entries (Marine hosted walkthrough, Atelier film) with their cover assets, linked to no flat; v6: + MB23R approved library boards with only their reviewed, credited poster render (+ the kits / textures / render images they use); v5: + FM4-B visually reviewed fit cards (travel with the pictures pack v5); v4: + FM4-A visually reviewed fit cards (travel with the pictures pack v4); v3: + FM2b-R visually approved pictures and the review verdicts (fm2b_review); v2: + FM2 curation of OWNER-3BHK (fit_cur option choices / captions, fit_flat pins / hidden / order / Made for your flat)
OWNER_CODE = "OWNER-3BHK"
ENV_DO_NOT_COPY = ("GAL1_ALLOW_LOOPBACK",)  # IND2: preview-only settings — never copy them into the production environment (the gallery reader ignores it in production anyway)
ORDER = ("assets", "layouts", "layout_revs", "plan_files", "eng0_pictures", "fit_cards", "fit_cur", "fit_flat", "fm2b_review", "board_cutouts", "board_materials", "boards", "poster_renders", "tours")


def read_pack(path=PACK):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json_util.loads(f.read())


FIX_BOARD_CODES = ["MB-002"]  # v10: shipped boards corrected by staff action in preview (MBR3 content re-check)
FIX_V15 = ["MB-216", "MB-240", "MB-241", "MB-242", "MB-243", "MB-244", "MB-245", "MB-472", "MB-473"]  # v15: M5.7h — the fix doc carries the live board (its render travels as a row)
FIX_BOARD_CODES += FIX_V15


def doc_hash(x):
    import hashlib
    return hashlib.sha256(json_util.dumps({k: v for k, v in x.items() if k != "_id"}, sort_keys=True).encode()).hexdigest()


async def apply_fixes(d, fixes):
    """v10: replace a shipped record only if production still holds exactly the copy an earlier pack shipped; otherwise keep production's."""
    done = []
    for f in fixes:
        cur = await d[f["collection"]].find_one({"id": f["id"]}, {"_id": 0})
        if cur is not None and doc_hash(cur) == f["was"]:
            await d[f["collection"]].replace_one({"id": f["id"]}, f["doc"])
            done.append(f["id"])
    return done


async def apply_swaps(d, swaps):
    """v12 FOOT1: point a board at its re-rendered poster only if production's board is still exactly the copy this pack leaves and still credits the old render."""
    done = []
    for sw in swaps:
        cur = await d.boards.find_one({"id": sw["board_id"]}, {"_id": 0})
        if cur is None or doc_hash(cur) != sw["was"] or cur.get("mb23_credit_render") != sw["old"]:
            continue
        if not await d.assets.find_one({"id": sw["asset"]["id"]}, {"_id": 1}):
            await d.assets.insert_one(dict(sw["asset"]))
        if not await d.poster_renders.find_one({"id": sw["render"]["id"]}, {"_id": 1}):
            await d.poster_renders.insert_one(dict(sw["render"]))
        k = sw.get("kind", "foot1")  # v14: "title1" swaps chain after the FOOT1 one
        await d.poster_renders.update_one({"id": sw["old"]}, {"$set": {"outdated": True, f"{k}_replaced_by": sw["render"]["id"]}})
        await d.boards.update_one({"id": sw["board_id"]}, {"$set": {"mb23_credit_render": sw["render"]["id"], f"{k}_at": sw["at"]}})
        done.append(sw["code"])
    return done


async def import_pack(target=None, path=PACK):
    from core import db as default_db, now_iso
    d = target if target is not None else default_db
    if not os.path.exists(path):
        return "skipped — no production pack"
    from starlette.concurrency import run_in_threadpool
    p = await run_in_threadpool(read_pack, path)
    c = p["collections"]
    for name in ORDER:
        try:  # two replicas booting together: the unique id makes the second insert a no-op
            await d[name].create_index("id", unique=True)
        except Exception:
            pass
    lay = (c.get("layouts") or [None])[0]
    if lay and await d.layouts.find_one({"code": OWNER_CODE, "site_id": None, "id": {"$ne": lay["id"]}}, {"_id": 1}):
        c = {k: v for k, v in c.items() if k not in ("layouts", "layout_revs", "plan_files")}  # a library OWNER-3BHK already exists — keep it as it is
    added = {}
    for name in ORDER:
        docs = c.get(name) or []
        have = set()
        ids = [x["id"] for x in docs]
        for i in range(0, len(ids), 1000):
            have |= {x["id"] async for x in d[name].find({"id": {"$in": ids[i:i + 1000]}}, {"_id": 0, "id": 1})}
        new = [dict(x) for x in docs if x["id"] not in have]
        for i in range(0, len(new), 500):
            try:
                await d[name].insert_many(new[i:i + 500], ordered=False)
            except Exception:  # BulkWriteError on an id another replica just inserted
                pass
        added[name] = len(new)
    fixed = await apply_fixes(d, p.get("fixes") or [])
    swapped = await apply_swaps(d, p.get("swaps") or [])
    await d.boot_meta.update_one({"id": "production_pack"}, {"$set": {"id": "production_pack", "version": p["version"], "exported_at": p["exported_at"],
                                                                      "last_import_at": now_iso(), "last_added": added, "last_fixed": fixed, "last_swapped": swapped}, "$inc": {"imports": 1}}, upsert=True)
    return "production pack v%s: " % p["version"] + ", ".join(f"+{n} {k}" for k, n in added.items()) + f" (insert by id only; {len(fixed)} guarded fixes; {len(swapped)} guarded render swaps)"


def export(path=PACK):
    from datetime import datetime, timezone

    from dotenv import load_dotenv
    from pymongo import MongoClient
    import pictures_pack
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    proof = d.sites.find_one({"name": {"$regex": "^VV Proof — Owner plan"}}, {"_id": 0, "id": 1})
    lay = d.layouts.find_one({"code": OWNER_CODE, "site_id": proof["id"]}, {"_id": 0})
    lid = lay["id"]
    lay = {**lay, "site_id": None, "owner_plan": True, "test_only": False}  # library-level in production: "First used in" = Flat-type library
    revs = list(d.layout_revs.find({"layout_id": lid}, {"_id": 0}))
    plans = list(d.plan_files.find({"layout_id": lid, "kind": "2d", "deleted_at": None}, {"_id": 0}))
    assets = list(d.assets.find({"id": {"$in": [x["asset_id"] for x in plans]}}, {"_id": 0}))
    review = list(d.fm2b_review.find({}, {"_id": 0}))
    ok = {x["picture_id"] for x in review if x["verdict"] == "approved"}
    vv = [x for x in d.eng0_pictures.find({"judge.pass": True, "archived": {"$exists": False}, "$or": [{"slot_id": {"$regex": "^own-"}}, {"id": {"$in": list(ok)}}]}, {"_id": 0})
          if not x.get("fm2b") or x["id"] in ok]  # FM2b generated pictures travel only when visually approved
    pack_pics = {x["id"] for x in pictures_pack.read_pack()["collections"]["pictures"]}
    cards = [x for x in d.fit_cards.find({"kind": "db"}, {"_id": 0}) if x["id"] in pack_pics]
    cards += list(d.fit_cards.find({"kind": "vv", "id": {"$in": [x["id"] for x in vv]}}, {"_id": 0}))
    cur = [{**x, "note": None, "hist": []} for x in d.fit_cur.find({"oid": {"$regex": "^own-"}, "id": {"$exists": True}}, {"_id": 0})]  # staff notes / history stay in preview
    flat = [{**x, "hist": []} for x in d.fit_flat.find({"layout_id": lid, "id": {"$exists": True}}, {"_id": 0})]
    mb = list(d.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0}))
    rend = list(d.poster_renders.find({"id": {"$in": [x["mb23_credit_render"] for x in mb]}}, {"_id": 0}))  # approved posters only: the render that was reviewed and credited
    import json
    shipped = {k: set(v) for k, v in json.load(open(SHIPPED))["ids"].items()}
    sb = shipped["boards"]
    by_render = {x["mb23_credit_render"]: x for x in mb}
    swap_r = {r["id"]: r for r in rend if (r.get("foot1_of") or r.get("title1_of")) and by_render[r["id"]]["id"] in sb and by_render[r["id"]]["code"] not in FIX_V15}  # v12/v14: re-renders of shipped boards travel only as guarded swaps
    rend = [r for r in rend if r["id"] not in swap_r]
    used = {i["asset_id"] for x in mb for i in x.get("images") or []} | {a for x in mb for a in (x.get("material_kit") or []) + (x.get("cutout_kit") or [])}
    cuts = list(d.board_cutouts.find({"asset_id": {"$in": list(used)}}, {"_id": 0}))
    mats = list(d.board_materials.find({"asset_id": {"$in": list(used)}}, {"_id": 0}))
    assets += list(d.assets.find({"id": {"$in": list(used) + [r["asset_id"] for r in rend]}}, {"_id": 0}))
    cited = {c["picture_id"] for x in mb for c in x.get("mb23_credits") or [] if c.get("source") == "AI (Gemini)" and c.get("picture_id")}
    ai = list(d.pictures.find({"id": {"$in": list(cited)}, "status": "Approved", "batch_id": {"$regex": "^mbr[345]"}}, {"_id": 0}))  # v9: MBR3 (v11: + MBR4) AI photos cited by approved boards
    assets += list(d.assets.find({"id": {"$in": [p["asset_id"] for p in ai]}}, {"_id": 0}))
    tours = list(d.tours.find({"tour1": True}, {"_id": 0}))  # TOUR1: no tour_links travel — the Owner places them in production
    assets += list(d.assets.find({"id": {"$in": [t["cover_asset"] for t in tours if t.get("cover_asset")]}}, {"_id": 0}))
    b = {"version": VERSION, "exported_at": datetime.now(timezone.utc).isoformat(),
         "collections": {"assets": assets, "layouts": [lay], "layout_revs": revs, "plan_files": plans, "eng0_pictures": vv, "fit_cards": cards, "fit_cur": cur, "fit_flat": flat, "fm2b_review": review,
                                                                             "board_cutouts": cuts, "board_materials": mats, "boards": mb, "poster_renders": rend, "tours": tours, "pictures": ai}}
    if os.path.exists(path):  # v8: add-only — a record production holds keeps its shipped copy (preview-side edits never ride along)
        prev = read_pack(path)
        for k, rows in b["collections"].items():
            sk = shipped.get(k, set())
            old = {x["id"]: x for x in prev["collections"].get(k) or [] if x["id"] in sk}
            b["collections"][k] = [old.get(x["id"], x) for x in rows]
            have = {x["id"] for x in rows}
            b["collections"][k] += [x for x in old.values() if x["id"] not in have]  # v10: never drop a record production holds; v14: never-shipped rows are not kept
        live = {x["code"]: x for x in mb} | {x["code"]: x for x in d.boards.find({"code": {"$in": FIX_V15}}, {"_id": 0})}  # v15: a fix may hide a board
        shipped_fix = {f["code"]: f for f in prev.get("fixes") or []}  # v12: a fix keeps the copy the earlier pack carried
        b["fixes"] = [shipped_fix.get(x["code"]) or {"collection": "boards", "id": x["id"], "code": x["code"], "was": doc_hash(x), "doc": live[x["code"]]}
                      for x in prev["collections"].get("boards") or [] if x.get("code") in FIX_BOARD_CODES and x["code"] in live and doc_hash(x) != doc_hash(live[x["code"]])]
        left = {x["id"]: x for x in b["collections"]["boards"]} | {f["id"]: f["doc"] for f in b["fixes"]}  # the board as this pack leaves production
        b["swaps"] = [sw for sw in prev.get("swaps") or [] if sw["board_id"] in sb and sw["board_id"] in left and sw["code"] not in FIX_V15]  # v12 FOOT1 swaps of shipped boards, as shipped
        after = {sw["board_id"]: {**left[sw["board_id"]], "mb23_credit_render": sw["render"]["id"], "foot1_at": sw["at"]} for sw in b["swaps"]}
        for x in mb:
            r = swap_r.get(x["mb23_credit_render"])
            base = r and r.get("title1_of") and x["code"] not in FIX_V15 and (after.get(x["id"]) or left.get(x["id"]))
            if base and base.get("mb23_credit_render") == r["title1_of"]:
                b["swaps"].append({"kind": "title1", "code": x["code"], "board_id": x["id"], "was": doc_hash(base), "old": r["title1_of"], "render": r, "at": x.get("title1_at"),
                                   "asset": d.assets.find_one({"id": r["asset_id"]}, {"_id": 0})})
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(json_util.dumps(b))
    return {k: len(v) for k, v in b["collections"].items()} | {"bytes": os.path.getsize(path)}


if __name__ == "__main__":
    print(export())
