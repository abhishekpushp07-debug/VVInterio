"""CARD1 UI fixture: 'uitest CARD1' — VV flat with patterns (default) + products (normal 'Sofa' and allow-several 'Cushions') in Living room / Dining,
family A on flat 101 (fresh), family B on flat 102 (isolation), plus the existing BOOK1 family (pre-existing hearts, never changed here).
  cd /app/backend && python e1_tests/uitest_card1_fixture.py        → resets, prints Present URLs
  cd /app/backend && python e1_tests/uitest_card1_fixture.py --drop → removes it (selections, sessions, families, project; BOOK1 untouched)"""
import io
import json
import os
import random
import sys

from dotenv import load_dotenv
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from conftest import client_for  # noqa: E402

NAME = "uitest CARD1"


def book1(name=NAME):
    """An older non-VV family of this fixture's own, BOOK1-style: 6 earlier hearts saved without a room (read only by the tests)."""
    o = client_for("owner@vvinterio.test")
    drop_book1(name)
    ready = set(db.packages.distinct("layout_id", {"active_rev": {"$ne": None}}))
    lays = [x["id"] for x in db.layouts.find({"variant_of": None}, {"id": 1}).sort("code", 1) if x["id"] in ready]
    taken = set(db.projects.distinct("flats.unit_id", {"kind": "family"}))
    u = next(u for u in db.units.find({"layout_id": {"$in": lays}, "site_id": {"$nin": db.sites.distinct("id", {"vv1": True})}}, {"_id": 0, "id": 1}).sort("label", 1) if u["id"] not in taken)
    r = o.post("/families", json={"name": f"{name} BOOK1", "mobile": f"64{random.SystemRandom().randint(10000000, 99999999)}", "unit_id": u["id"], "consent": True})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    pics = list(db.assets.find({"variants.card": {"$exists": True}}, {"_id": 0, "id": 1}).limit(6))
    hearts = {f"insp:{a['id']}": {"kind": "inspiration", "title": f"Earlier heart {i + 1}", "asset_id": a["id"], "at": f"2026-01-0{i + 1}T10:00:00+00:00"} for i, a in enumerate(pics)}
    db.projects.update_one({"id": fid}, {"$set": {f"sels.{u['id']}.insp_hearts": hearts}})
    return fid


def drop_book1(name=NAME):
    for f in db.projects.find({"kind": "family", "name": f"{name} BOOK1", "project_scope": {"$exists": False}}, {"id": 1}):  # exactly this fixture's family
        for c in ("present_sessions", "card1_selections", "card1_undo", "tv_links"):
            db[c].delete_many({"family_id": f["id"]})
        db.projects.delete_one({"id": f["id"]})
_raw = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


class _StampedBoards:  # fixture resets bump the same boards stamp as the app (twg.STAMPED), so no process serves a removed board
    def __init__(self, c):
        self._c = c

    def __getattr__(self, a):
        fn = getattr(self._c, a)
        if not a.startswith(("insert", "update", "delete", "replace", "bulk", "find_one_and")):
            return fn

        def w(*x, **k):
            r = fn(*x, **k)
            _raw.settings.update_one({"id": "boards_stamp"}, {"$inc": {"n": 1}}, upsert=True)
            return r
        return w


class _DB:
    def __getattr__(self, n):
        return _StampedBoards(_raw[n]) if n == "boards" else getattr(_raw, n)

    def __getitem__(self, n):
        return self.__getattr__(n)


db = _DB()


def pics(n, seed):
    out = []
    for i in range(n):
        random.seed(seed + i)
        b = io.BytesIO()
        Image.new("RGB", (900, 1100), (random.randint(60, 220), random.randint(60, 220), random.randint(60, 220))).save(b, "JPEG")
        out.append(("files", (f"{NAME.split()[1].lower()}-{seed + i}.jpg", b.getvalue(), "image/jpeg")))
    return out


def drop(name=NAME, site_ids=None):
    """site_ids (LIVE1 P38): only these exact registered test sites — never a site matched by name alone."""
    o = client_for("owner@vvinterio.test")
    for s in db.sites.find({"vv1": True, "test_only": True, "name": name, **({"id": {"$in": list(site_ids)}} if site_ids is not None else {})}):
        sid = s["id"]
        o.post(f"/storage/supabase/trial/drop-site/{sid}")
        units = [u["id"] for u in db.units.find({"site_id": sid})]
        fams = [f["id"] for f in db.projects.find({"kind": "family", "flats.unit_id": {"$in": units}})]
        sess = [x["id"] for x in db.present_sessions.find({"family_id": {"$in": fams}})]
        for c, q in (("card1_selections", {"family_id": {"$in": fams}}), ("card1_undo", {"family_id": {"$in": fams}}), ("tv_links", {"session_id": {"$in": sess}}),
                     ("present_sessions", {"id": {"$in": sess}}), ("projects", {"id": {"$in": fams}, "kind": "family"})):
            db[c].delete_many(q)
        aids = [a for a in db.vv_items.distinct("asset_id", {"site_id": sid}) if a]  # REL3: the site's own picture records + library rows go too
        aids = [a for a in aids if not db.vv_items.find_one({"asset_id": a, "site_id": {"$ne": sid}}, {"_id": 1})]
        if aids:
            db.lib1_inventory.delete_many({"assets": {"$in": aids, "$not": {"$elemMatch": {"$nin": aids}}}})
            db.assets.delete_many({"id": {"$in": aids}})
        mids = db.models.distinct("id", {"site_id": sid})  # REL3: the site's vv1 walkthrough tours + links go too (848 were left behind)
        tids = db.tour_links.distinct("tour_id", {"kind": "model", "target_id": {"$in": mids}, "vv1": True})
        db.tour_links.delete_many({"tour_id": {"$in": tids}})
        db.tours.delete_many({"id": {"$in": tids}, "vv1": True})
        for c in ("vv_items", "vv_categories", "units", "floors", "towers", "vv1_log", "models", "pdf_jobs"):
            db[c].delete_many({"site_id": sid})
        db.sites.delete_one({"id": sid})
    drop_book1(name)


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    aq = next(t["id"] for t in p["towers"] if t["name"] == "Aqua")
    o.post(f"/vv/towers/{aq}/paste", json={"text": "101\n102"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{aq}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{aq}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room", "size_l": 14, "size_w": 11}, {"name": "Dining", "size_l": 10, "size_w": 9}]}).json()
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    for n, s in sp.items():
        o.post(f"/vv/models/{m['id']}/spaces/{s}/patterns", files=pics(3, 100 if n == "Living room" else 200))
    cats = o.post(f"/vv/models/{m['id']}/spaces/{sp['Living room']}/categories", json={"names": ["Sofa", "Cushions"]}).json()["categories"]
    cid = {c["name"]: c["id"] for c in cats}
    o.patch(f"/vv/categories/{cid['Cushions']}", json={"allow_several": True})
    for n, seed in (("Sofa", 300), ("Cushions", 400)):
        o.post(f"/vv/categories/{cid[n]}/products", files=pics(3, seed))
    first = next(i for i in db.vv_items.find({"site_id": p["project"]["id"], "kind": "product", "cat_id": cid["Sofa"]}).sort("order", 1))
    o.patch(f"/vv/products/{first['id']}", json={"name": "Linen sofa", "w": 210, "d": 90, "h": 80, "material": "Linen", "finish": "Natural", "notes": "Three-seater"})
    out = {"project": p["project"]["id"], "families": {}}
    for case, code in (("A", "101"), ("B", "102")):
        f = o.post("/families", json={"name": f"{name} {case}", "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}", "unit_id": fl[code], "consent": True}).json()
        fid = f.get("id") or f.get("family", {}).get("id")
        s = o.post(f"/families/{fid}/present").json()
        assert "id" in s, (f, s)
        out["families"][case] = {"family": fid, "flat": code, "present": f"/present/{s['id']}", "session": s["id"]}
    bk = book1(name)
    s = o.post(f"/families/{bk}/present").json()  # BOOK1-style older family of its own; its hearts are only read
    out["families"]["BOOK1"] = {"family": bk, "present": f"/present/{s['id']}", "session": s["id"], "hearts": 6}
    return out


if __name__ == "__main__":
    drop()
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
