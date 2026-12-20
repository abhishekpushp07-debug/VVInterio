"""REL2: 528-flat full-size Veena Vatika load test (uitest). Seeds Aqua 48, Marine 144, Olive 144, Pearl 72, Aries 72, Orion 48 with 2 models per tower,
times tower pages, flat picker, Customers, copy targets + copy preview (model → whole project) and a model page, then drops everything.
Usage: python e1_tests/rel2_load528.py [--keep]"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop as drop_site  # noqa: E402

NAME = "uitest REL2 528"
PLAN = {"Aqua": (12, 4), "Marine": (12, 12), "Olive": (12, 12), "Pearl": (12, 6), "Aries": (12, 6), "Orion": (12, 4)}  # floors × flats per floor


def t(o, method, path, **kw):
    getattr(o, method)(path, timeout=120, **kw)
    ts = []
    for _ in range(3):
        a = time.perf_counter()
        r = getattr(o, method)(path, timeout=120, **kw)
        ts.append(time.perf_counter() - a)
        assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return max(ts), r


def main():
    drop_site(NAME)
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": NAME}).json()
    site = p["project"]["id"]
    tw = {x["name"]: x["id"] for x in p["towers"]}
    models = {}
    for name, (floors, per) in PLAN.items():
        codes = [f"{f}{k:02d}" for f in range(1, floors + 1) for k in range(1, per + 1)]
        assert o.post(f"/vv/towers/{tw[name]}/paste", json={"text": "\n".join(codes), "anyway": True}).status_code == 200
        units = list(db.units.find({"tower_id": tw[name]}, {"_id": 0, "id": 1, "number": 1}).sort("number", 1))
        half = len(units) // 2
        for k, grp in enumerate((units[:half], units[half:])):
            m = o.post(f"/vv/towers/{tw[name]}/models", json={"ref_unit_id": grp[0]["id"]}).json()
            o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": "Living room"}, {"name": "Master bedroom"}, {"name": "Kitchen"}]})
            assert o.post(f"/vv/towers/{tw[name]}/apply-model", json={"ids": [u["id"] for u in grp], "model_id": m["id"]}).status_code == 200
            models.setdefault(name, []).append(m["id"])
    total = db.units.count_documents({"site_id": site})
    rows = [f"Seeded {total} flats, {sum(len(v) for v in models.values())} models", "", "| Screen | Worst of 3 | Budget | OK |", "|---|---|---|---|"]
    for name in PLAN:
        w, _ = t(o, "get", f"/vv/towers/{tw[name]}")
        rows.append(f"| Tower page {name} ({db.units.count_documents({'tower_id': tw[name]})} flats) | {w * 1000:.0f} ms | 1500 ms | {'✅' if w <= 1.5 else '❌'} |")
    for label, path in (("Flat picker", f"/vv/projects/{site}/flat-picker"), ("Customers", f"/vv/customers?project={site}"), ("Copy targets", f"/vv/copy/targets/{site}"),
                        ("Model page", f"/vv/models/{models['Marine'][0]}")):
        w, _ = t(o, "get", path)
        rows.append(f"| {label} | {w * 1000:.0f} ms | 1500 ms | {'✅' if w <= 1.5 else '❌'} |")
    body = {"source_kind": "model", "source_id": models["Marine"][0], "targets": [{"kind": "project", "id": site}], "mode": "link"}
    w, r = t(o, "post", "/vv/copy/preview", json=body)
    rows.append(f"| Copy preview (model → project, {total} flats) | {w * 1000:.0f} ms | 1500 ms | {'✅' if w <= 1.5 else '❌'} |")
    print("\n".join(rows))
    if "--keep" not in sys.argv:
        drop_site(NAME)
        print(f"dropped: {db.units.count_documents({'site_id': site})} flats left")


main()
