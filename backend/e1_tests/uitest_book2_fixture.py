"""BOOK2 fixture 'uitest BOOK2' (own names — other fixtures never delete it):
  · VV customer A on a model with 8 rooms (long names), a gallery (8 photos) and a 2D plan, with ~40 hearts of every kind (long titles)
  · VV customer B on the SAME model with 2 hearts (isolation)
  · an older family (HRT1-style: earlier hearts, favourites, swaps, extras + 2 native hearts)
Run: python e1_tests/uitest_book2_fixture.py   ·   --drop removes exactly these records."""
import io
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, make as make_card1  # noqa: E402
from uitest_hrt1_fixture import assets, drop as drop_hrt1, older, sel_row, vv_customers  # noqa: E402

NAME = "uitest BOOK2"
ROOMS = ["Living room", "Dining", "Master bedroom with walk-in wardrobe", "Kids' bedroom", "Guest bedroom", "Kitchen", "Study", "Balcony"]
LONG = "Hand-carved Sheesham wood four-poster bed with brass inlay and cane headboard panels"


def png(seed, w=1600, h=1000, label=""):
    im = Image.new("RGB", (w, h), ((seed * 37) % 200 + 30, (seed * 91) % 200 + 30, (seed * 53) % 200 + 30))
    d = ImageDraw.Draw(im)
    d.rectangle([w * 0.1, h * 0.1, w * 0.9, h * 0.9], outline=(255, 255, 255), width=8)
    d.text((w * 0.15, h * 0.15), label or f"BOOK2 {seed}", fill=(255, 255, 255))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def drop(name=NAME):
    drop_hrt1(name)


def make(name=NAME):
    o = client_for("owner@vvinterio.test")
    d = make_card1(name)
    vc = vv_customers(d, name)
    mid = vc["A"]["model"]
    m = db.models.find_one({"id": mid}, {"_id": 0, "spaces": 1})
    keep = [{"id": s["id"], "name": s["name"], "size_l": s.get("size_l"), "size_w": s.get("size_w")} for s in m["spaces"]]
    sizes = [(14, 11), (10, 9), (15, 13), (12, 10), (11, 10), (10, 8), (9, 8), (8, 5)]
    spaces = keep + [{"name": n, "size_l": sizes[i][0], "size_w": sizes[i][1]} for i, n in enumerate(ROOMS) if i >= len(keep)]
    r = o.put(f"/vv/models/{mid}/spaces", json={"spaces": spaces})
    assert r.status_code == 200, r.text
    sp = {s["name"]: s["id"] for s in r.json()["spaces"]}
    for i, n in enumerate(ROOMS[:8]):
        g = o.post(f"/vv/models/{mid}/gallery/photos", data={"space_id": sp[n]}, files={"file": (f"g{i}.png", png(500 + i, label=f"Gallery · {n}"), "image/png")})
        assert g.status_code == 200, g.text
    pl = o.post(f"/vv/models/{mid}/plans/2d", files={"file": ("plan.png", png(900, 1800, 1200, "2D plan · BOOK2"), "image/png")})
    assert pl.status_code == 200, pl.text
    a = vc["A"]
    im = assets(48)
    kinds = [("design", "InDesign"), ("board", "InDesign"), ("vibe", "InDesign"), ("palette", "InDesign"), ("picture", "Inspirational"), ("poster", "Inspirational"),
             ("specific", "Inspirational"), ("starter", "Inspirational"), ("item", "World of Aesthetics"), ("board", "World of Aesthetics")]
    rows, k = [], 0
    for ri, n in enumerate(ROOMS):
        for j in range(5):
            kind, src = kinds[k % len(kinds)]
            title = f"{LONG} · {n} {j + 1}" if k % 7 == 0 else f"{kind.title()} for {n} {j + 1}"
            rows.append(sel_row(a["family"], a["unit"], a["session"], f"{kind}:book2-{k}", kind, title, im[k % len(im)], (sp[n], n), source=src))
            k += 1
    rows.append(sel_row(a["family"], a["unit"], a["session"], "design:book2-whole", "design", "Whole-home calm teak design", im[3], source="InDesign"))
    db.card1_selections.insert_many([dict(x) for x in rows])
    b = vc["B"]
    db.card1_selections.insert_many([sel_row(b["family"], b["unit"], b["session"], "picture:book2-b1", "picture", "Only family B's picture", im[40], (sp["Living room"], "Living room"), source="Inspirational"),
                                     sel_row(b["family"], b["unit"], b["session"], "board:book2-b2", "board", "Only family B's board", im[41], (sp["Dining"], "Dining"), source="InDesign")])
    return {"vv_a": {**a, "hearts": len(rows), "rooms": len(ROOMS)}, "vv_b": b, "older": older(name), "model": mid, "project": d["project"]}


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop()
        print(json.dumps({"dropped": NAME}))
    else:
        print(json.dumps(make(), indent=1))
