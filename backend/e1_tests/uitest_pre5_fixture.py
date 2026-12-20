"""PRE5 UI fixture: 'uitest PRE5' — VV flat A (Aqua · Model A, 8 spaces; Living room Sofa ×3 + Cushions ×2 (allow several); Kitchen "Hob" and
Master bedroom "Wardrobe" with no products → "Not chosen"), Pearl · Model P ("Pearl sofa"), family B on Pearl's flat. Family A has picks from
Pattern (Living room), Specific (Cushions), Inspirational (Pearl sofa → Living room Sofa; a pool picture → Study), WoA (a board as Bedroom 2's look,
another for the Whole home). Family C (same flat, unconfirmed) has Pearl sofa + 2 WoA boards. Older family = '<name> older' (no CARD1 selections), seeded here. Uploads stay on Emergent (localhost).
  cd /app/backend && python e1_tests/uitest_pre5_fixture.py        → resets, prints Present URLs
  cd /app/backend && python e1_tests/uitest_pre5_fixture.py --drop → removes it (its versions + PDFs records too)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop as drop_site  # noqa: E402
from uitest_pre3_fixture import SPACES, family, model, pics  # noqa: E402
from uitest_pre4_fixture import cats  # noqa: E402

NAME = "uitest PRE5"


def drop(name=NAME):
    fids = [f["id"] for f in db.projects.find({"kind": "family", "name": {"$in": [f"{name} {p}{s}" for p in ("A", "B", "C", "older") for s in ("", " family")]}}, {"id": 1})]  # only the families this fixture made
    db.pre5_versions.delete_many({"family_id": {"$in": fids}})
    db.card1_audit.delete_many({"family_id": {"$in": fids}})
    old = [f["id"] for f in db.projects.find({"name": {"$in": [f"{name} {p}{s}" for p in ("older",) for s in ("", " family")]}}, {"id": 1})]  # the classic 'older' family on GM C-1102 (a shared real flat: only its own rows go)
    if old:
        for col in db.list_collection_names():
            if col not in ("users", "ai_calls", "audit") and db[col].find_one({"family_id": {"$in": old}}, {"_id": 1}):
                db[col].delete_many({"family_id": {"$in": old}})
        db.projects.delete_many({"id": {"$in": old}})
    drop_site(name)


def heart(o, sid, c, rooms=(), whole=False, **kw):
    r = o.post(f"/card1/{sid}/heart", json={"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c.get("asset_id"), "img": c.get("img"),
                                            "source": c.get("source"), "category_id": c.get("category_id"), "allow_several": bool(c.get("allow_several")),
                                            "rooms": list(rooms), "whole": whole, **kw})
    assert r.status_code == 200, r.text


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    ma, spa, ua = model(o, tw["Aqua"], "101", SPACES, 8000)
    mp, spp, up = model(o, tw["Pearl"], "301", ["Living room", "Kitchen"], 8100)
    for m, n in ((ma, "Model A"), (mp, "Model P")):
        o.patch(f"/vv/models/{m['id']}", json={"name": n})
    a = cats(o, ma, spa["Living room"], ["Sofa", "Cushions"])
    o.patch(f"/vv/categories/{a['Cushions']}", json={"allow_several": True})
    o.post(f"/vv/categories/{a['Sofa']}/products", files=pics(3, 8300, (480, 360)))
    o.post(f"/vv/categories/{a['Cushions']}/products", files=pics(2, 8310, (400, 400)))
    for i in db.vv_items.find({"cat_id": {"$in": [a["Sofa"], a["Cushions"]]}}).sort("order", 1):
        o.patch(f"/vv/products/{i['id']}", json={"name": f"{'Sofa' if i['cat_id'] == a['Sofa'] else 'Cushion'} {i['file'][-8:-4]}", "w": 210, "d": 90, "h": 80, "material": "Linen", "finish": "Natural"})
    cats(o, ma, spa["Kitchen"], ["Hob"])
    cats(o, ma, spa["Master bedroom"], ["Wardrobe"])
    pc = cats(o, mp, spp["Living room"], ["Sofa"])
    o.post(f"/vv/categories/{pc['Sofa']}/products", files=pics(1, 8400, (520, 360)))
    pearl = db.vv_items.find_one({"cat_id": pc["Sofa"]})
    o.patch(f"/vv/products/{pearl['id']}", json={"name": "Pearl sofa", "w": 220, "d": 95, "h": 82, "material": "Boucle", "finish": "Ivory"})
    fa, sa = family(o, f"{name} A", ua)
    fb, sb = family(o, f"{name} B", up)
    liv = spa["Living room"]
    d = o.get(f"/card1/{sa}/inspo", params={"space": liv}).json()
    heart(o, sa, d["space"]["patterns"][1], [liv])
    cush = next(r for r in d["space"]["categories"] if r["name"] == "Cushions")["cards"][1]
    heart(o, sa, cush, [liv])
    ins = o.get(f"/card1/{sa}/inspirational", params={"category": "c:sofa", "group": "c:sofa"}).json()
    ps = next(c for g in ins["groups"] for c in g["cards"] if c["title"] == "Pearl sofa")
    heart(o, sa, ps, [liv], category_name="Sofa")
    pool = next(c for g in o.get(f"/card1/{sa}/inspirational", params={"room": spa["Study"]}).json()["groups"] for c in g["cards"] if c["source"] == "Pool" and c.get("needs_category") and c.get("asset_id"))
    heart(o, sa, pool, [spa["Study"]], category_name="Study table")
    boards = next(g for g in o.get(f"/card1/{sa}/woa", params={"category": "boards"}).json()["groups"] if g["id"] == "boards")["cards"]
    heart(o, sa, boards[0], [spa["Bedroom 2"]], look=True)
    heart(o, sa, boards[1], whole=True)
    fc, sc = family(o, f"{name} C", ua)  # unconfirmed: Pearl sofa + two WoA boards → "Your picks" thumbnails in Summary
    heart(o, sc, ps, [liv], category_name="Sofa")
    heart(o, sc, boards[0], [spa["Bedroom 2"]], look=True)
    heart(o, sc, boards[1], whole=True)
    from p7_helpers import GM_C1102, mob
    r = o.post("/families", json={"name": f"{name} older", "mobile": mob(), "unit_id": GM_C1102, "brief": "Warm wood"})  # self-seeded classic 'older' family (BOOK1 went in REQ-2020)
    assert r.status_code == 200, r.text
    fo = r.json()["id"]
    return {"project": p["project"]["id"], "C": {"family": fc, "present": f"/present/{sc}", "session": sc}, "A": {"family": fa, "present": f"/present/{sa}", "session": sa}, "B": {"family": fb, "present": f"/present/{sb}", "session": sb},
            "older": fo, "spaces_A": spa, "pearl_sofa": ps["key"], "boards": [boards[0]["key"], boards[1]["key"]]}


if __name__ == "__main__":
    drop(NAME)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
