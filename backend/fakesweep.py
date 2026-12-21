"""STO3 follow-up: after the fake-store sweep, no row may keep pointing at a swept fake:// test file.
Assets are re-pointed to a real stored copy of the same picture (same sha256) or marked gone; inventory rows follow; every other
fake:// field is cleared (set to None, file_swept: True). Exact references only; readable (recent-run) fake files are left alone. Blocking (pymongo)."""
import os

from bson.raw_bson import RawBSONDocument

FAKE = "fake://"
FAKEB = FAKE.encode()
VK = ("original", "card", "thumb", "large")
FAKEQ = {"$or": [{f"variants.{k}.path": {"$regex": f"^{FAKE}"}} for k in VK]}


def _gone(p):
    import supa1
    return isinstance(p, str) and p.startswith(FAKE) and not os.path.exists(supa1._fake_file(p))


def _paths(o, pre=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _paths(v, f"{pre}{k}.")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _paths(v, f"{pre}{i}.")
    elif isinstance(o, str) and o.startswith(FAKE):
        yield pre[:-1], o


def _real(a):
    ps = [(v or {}).get("path") or "" for v in (a.get("variants") or {}).values()]
    return bool(ps) and not a.get("gone") and not any(p.startswith(FAKE) for p in ps)


def _hits(coll):
    """Ids of docs whose raw BSON mentions fake:// (fast scan, no decode)."""
    return [d["_id"] for d in coll.with_options(codec_options=coll.codec_options.with_options(document_class=RawBSONDocument)).find({}) if FAKEB in d.raw]


def neutralise(db, dry=False):
    rep = {"assets_repointed": 0, "assets_gone": 0, "inventory_repointed": 0, "inventory_hidden": 0, "store_files_deleted": 0, "fields_cleared": {}}
    bad = [a for a in db.assets.find(FAKEQ, {"_id": 0, "id": 1, "sha256": 1, "variants": 1}) if any(_gone(p) for _, p in _paths(a.get("variants") or {}))]
    real = {}
    for b in db.assets.find({"sha256": {"$in": list({a["sha256"] for a in bad if a.get("sha256")})}}, {"_id": 0, "id": 1, "sha256": 1, "variants": 1, "gone": 1}):
        if _real(b) and "card" in (b.get("variants") or {}):
            real.setdefault(b["sha256"], b)
    gone_ids = set()
    for a in bad:
        b = real.get(a.get("sha256"))
        if b:
            rep["assets_repointed"] += 1
            if not dry:
                db.assets.update_one({"id": a["id"]}, {"$set": {"variants": b["variants"], "repointed_from": b["id"]}})
        else:
            rep["assets_gone"] += 1
            gone_ids.add(a["id"])
            if not dry:
                db.assets.update_one({"id": a["id"]}, {"$set": {"gone": True, "gone_why": "test file swept", "variants": {}}})
    for r in db.lib1_inventory.find({"$or": [{"path": {"$regex": f"^{FAKE}"}}, {"assets": {"$in": list(gone_ids)}}]}, {"_id": 0, "id": 1, "path": 1, "assets": 1}):
        keep = [x for x in r.get("assets") or [] if x not in gone_ids]
        up = {"assets": keep, "n_assets": len(keep)}
        if _gone(r.get("path")) or not keep:
            own = [x for x in db.assets.find({"id": {"$in": keep}}, {"_id": 0, "id": 1, "variants": 1, "gone": 1}) if _real(x) and "card" in x["variants"] and x["id"] not in {a["id"] for a in bad}]
            b = (own[0] if own else None) or real.get(r["id"]) or next((x for x in db.assets.find({"sha256": r["id"]}, {"_id": 0, "id": 1, "variants": 1, "gone": 1}) if _real(x) and "card" in x["variants"]), None)
            if b:
                ids = list(dict.fromkeys(keep + [b["id"]]))
                up.update(path=b["variants"]["card"]["path"], assets=ids, n_assets=len(ids))
                rep["inventory_repointed"] += 1
            else:
                up.update(path=None, owned=False, file_swept=True)
                rep["inventory_hidden"] += 1
        if not dry:
            db.lib1_inventory.update_one({"id": r["id"]}, {"$set": up})
    sf = [s["path"] for s in db.store_files.find({"path": {"$regex": f"^{FAKE}"}}, {"_id": 0, "path": 1}) if _gone(s["path"])]
    rep["store_files_deleted"] = len(sf)
    if sf and not dry:
        db.store_files.delete_many({"path": {"$in": sf}})
    for c in db.list_collection_names():
        if c in ("assets", "lib1_inventory", "store_files") or c.startswith("system."):
            continue
        n = 0
        ids = _hits(db[c])
        for d in db[c].find({"_id": {"$in": ids}}) if ids else []:
            sets = {k: None for k, p in _paths({k: v for k, v in d.items() if k != "_id"}) if _gone(p)}
            if sets:
                n += len(sets)
                if not dry:
                    db[c].update_one({"_id": d["_id"]}, {"$set": {**sets, "file_swept": True}})
        if n:
            rep["fields_cleared"][c] = n
    return rep


def remaining(db):
    """fake:// references left in the real collections (readable or not)."""
    return {c: n for c in db.list_collection_names() if not c.startswith("system.") for n in [len(_hits(db[c]))] if n}
