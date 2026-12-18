"""PRE4 UI fixture: 'uitest PRE4' — flat A (Aqua · model A, 8 spaces; Living room: Sofa + Cushions (allow several); Master bedroom: Wardrobe),
Pearl · model P (Living room Sofa ×3 incl. "Pearl sofa", Kitchen Wardrobe ×2, patterns) and Orion · model O (Living room Sofa ×2 — one image shared with Pearl → shown once).
Family A on flat A, family B on Pearl's flat (isolation). Pool pictures (with and without a category) and WoA boards come from the existing library.
  cd /app/backend && python e1_tests/uitest_pre4_fixture.py        → resets, prints Present URLs
  cd /app/backend && python e1_tests/uitest_pre4_fixture.py --drop → removes it (its Supabase files + records too)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop  # noqa: E402
from uitest_pre3_fixture import SPACES, family, model, pics  # noqa: E402

NAME = "uitest PRE4"


def cats(o, m, sp, names):
    return {c["name"]: c["id"] for c in o.post(f"/vv/models/{m['id']}/spaces/{sp}/categories", json={"names": names}).json()["categories"]}


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    ma, spa, ua = model(o, tw["Aqua"], "101", SPACES, 7000)
    mp, spp, up = model(o, tw["Pearl"], "301", ["Living room", "Kitchen", "Bedroom"], 7100)
    mo, spo, _ = model(o, tw["Orion"], "401", ["Living room"], 7200)
    for m, n in ((ma, "Model A"), (mp, "Model P"), (mo, "Model O")):
        o.patch(f"/vv/models/{m['id']}", json={"name": n})
    a = cats(o, ma, spa["Living room"], ["Sofa", "Cushions"])
    o.patch(f"/vv/categories/{a['Cushions']}", json={"allow_several": True})
    for n, k, seed in (("Sofa", 2, 7300), ("Cushions", 2, 7310)):
        o.post(f"/vv/categories/{a[n]}/products", files=pics(k, seed, (300, 300)))
    w = cats(o, ma, spa["Master bedroom"], ["Wardrobe"])
    o.post(f"/vv/categories/{w['Wardrobe']}/products", files=pics(2, 7320, (300, 300)))
    pc = cats(o, mp, spp["Living room"], ["Sofa"])
    o.post(f"/vv/categories/{pc['Sofa']}/products", files=pics(3, 7400, (300, 300)))
    pk = cats(o, mp, spp["Kitchen"], ["Wardrobe"])
    o.post(f"/vv/categories/{pk['Wardrobe']}/products", files=pics(2, 7410, (300, 300)))
    oc = cats(o, mo, spo["Living room"], ["Sofa"])
    o.post(f"/vv/categories/{oc['Sofa']}/products", files=pics(1, 7400, (300, 300)) + pics(1, 7500, (300, 300)))  # first = Pearl's first sofa, byte for byte
    ps = list(db.vv_items.find({"cat_id": pc["Sofa"], "kind": "product"}).sort("order", 1))
    o.patch(f"/vv/products/{ps[0]['id']}", json={"name": "Pearl sofa", "w": 220, "d": 95, "h": 82, "material": "Boucle", "finish": "Ivory"})
    fa, sa = family(o, f"{name} A", ua)
    fb, sb = family(o, f"{name} B", up)
    return {"project": p["project"]["id"], "A": {"family": fa, "present": f"/present/{sa}", "session": sa}, "B": {"family": fb, "present": f"/present/{sb}", "session": sb},
            "pearl_sofa": f"product:{ps[0]['id']}", "spaces_A": spa}


if __name__ == "__main__":
    drop(NAME)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
