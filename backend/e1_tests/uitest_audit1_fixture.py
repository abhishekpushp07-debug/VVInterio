"""AUDIT1 fixture: 'uitest Veena Vatika audit' — Olive · Model 101 (8 spaces, 3 photo-size patterns each, walkthrough + gallery links, a drawn 2D plan PNG
and a 3D render image), products (Living room Sofa ×3 + Cushions ×2, Master bedroom Wardrobe ×2), family "uitest audit family" on Olive 101 with a few
hearts (pattern, cushion, WoA board as a look). Idempotent: reuses the standing families / sessions (lib1/uitest_audit1_fixture.json); --reset recreates, --drop removes. Older family = this fixture's own exact-ID older-shape family (registered as 'audit1-older'); the
seeded Anita Kapoor family is never handed out or touched.
  cd /app/backend && python e1_tests/uitest_audit1_fixture.py        → resets, prints ids + Present URL
  cd /app/backend && python e1_tests/uitest_audit1_fixture.py --drop → removes it"""
import io
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop  # noqa: E402
from uitest_pre5_fixture import heart  # noqa: E402

NAME = "uitest Veena Vatika audit"
SPACES = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Kids room", "Study", "Balcony"]
OLDER_TAG = "audit1-older"  # test_registry tag of this fixture's own older-shape family (exact ID)


def drop_older():
    for r in db.test_registry.find({"tag": OLDER_TAG}, {"_id": 0, "id": 1}):
        for c in ("present_sessions", "card1_selections", "card1_undo", "tv_links"):
            db[c].delete_many({"family_id": r["id"]})
        db.projects.delete_one({"id": r["id"], "kind": "family"})
        db.test_registry.delete_one({"id": r["id"]})


def make_older(o):
    """An older-shape family (no VV project scope; InDesign compare + a chosen style) on a free test-only flat, owned by this fixture."""
    taken = set(db.projects.distinct("flats.unit_id", {"kind": "family"}))
    u = next(u for u in db.units.find({"test_only": True, "layout_id": {"$ne": None}}, {"_id": 0, "id": 1}).sort("label", 1) if u["id"] not in taken)
    f = o.post("/families", json={"name": f"{NAME} older family", "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}", "unit_id": u["id"], "consent": True}).json()
    db.test_registry.update_one({"id": f["id"]}, {"$set": {"id": f["id"], "tag": OLDER_TAG}}, upsert=True)
    v = o.get(f"/families/{f['id']}/indesign", params={"theme": "minimal", "unit_id": u["id"]}).json()
    for sid in ("minimal-1", "minimal-2"):
        v = o.patch(f"/families/{f['id']}/selection", json={"unit_id": u["id"], "version": v["version"], "op": "compare", "style_id": sid, "value": "on"}).json()
    s = o.post(f"/families/{f['id']}/present").json()
    o.patch(f"/present/{s['id']}", json={"chapter": "indesign"})
    o.post(f"/present/{s['id']}/end")
    return {"family": f["id"], "unit": u["id"], "session": s["id"], "present": f"/present/{s['id']}"}


def photo(seed, size=(1600, 1200)):
    """A photo-weight JPEG (~300-500 KB): soft gradient room with furniture-like blocks and noise."""
    r = random.Random(seed)
    im = Image.new("RGB", size, (r.randint(150, 230), r.randint(140, 220), r.randint(120, 200)))
    d = ImageDraw.Draw(im)
    for _ in range(14):
        x, y = r.randint(0, size[0]), r.randint(size[1] // 3, size[1])
        d.rectangle([x, y, x + r.randint(120, 520), y + r.randint(80, 360)], fill=(r.randint(40, 200), r.randint(40, 180), r.randint(40, 160)))
    im = im.filter(ImageFilter.GaussianBlur(2))
    noise = Image.effect_noise(size, 28).convert("RGB")
    im = Image.blend(im, noise, 0.12)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85)
    return b.getvalue()


def files(n, seed, size=(1600, 1200)):
    return [("files", (f"audit-{seed + i}.jpg", photo(seed + i, size), "image/jpeg")) for i in range(n)]


def plan2d():
    im = Image.new("RGB", (2000, 1400), "white")
    d = ImageDraw.Draw(im)
    rooms = [(80, 80, 900, 700, "LIVING 14'x11'"), (900, 80, 1400, 700, "DINING"), (1400, 80, 1920, 700, "KITCHEN"), (80, 700, 700, 1320, "MASTER BED"),
             (700, 700, 1200, 1320, "BED 2"), (1200, 700, 1600, 1320, "KIDS"), (1600, 700, 1920, 1000, "STUDY"), (1600, 1000, 1920, 1320, "BALCONY")]
    for x0, y0, x1, y1, t in rooms:
        d.rectangle([x0, y0, x1, y1], outline="black", width=8)
        d.text((x0 + 30, y0 + 30), t, fill="black")
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def make():
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": NAME}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    o.post(f"/vv/towers/{tw['Olive']}/paste", json={"text": "101\n102\n201"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{tw['Olive']}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{tw['Olive']}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n, "size_l": 12, "size_w": 10} for n in SPACES]}).json()
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    for i, s in enumerate(m["spaces"]):
        o.post(f"/vv/models/{m['id']}/spaces/{s['id']}/patterns", files=files(3, 7000 + i * 10))
    o.put(f"/vv/models/{m['id']}/walkthrough", json={"url": "https://kuula.co/share/collection/7lVLq?logo=1&info=1&fs=1&vr=0&sd=1&thumbs=1", "default_mode": "auto_walk"})
    o.put(f"/vv/models/{m['id']}/gallery", json={"url": "https://photos.app.goo.gl/uitestAuditGallery"})
    r2 = o.post(f"/vv/models/{m['id']}/plans/2d", files={"file": ("olive-101-2d.png", plan2d(), "image/png")})
    r3 = o.post(f"/vv/models/{m['id']}/plans/3d", files={"file": ("olive-101-3d.jpg", photo(7999), "image/jpeg")})
    cat = {}
    for space, names in (("Living room", ["Sofa", "Cushions"]), ("Master bedroom", ["Wardrobe"])):
        cat.update({c["name"]: c["id"] for c in o.post(f"/vv/models/{m['id']}/spaces/{sp[space]}/categories", json={"names": names}).json()["categories"]})
    o.patch(f"/vv/categories/{cat['Cushions']}", json={"allow_several": True})
    for n, k, seed in (("Sofa", 3, 7300), ("Cushions", 2, 7400), ("Wardrobe", 2, 7500)):
        o.post(f"/vv/categories/{cat[n]}/products", files=files(k, seed, (1200, 900)))
    f = o.post("/families", json={"name": "uitest audit family", "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}", "unit_id": fl["101"], "consent": True}).json()
    s = o.post(f"/families/{f['id']}/present").json()
    liv = sp["Living room"]
    d = o.get(f"/card1/{s['id']}/inspo", params={"space": liv}).json()
    heart(o, s["id"], d["space"]["patterns"][1], [liv])
    heart(o, s["id"], next(r for r in d["space"]["categories"] if r["name"] == "Cushions")["cards"][0], [liv])
    boards = next(g for g in o.get(f"/card1/{s['id']}/woa", params={"category": "boards"}).json()["groups"] if g["id"] == "boards")["cards"]
    heart(o, s["id"], boards[0], [sp["Master bedroom"]], look=True)
    older = make_older(o)
    return {"project": p["project"]["id"], "tower_olive": tw["Olive"], "model": m["id"], "status": o.get(f"/vv/models/{m['id']}").json()["status"],
            "plan2d": r2.status_code, "plan3d": r3.status_code, "family": f["id"], "session": s["id"], "present": f"/present/{s['id']}", "spaces": sp, "categories": cat,
            "older": older}


STATE = "/app/memory/product/lib1/uitest_audit1_fixture.json"  # the standing fixture (exact IDs), reused until --reset


def standing():
    try:
        st = json.load(open(STATE))
    except (OSError, ValueError):
        return None
    ok = db.projects.find_one({"id": st["family"]}) and db.present_sessions.find_one({"id": st["session"]}) \
        and db.projects.find_one({"id": st["older"]["family"]}) and db.present_sessions.find_one({"id": st["older"]["session"]})
    return st if ok else None


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop(NAME)
        drop_older()
        print(json.dumps({"dropped": NAME}))
    elif "--reset" not in sys.argv and (st := standing()):
        print(json.dumps({**st, "reused": True}, indent=1))
    else:
        drop(NAME)
        drop_older()
        st = make()
        json.dump(st, open(STATE, "w"), indent=1)
        print(json.dumps(st, indent=1))
