"""PRE3 UI fixture: 'uitest PRE3' — flat A (model A, 8 spaces × 3 patterns; Living room: Tiles ×100, Sofa ×3, Cushions ×3 allow-several; one hearted
Sofa then archived → "No longer available"), flat B on model B (Olive, 2 spaces), and the older non-VV BOOK1 family (falls back to the existing chapter).
  cd /app/backend && python e1_tests/uitest_pre3_fixture.py        → resets, prints Present URLs
  cd /app/backend && python e1_tests/uitest_pre3_fixture.py --drop → removes it (BOOK1 untouched)"""
import io
import json
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import book1, db, drop  # noqa: E402

NAME = "uitest PRE3"
SPACES = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Kids room", "Study", "Balcony"]


def pics(n, seed, size=(360, 450)):
    out = []
    for i in range(n):
        r = random.Random(seed + i)
        b = io.BytesIO()
        Image.new("RGB", size, (r.randint(50, 225), r.randint(50, 225), r.randint(50, 225))).save(b, "JPEG", quality=80)
        out.append(("files", (f"pre3-{seed + i}.jpg", b.getvalue(), "image/jpeg")))
    return out


def model(o, tower, code, spaces, seed):
    o.post(f"/vv/towers/{tower}/paste", json={"text": code})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{tower}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{tower}/models", json={"ref_unit_id": fl[code]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n, "size_l": 12, "size_w": 10} for n in spaces]}).json()
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    for i, s in enumerate(m["spaces"]):
        o.post(f"/vv/models/{m['id']}/spaces/{s['id']}/patterns", files=pics(3, seed + i * 10))
    return m, sp, fl[code]


def family(o, name, unit):
    f = o.post("/families", json={"name": name, "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}", "unit_id": unit, "consent": True}).json()
    s = o.post(f"/families/{f['id']}/present").json()
    return f["id"], s["id"]


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    ma, spa, ua = model(o, tw["Aqua"], "101", SPACES, 1000)
    mb, _, ub = model(o, tw["Olive"], "201", ["Living room", "Bedroom"], 5000)
    cats = {c["name"]: c["id"] for c in o.post(f"/vv/models/{ma['id']}/spaces/{spa['Living room']}/categories", json={"names": ["Tiles", "Sofa", "Cushions"]}).json()["categories"]}
    o.patch(f"/vv/categories/{cats['Cushions']}", json={"allow_several": True})
    for n, k, seed in (("Tiles", 100, 2000), ("Sofa", 3, 3000), ("Cushions", 3, 4000)):
        o.post(f"/vv/categories/{cats[n]}/products", files=pics(k, seed, (300, 300)))
    fa, sa = family(o, f"{name} A", ua)
    fb, sb = family(o, f"{name} B", ub)
    sofa = list(db.vv_items.find({"site_id": p["project"]["id"], "kind": "product", "cat_id": cats["Sofa"]}).sort("order", 1))
    o.patch(f"/vv/products/{sofa[0]['id']}", json={"name": "Linen sofa", "w": 210, "d": 90, "h": 80, "material": "Linen", "finish": "Natural"})
    o.patch(f"/vv/products/{sofa[1]['id']}", json={"name": "", "material": "", "finish": "", "notes": ""})  # "No details yet" (room + source only)
    db.vv_items.update_one({"id": sofa[1]["id"]}, {"$set": {"name": "", "w": None, "d": None, "h": None}})
    o.post(f"/card1/{sa}/heart", json={"key": f"product:{sofa[2]['id']}", "kind": "product", "title": "Old sofa", "asset_id": sofa[2].get("asset_id"),
                                       "category_id": cats["Sofa"], "rooms": [spa["Living room"]]})
    o.post(f"/vv/products/{sofa[2]['id']}/archive", json={"archived": True})
    bk = book1(name)
    s = o.post(f"/families/{bk}/present").json()
    return {"project": p["project"]["id"], "A": {"family": fa, "present": f"/present/{sa}", "session": sa}, "B": {"family": fb, "present": f"/present/{sb}", "session": sb},
            "older_non_vv": {"family": bk, "present": f"/present/{s['id']}", "session": s["id"]}}


if __name__ == "__main__":
    drop(NAME)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
