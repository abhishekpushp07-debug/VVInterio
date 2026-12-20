"""GAL2 test helper: borrow the standing uitest GAL1 society (a new VV project mid-run would upset the one-project suites), add flats + models, then take exactly those away."""
import time

from uitest_card1_fixture import db
from uitest_gal1_fixture import NAME


def borrow(o, tag, towers=("Olive",), spaces=("Living room", "Kitchen", "Master bedroom"), model=True):
    site = db.sites.find_one({"name": NAME}, {"_id": 0, "id": 1})
    if not site:
        from uitest_gal1_fixture import make
        make()
        site = db.sites.find_one({"name": NAME}, {"_id": 0, "id": 1})
    tw = {t["name"]: t["id"] for t in db.towers.find({"site_id": site["id"]}, {"_id": 0, "id": 1, "name": 1})}
    out, n = {"site": site["id"], "units": [], "models": [], "families": []}, None
    for t in towers:
        import random
        num = str(random.randint(1000, 8999))
        while db.units.find_one({"tower_id": tw[t], "number": num}):
            num = str(random.randint(1000, 8999))
        assert o.post(f"/vv/towers/{tw[t]}/paste", json={"text": num, "anyway": True}).status_code == 200
        u = db.units.find_one({"tower_id": tw[t], "number": num}, {"_id": 0, "id": 1})["id"]
        out["units"].append(u)
        mid = None
        if model:
            mid = o.post(f"/vv/towers/{tw[t]}/models", json={"ref_unit_id": u}).json()["id"]
            o.put(f"/vv/models/{mid}/spaces", json={"spaces": [{"name": x, "size_l": 10, "size_w": 12} for x in spaces]})
            assert o.post(f"/vv/towers/{tw[t]}/apply-model", json={"ids": [u], "model_id": mid}).status_code == 200
            out["models"].append(mid)
        c = o.post(f"/vv/projects/{site['id']}/customers", json={"name": f"tscheck GAL2 {tag} {t}", "mobile": f"62{int(time.time() * 1000) % 10**8:08d}", "unit_id": u})
        assert c.status_code == 200, c.text
        out["families"].append(c.json()["id"])
        out[t] = {"unit": u, "model": mid, "customer": c.json()["id"]}
    return out


def give_back(b):
    sess = db.present_sessions.distinct("id", {"family_id": {"$in": b["families"]}})
    for c in ("card1_selections", "card1_undo", "card1_audit", "pre5_versions", "present_sessions", "book2_options", "sel_shares"):
        db[c].delete_many({"family_id": {"$in": b["families"]}})
    db.tv_links.delete_many({"session_id": {"$in": sess}})
    db.projects.delete_many({"id": {"$in": b["families"]}})
    db.units.delete_many({"id": {"$in": b["units"]}})
    db.models.delete_many({"id": {"$in": b["models"]}})
    db.gal2_imports.delete_many({"model_id": {"$in": b["models"]}})
