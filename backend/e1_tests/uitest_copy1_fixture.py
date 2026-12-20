"""COPY1 UI fixture: 'uitest COPY1' — Aqua · Model A (8 spaces, 30 patterns, 300 products: Living room Sofa ×100 + TV cabinet ×100, Master bedroom Wardrobe ×100;
walkthrough link + gallery), Pearl · Model P (Living room, Kitchen), Orion · Model O ("living  room" + Bedroom, no Sofa), Olive: a 144-flat test tower on Model T
(empty), Aries 901: one flat with no model (independent home), family F on Pearl's flat with hearts + a confirmed version (must never change).
Tiny solid images; localhost uploads stay on Emergent.
  cd /app/backend && python e1_tests/uitest_copy1_fixture.py        → resets, prints ids
  cd /app/backend && python e1_tests/uitest_copy1_fixture.py --drop → removes it (batches + versions too)"""
import io
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop as drop_site  # noqa: E402
from uitest_pre3_fixture import family  # noqa: E402
from uitest_pre4_fixture import cats  # noqa: E402

NAME = "uitest COPY1"
SPACES = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Kids room", "Study", "Balcony"]


def pics(n, base):
    out = []
    for i in range(n):
        b = io.BytesIO()
        k = base + i
        Image.new("RGB", (64, 48), (k % 251, (k // 251) % 251, (k * 7) % 241)).save(b, "PNG")
        out.append(("files", (f"copy1-{k}.png", b.getvalue(), "image/png")))
    return out


def model(o, tower, codes, spaces, name):
    o.post(f"/vv/towers/{tower}/paste", json={"text": "\n".join(codes)})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{tower}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{tower}/models", json={"ref_unit_id": fl[codes[0]], "name": name}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n, "size_l": 12, "size_w": 10} for n in spaces]}).json()
    return m, {s["name"]: s["id"] for s in m["spaces"]}, fl


def drop(name=NAME):
    s = db.sites.find_one({"name": name, "test_only": True})
    if s:
        db.copy_batches.delete_many({"site_id": s["id"]})
    fids = [f["id"] for f in db.projects.find({"kind": "family", "name": {"$in": [f"{name} {p}{s}" for p in ("F",) for s in ("", " family")]}}, {"id": 1})]  # only the family this fixture made
    db.pre5_versions.delete_many({"family_id": {"$in": fids}})
    drop_site(name)


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    ma, spa, fa = model(o, tw["Aqua"], ["101"], SPACES, "Model A")
    k = 0
    for i, s in enumerate(SPACES):
        n = 4 if i < 6 else 3
        o.post(f"/vv/models/{ma['id']}/spaces/{spa[s]}/patterns", files=pics(n, 10000 + k))
        k += n
    for sp, names in (("Living room", ["Sofa", "TV cabinet"]), ("Master bedroom", ["Wardrobe"])):
        for j, (n, cid) in enumerate(cats(o, ma, spa[sp], names).items()):
            o.post(f"/vv/categories/{cid}/products", files=pics(100, 20000 + 1000 * (len(n) + j) + (300 if sp != "Living room" else 0)))
    o.put(f"/vv/models/{ma['id']}/walkthrough", json={"url": "https://my.matterport.com/show/?m=copy1demo"})
    o.put(f"/vv/models/{ma['id']}/gallery", json={"url": "https://example.com/copy1-gallery"})
    mp, spp, fp = model(o, tw["Pearl"], ["301"], ["Living room", "Kitchen"], "Model P")
    mo, spo, _ = model(o, tw["Orion"], ["401"], ["living  room", "Bedroom"], "Model O")
    codes = [f"{f}{u:02d}" for f in range(1, 25) for u in range(1, 7)]  # 24 floors × 6 = 144
    mt, _, ft = model(o, tw["Olive"], codes, ["Living room", "Master bedroom"], "Model T")
    o.post(f"/vv/towers/{tw['Olive']}/apply-model", json={"ids": list(ft.values()), "model_id": mt["id"]})
    o.post(f"/vv/towers/{tw['Aries']}/paste", json={"text": "901"})
    home = next(x["id"] for f in o.get(f"/vv/towers/{tw['Aries']}").json()["floors"] for x in f["flats"] if x["code"] == "901")
    fid, sid = family(o, f"{name} F", fp["301"])
    liv = spp["Living room"]
    o.post(f"/vv/models/{mp['id']}/spaces/{liv}/patterns", files=pics(3, 30000))
    pat = o.get(f"/card1/{sid}/inspo", params={"space": liv}).json()["space"]["patterns"][0]
    o.post(f"/card1/{sid}/heart", json={"key": pat["key"], "kind": "pattern", "title": pat["title"], "asset_id": pat["asset_id"], "rooms": [liv]})
    o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    return {"project": p["project"]["id"], "towers": tw, "model_A": ma["id"], "spaces_A": spa, "model_P": mp["id"], "model_O": mo["id"], "model_T": mt["id"],
            "olive_flats": len(ft), "home": home, "family": fid, "session": sid, "present": f"/present/{sid}", "pearl_flat": fp["301"]}


if __name__ == "__main__":
    drop(NAME)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
