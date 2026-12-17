"""Production content pack (add-only, insert by id): FIT1 picture cards + the Owner's own flat type OWNER-3BHK in the flat-type LIBRARY
(no project, no flats, no families) with its 2D plan and judge-passed VV visualisation pictures. Fitted options and HOT1 looks for it are built
at boot from these records. Export (preview): python prod_pack.py export → seed_data/production_pack.json.gz"""
import gzip
import os

from bson import json_util

PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_data", "production_pack.json.gz")
VERSION = 9  # v9: + MBR3 approved boards (AI-made photos for Pooja / Kitchen / Kids room / Study), their reviewed renders, and the cited AI pictures + their assets (add-only); v8: + MBR2 rescued / edge-fixed approved boards and their reviewed renders (add-only); v7: + TOUR1 library entries (Marine hosted walkthrough, Atelier film) with their cover assets, linked to no flat; v6: + MB23R approved library boards with only their reviewed, credited poster render (+ the kits / textures / render images they use); v5: + FM4-B visually reviewed fit cards (travel with the pictures pack v5); v4: + FM4-A visually reviewed fit cards (travel with the pictures pack v4); v3: + FM2b-R visually approved pictures and the review verdicts (fm2b_review); v2: + FM2 curation of OWNER-3BHK (fit_cur option choices / captions, fit_flat pins / hidden / order / Made for your flat)
OWNER_CODE = "OWNER-3BHK"
ORDER = ("assets", "layouts", "layout_revs", "plan_files", "eng0_pictures", "fit_cards", "fit_cur", "fit_flat", "fm2b_review", "board_cutouts", "board_materials", "boards", "poster_renders", "tours")


def read_pack(path=PACK):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json_util.loads(f.read())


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
    await d.boot_meta.update_one({"id": "production_pack"}, {"$set": {"id": "production_pack", "version": p["version"], "exported_at": p["exported_at"],
                                                                      "last_import_at": now_iso(), "last_added": added}, "$inc": {"imports": 1}}, upsert=True)
    return "production pack v%s: " % p["version"] + ", ".join(f"+{n} {k}" for k, n in added.items()) + " (insert by id only)"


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
    used = {i["asset_id"] for x in mb for i in x.get("images") or []} | {a for x in mb for a in (x.get("material_kit") or []) + (x.get("cutout_kit") or [])}
    cuts = list(d.board_cutouts.find({"asset_id": {"$in": list(used)}}, {"_id": 0}))
    mats = list(d.board_materials.find({"asset_id": {"$in": list(used)}}, {"_id": 0}))
    assets += list(d.assets.find({"id": {"$in": list(used) + [r["asset_id"] for r in rend]}}, {"_id": 0}))
    cited = {c["picture_id"] for x in mb for c in x.get("mb23_credits") or [] if c.get("source") == "AI (Gemini)" and c.get("picture_id")}
    ai = list(d.pictures.find({"id": {"$in": list(cited)}, "status": "Approved", "batch_id": {"$regex": "^mbr3"}}, {"_id": 0}))  # v9: MBR3 AI photos cited by approved boards
    assets += list(d.assets.find({"id": {"$in": [p["asset_id"] for p in ai]}}, {"_id": 0}))
    tours = list(d.tours.find({"tour1": True}, {"_id": 0}))  # TOUR1: no tour_links travel — the Owner places them in production
    assets += list(d.assets.find({"id": {"$in": [t["cover_asset"] for t in tours if t.get("cover_asset")]}}, {"_id": 0}))
    b = {"version": VERSION, "exported_at": datetime.now(timezone.utc).isoformat(),
         "collections": {"assets": assets, "layouts": [lay], "layout_revs": revs, "plan_files": plans, "eng0_pictures": vv, "fit_cards": cards, "fit_cur": cur, "fit_flat": flat, "fm2b_review": review,
                                                                             "board_cutouts": cuts, "board_materials": mats, "boards": mb, "poster_renders": rend, "tours": tours, "pictures": ai}}
    if os.path.exists(path):  # v8: add-only — a record the previous pack already shipped keeps its shipped copy (preview-side edits never ride along)
        prev = read_pack(path)["collections"]
        for k, rows in b["collections"].items():
            old = {x["id"]: x for x in prev.get(k) or []}
            b["collections"][k] = [old.get(x["id"], x) for x in rows]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(json_util.dumps(b))
    return {k: len(v) for k, v in b["collections"].items()} | {"bytes": os.path.getsize(path)}


if __name__ == "__main__":
    print(export())
