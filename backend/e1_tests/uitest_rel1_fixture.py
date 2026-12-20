"""REL1 load fixture: 'uitest REL1' — 528 flats (Aqua 48, Marine 144, Olive 144, Pearl 72, Aries 72, Orion 48), one model per tower (6 models).
Model A on Aqua gets full content (8 spaces, 30 patterns, 300 products); the other 5 models get it by COPY1 link (references only, no new stored bytes).
Family R on Marine 101: hearts + a confirmed version + a share link + a TV link (for the speed and privacy audits).
  cd /app/backend && python e1_tests/uitest_rel1_fixture.py        → resets, prints ids
  cd /app/backend && python e1_tests/uitest_rel1_fixture.py --drop → removes it (batches, versions, shares too)"""
import json
import os
import sys
import time

import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_copy1_fixture import SPACES, drop as drop_copy1, model, pics  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_pre3_fixture import family  # noqa: E402
from uitest_pre4_fixture import cats  # noqa: E402

NAME = "uitest REL1"
TOWERS = {"Aqua": 48, "Marine": 144, "Olive": 144, "Pearl": 72, "Aries": 72, "Orion": 48}


def drop(name=NAME):
    fids = [f["id"] for f in db.projects.find({"kind": "family", "name": {"$in": [f"{name} {p}{s}" for p in ("R",) for s in ("", " family")]}}, {"id": 1})]  # only the family this fixture made
    db.shares.delete_many({"family_id": {"$in": fids}})
    drop_copy1(name)


def wait(o, bid, limit=240):
    t0 = time.time()
    while time.time() - t0 < limit and o.get(f"/vv/copy/batches/{bid}").json()["status"] == "running":
        time.sleep(1)


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    models, flats = {}, {}
    for t, n in TOWERS.items():
        codes = [f"{f}{u:02d}" for f in range(1, n // 6 + 1) for u in range(1, 7)]
        m, sp, fl = model(o, tw[t], codes, SPACES, f"Model {t[0]}")
        o.post(f"/vv/towers/{tw[t]}/apply-model", json={"ids": list(fl.values()), "model_id": m["id"]})
        models[t], flats[t] = (m["id"], sp), fl
    ma, spa = models["Aqua"]
    k = 0
    for i, s in enumerate(SPACES):
        n = 4 if i < 6 else 3
        o.post(f"/vv/models/{ma}/spaces/{spa[s]}/patterns", files=pics(n, 40000 + k))
        k += n
    for sp, names in (("Living room", ["Sofa", "TV cabinet"]), ("Master bedroom", ["Wardrobe"])):
        for j, cid in enumerate(cats(o, {"id": ma}, spa[sp], names).values()):
            o.post(f"/vv/categories/{cid}/products", files=pics(100, 50000 + 1000 * j + (300 if sp != "Living room" else 0)))
    copy = {"source_kind": "model", "source_id": ma, "targets": [{"kind": "model", "id": models[t][0]} for t in TOWERS if t != "Aqua"]}
    wait(o, o.post("/vv/copy/apply", json=copy).json()["id"])
    unit = flats["Marine"]["101"]
    fid, sid = family(o, f"{name} R", unit)
    liv = models["Marine"][1]["Living room"]
    for pat in o.get(f"/card1/{sid}/inspo", params={"space": liv}).json()["space"]["patterns"][:2]:
        o.post(f"/card1/{sid}/heart", json={"key": pat["key"], "kind": "pattern", "title": pat["title"], "asset_id": pat["asset_id"], "rooms": [liv]})
    o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    share = o.post(f"/families/{fid}/shares", json={"unit_id": unit}).json()["token"]
    tv = httpx.post(f"{BASE}/public/tv/claim", json={"code": o.post(f"/present/{sid}/tv").json()["code"]}).json()["token"]
    return {"project": p["project"]["id"], "models": {t: m for t, (m, _) in models.items()}, "spaces_marine": models["Marine"][1], "flats": sum(len(f) for f in flats.values()),
            "family": fid, "session": sid, "unit": unit, "share": share, "tv": tv, "copy_body": copy}


if __name__ == "__main__":
    drop(NAME)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
