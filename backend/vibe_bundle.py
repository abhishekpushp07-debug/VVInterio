"""VBL1: the Vibe boards bundle — preview's Home Vibe boards (vibe_boards), Design boards (boards type design), their poster renders, their pictures and
the asset records of every cover / render / room picture, BY REFERENCE (live reads the same stored keys — the Inspirational boards on live already
do). Insert-only on live: anything already there (by id / code / source key) is skipped and never changed; one batch, undone exactly."""
import uuid

from core import now_iso

VERSION = 1


def _pics(v):
    return [p for r in v.get("rows") or [] if isinstance(r, dict) for p in r.get("pictures") or [] if isinstance(p, dict)]


async def export_ref(d):
    vibes = await d.vibe_boards.find({}, {"_id": 0}).to_list(5000)
    designs = await d.boards.find({"type": "design"}, {"_id": 0}).to_list(1000)
    posters = await d.poster_renders.find({"board_id": {"$in": [b["id"] for b in designs]}}, {"_id": 0}).to_list(5000)
    sources = await d.boards.find({"code": {"$in": list({v["source_code"] for v in vibes if v.get("source_code")})}, "type": {"$ne": "design"}}, {"_id": 0}).to_list(5000)
    pic_ids = {p["picture_id"] for v in vibes for p in _pics(v) if p.get("picture_id")}
    pictures = await d.pictures.find({"id": {"$in": list(pic_ids)}}, {"_id": 0}).to_list(20000)
    aids = {p["asset_id"] for v in vibes for p in _pics(v) if p.get("asset_id")} | {(v.get("render") or {}).get("asset_id") for v in vibes} | {p.get("asset_id") for p in posters}
    aids |= {p.get("asset_id") for p in pictures}
    aids.discard(None)
    assets = await d.assets.find({"id": {"$in": list(aids)}}, {"_id": 0}).to_list(50000)
    # the pHash the quality gate de-duplicates by (live may not carry the preview library index): every bundle cover + the Inspirational covers
    import vb1
    shas = {a["sha256"] for a in assets if a.get("sha256")}
    shas |= {a.get("sha256") async for a in d.assets.find({"id": {"$in": [r["asset_id"] for r in await vb1.merged() if r["source"] == "inspirational" and r.get("asset_id")]}},
                                                         {"_id": 0, "sha256": 1})}
    ph = [{"sha": r["id"], "phash": r["clip"]["phash"]} async for r in d.lib1_inventory.find({"id": {"$in": [s for s in shas if s]}, "clip.phash": {"$exists": True}},
                                                                                         {"_id": 0, "id": 1, "clip.phash": 1})]
    return {"version": VERSION, "kind": "vibe", "vibe_boards": vibes, "designs": designs, "posters": posters, "source_boards": sources, "pictures": pictures,
            "assets": assets, "phash": ph, "counts": {"homevibe": len(vibes), "designs": len(designs), "posters": len(posters), "pictures": len(assets)}}


async def _plan(d, m):
    async def have(coll, keys, items):
        q = {"$or": [{k: {"$in": [i.get(k) for i in items if i.get(k)]}} for k in keys]}
        got = {k: set() for k in keys}
        if items:
            async for x in d[coll].find(q, {"_id": 0, **{k: 1 for k in keys}}):
                for k in keys:
                    if x.get(k):
                        got[k].add(x[k])
        return [i for i in items if not any(i.get(k) and i[k] in got[k] for k in keys)]
    boards = m["designs"] + m["source_boards"]
    new = {"vibe_boards": await have("vibe_boards", ["id"], m["vibe_boards"]), "boards": await have("boards", ["id", "code"], boards),
           "poster_renders": await have("poster_renders", ["id"], m["posters"]), "pictures": await have("pictures", ["id"], m["pictures"]),
           "assets": await have("assets", ["id", "source_key"], m["assets"]), "vb2_phash": await have("vb2_phash", ["sha"], m.get("phash") or [])}
    design_codes = {b["code"] for b in m["designs"]}
    nb = new["boards"]
    rep = {"homevibe": {"in_bundle": len(m["vibe_boards"]), "to_add": len(new["vibe_boards"])},
           "designs": {"in_bundle": len(m["designs"]), "to_add": sum(b["code"] in design_codes for b in nb)},
           "source_boards": {"in_bundle": len(m["source_boards"]), "to_add": sum(b["code"] not in design_codes for b in nb)},
           "posters": {"in_bundle": len(m["posters"]), "to_add": len(new["poster_renders"])},
           "pictures": {"in_bundle": len(m["assets"]), "to_add": len(new["assets"])},
           "picture_records": {"in_bundle": len(m["pictures"]), "to_add": len(new["pictures"])}}
    for v in rep.values():
        v["to_skip"] = v["in_bundle"] - v["to_add"]
    return new, rep


async def import_ref(d, m, dry_run=True):
    new, rep = await _plan(d, m)
    out = {"counts": rep, "dry_run": dry_run, "to_add": sum(v["to_add"] for v in rep.values())}
    if dry_run:
        return out
    key = {"vibe_boards": "id", "boards": "id", "poster_renders": "id", "pictures": "id", "assets": "id", "vb2_phash": "sha"}
    batch = {"id": uuid.uuid4().hex, "at": now_iso(), "kind": "vibe_by_reference", "added": {c: [x[key[c]] for x in xs] for c, xs in new.items()},
             "covers": [a["id"] for a in new["assets"]]}
    await d.vibe_bundle_imports.insert_one(dict(batch))  # first: an interrupted import is still revertible
    for c in ("assets", "pictures", "boards", "poster_renders", "vibe_boards", "vb2_phash"):  # pictures before the boards that show them
        if new[c]:
            await d[c].insert_many([dict(x) for x in new[c]], ordered=False)
    await d.settings.update_one({"id": "boards_stamp"}, {"$inc": {"n": 1}}, upsert=True)
    return {**out, "batch": batch["id"]}


async def revert_ref(d, batch_id):
    b = await d.vibe_bundle_imports.find_one({"id": batch_id})
    if not b or b.get("reverted_at"):
        return {"reverted": 0}
    key = {"vibe_boards": "id", "boards": "id", "poster_renders": "id", "pictures": "id", "assets": "id", "vb2_phash": "sha"}
    n = {}
    for c in ("vibe_boards", "poster_renders", "boards", "pictures", "assets", "vb2_phash"):
        ids = b["added"].get(c) or []
        n[c] = (await d[c].delete_many({key[c]: {"$in": ids}})).deleted_count if ids else 0
    await d.vb2_gate.delete_many({"asset_id": {"$in": b["added"].get("assets") or []}})
    await d.settings.update_one({"id": "boards_stamp"}, {"$inc": {"n": 1}}, upsert=True)
    await d.vibe_bundle_imports.update_one({"id": batch_id}, {"$set": {"reverted_at": now_iso()}})
    return {"reverted": n}
