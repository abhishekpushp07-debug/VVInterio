"""GAL1 fixture: 'uitest GAL1' — a VV project whose Olive and Marine models were imported from the local fake sites (gal1_fake_site.py) and whose
Pearl model has no imported photos (the existing embed stays). Olive also has a GLB 3D plan; the link's Olive_Plan.pdf became its 2D plan.
Customers: 'uitest GAL1 Olive family' (Olive 101), 'uitest GAL1 Marine family' (Marine 101), 'uitest GAL1 Pearl family' (Pearl 101).
  cd /app/backend && python e1_tests/uitest_gal1_fixture.py        → resets, prints ids (starts the fake site on 127.0.0.1:8765 while seeding)
  cd /app/backend && python e1_tests/uitest_gal1_fixture.py --drop → removes it
For Refresh from link in the browser keep the fake site running: python e1_tests/gal1_fake_site.py 8765"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_vvc1_fixture import drop as drop_vv  # noqa: E402
from uitest_vvc1_fixture import register  # noqa: E402

NAME = "uitest GAL1"
SUGGEST = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Guest/Child room", "Study", "Balconies"]


def glb():
    """A small valid GLB: one coloured box."""
    p = [(-1, -0.5, -1), (1, -0.5, -1), (1, 0.5, -1), (-1, 0.5, -1), (-1, -0.5, 1), (1, -0.5, 1), (1, 0.5, 1), (-1, 0.5, 1)]
    idx = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5]
    pos = b"".join(struct.pack("<3f", *v) for v in p)
    ind = b"".join(struct.pack("<H", i) for i in idx)
    ind += b"\0" * (-len(ind) % 4)
    bin_ = pos + ind
    gl = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
          "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1, "material": 0}]}],
          "materials": [{"pbrMetallicRoughness": {"baseColorFactor": [0.64, 0.24, 0.3, 1], "metallicFactor": 0.1, "roughnessFactor": 0.8}}],
          "buffers": [{"byteLength": len(bin_)}],
          "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(pos), "target": 34962}, {"buffer": 0, "byteOffset": len(pos), "byteLength": len(idx) * 2, "target": 34963}],
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": 8, "type": "VEC3", "min": [-1, -0.5, -1], "max": [1, 0.5, 1]},
                        {"bufferView": 1, "componentType": 5123, "count": len(idx), "type": "SCALAR"}]}
    js = json.dumps(gl).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bin_), b"BIN\0") + bin_
    return struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body


def plan_png():
    import io
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1400, 900), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([60, 60, 1340, 840], outline="black", width=6)
    d.line([700, 60, 700, 840], fill="black", width=4)
    d.text((90, 90), "Pearl 2D plan (fixture)", fill="black")
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def drop(name=NAME):
    old = db.sites.distinct("id", {"name": name, "test_only": True, "vv1": True})  # REL3: sites made before the registry existed (exact name, test-only) go too
    register(name, "sites", old)
    register(name, "families", db.projects.distinct("id", {"project_scope": {"$in": old}, "kind": {"$in": ["family", "family_deleted"]}}))
    mids = [m["id"] for m in db.models.find({"site_id": {"$in": db.sites.distinct("id", {"name": name, "test_only": True})}}, {"id": 1})]
    db.gal1_undo.delete_many({"model_id": {"$in": mids}})
    db.gal1_previews.delete_many({"model_id": {"$in": mids}})
    drop_vv(name)


def make(name=NAME, base=None, pre="63"):
    import gal1_fake_site
    drop(name)
    srv = None
    if not base:
        try:
            srv, base = gal1_fake_site.serve(8765)
        except OSError:  # already running (python e1_tests/gal1_fake_site.py 8765)
            base = "http://127.0.0.1:8765"
    try:
        o = client_for("owner@vvinterio.test")
        p = o.post("/vv/projects", json={"name": name}).json()
        register(name, "sites", [p["project"]["id"]])  # REL3: exact-id registry, so an interrupted run is dropped next time
        tw = {t["name"]: t["id"] for t in p["towers"]}
        for t in ("Olive", "Marine", "Pearl"):
            assert o.post(f"/vv/towers/{tw[t]}/paste", json={"text": "101\n102", "anyway": True}).status_code == 200
        units = {(t, u["number"]): u["id"] for t in ("Olive", "Marine", "Pearl") for u in db.units.find({"tower_id": tw[t]}, {"_id": 0, "id": 1, "number": 1})}
        out = {"project": p["project"]["id"], "base": base}
        for t, link in (("Olive", f"{base}/olive/"), ("Marine", f"{base}/marine/"), ("Pearl", f"{base}/broken/")):
            m = o.post(f"/vv/towers/{tw[t]}/models", json={"ref_unit_id": units[(t, "101")]}).json()
            o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": x, "size_l": 10, "size_w": 12} for x in SUGGEST]})
            o.put(f"/vv/models/{m['id']}/walkthrough", json={"url": link, "default_mode": "auto_walk"})
            if t != "Pearl":
                r = o.post(f"/vv/models/{m['id']}/gallery/import", json={"url": link})
                assert r.status_code == 200, r.text
            if t == "Olive":
                assert o.post(f"/vv/models/{m['id']}/plans/3d", files={"file": ("olive-box.glb", glb(), "model/gltf-binary")}).status_code == 200
            if t == "Pearl":
                o.post(f"/vv/models/{m['id']}/plans/2d", files={"file": ("pearl-plan.png", plan_png(), "image/png")})
            assert o.post(f"/vv/towers/{tw[t]}/apply-model", json={"ids": [units[(t, "101")], units[(t, "102")]], "model_id": m["id"]}).status_code == 200
            c = o.post(f"/vv/projects/{out['project']}/customers", json={"name": f"{name} {t}", "mobile": f"{pre}0000000{len(out)}", "unit_id": units[(t, "101")]})
            assert c.status_code == 200, c.text
            register(name, "families", [c.json()["id"]])
            out[t] = {"model": m["id"], "unit": units[(t, "101")], "customer": c.json()["id"], "link": link}
        return out
    finally:
        if srv:
            srv.shutdown()


if __name__ == "__main__":
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
