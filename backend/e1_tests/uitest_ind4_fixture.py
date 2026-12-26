"""IND4 fixture 'uitest IND4': two VV families (A, B) on one test model (8 spaces) + "Home ♥" boards cut from a real vibe-board-style PDF
(8 approved Vibe Board posters laid out as a 6-page PDF: full-page boards and 2-up pages) through the shared PDF cutter:
Living room 4 · Master bedroom 3 · Kitchen 2 (whole pages). 0 paid AI. Run: python e1_tests/uitest_ind4_fixture.py   ·   --drop"""
import io
import json
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, make as make_card1  # noqa: E402
from uitest_hrt1_fixture import drop as drop_hrt1, vv_customers  # noqa: E402

NAME = "uitest IND4"
OUT = "/app/memory/product/ind4/fixture.json"
PDF = "/app/memory/product/ind4/fixture_boards.pdf"
ROOMS = ["Living room", "Dining", "Master bedroom", "Kids' bedroom", "Guest bedroom", "Kitchen", "Study", "Balcony"]


def poster(aid, w):
    from storage import get_object
    a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})
    im = Image.open(io.BytesIO(get_object((a["variants"].get("large") or a["variants"]["original"])["path"])[0])).convert("RGB")
    im.thumbnail((w, w * 2))
    return im


def make_pdf():
    """A designer-style board PDF: p1–p4 one board per page with a caption, p5–p6 two boards side by side."""
    aids = [v["render"]["asset_id"] for v in db.vibe_boards.find({"status": "approved", "render.asset_id": {"$ne": None}}, {"_id": 0, "render": 1}).sort("id", 1).limit(8)]
    f = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSerif.ttf", 44)
    pages = []
    for i in range(6):
        pg = Image.new("RGB", (1240, 1754), (250, 247, 241))
        d = ImageDraw.Draw(pg)
        d.text((80, 50), f"VV Interio · custom InDesign · board {i + 1}", fill=(40, 36, 30), font=f)
        if i < 4:
            im = poster(aids[i], 1100)
            im.thumbnail((1100, 1540))
            pg.paste(im, ((1240 - im.width) // 2, 150))
        else:
            for j in range(2):
                im = poster(aids[4 + (i - 4) * 2 + j], 520)
                im.thumbnail((520, 1500))
                pg.paste(im, (80 + j * 580, 150))
        pages.append(pg)
    pages[0].save(PDF, "PDF", resolution=150, save_all=True, append_images=pages[1:])
    return PDF


def drop():
    fx = json.load(open(OUT)) if os.path.exists(OUT) else {}
    fids = [f["id"] for f in db.projects.find({"$or": [{"name": {"$regex": f"^{NAME}"}}, {"family.name": {"$regex": f"^{NAME}"}}]}, {"id": 1})]
    for c in ("pre5_versions", "meet3_pdf_jobs", "sum_notes", "step_notes"):
        db[c].delete_many({"family_id": {"$in": fids}})
    if fx.get("model"):
        db.vv_items.delete_many({"kind": "board", "site_id": fx["site"]})
        db.pdf_jobs.delete_many({"place_id": fx["model"]})
        db.pdf_candidates.delete_many({"job_id": fx.get("pdf_job")})
        db.pdf_jobs.delete_many({"id": fx.get("pdf_job")})
        db.vv1_log.delete_many({"site_id": fx["site"], "kind": "boards"})
        db.copy_batches.delete_many({"source_id": fx["model"]})
    drop_hrt1(NAME)


def zero_family(o, d, m, spaces):
    """JRN-2150: family C on flat 105 with its own model (same spaces, 0 boards) — its InDesign chapter has no Home ♥ tab."""
    tid = m["tower_id"]
    if not db.units.find_one({"tower_id": tid, "number": "105"}):
        assert o.post(f"/vv/towers/{tid}/paste", json={"text": "105", "anyway": True}).status_code == 200
    u = db.units.find_one({"tower_id": tid, "number": "105"}, {"_id": 0, "id": 1})
    mm = o.post(f"/vv/towers/{tid}/models", json={"ref_unit_id": u["id"], "name": f"{NAME} zero-board model"})
    assert mm.status_code == 200, mm.text[:200]
    assert o.put(f"/vv/models/{mm.json()['id']}/spaces", json={"spaces": [{"name": x["name"], "size_l": x.get("size_l") or 12, "size_w": x.get("size_w") or 10} for x in spaces]}).status_code == 200
    c = o.post(f"/vv/projects/{d['project']}/customers", json={"name": f"{NAME} VV C (no boards)", "mobile": f"63{int(time.time()) % 100000000:08d}", "unit_id": u["id"]})
    assert c.status_code == 200, c.text
    sid = o.post(f"/vv/customers/{c.json()['id']}/present", json={"unit_id": u["id"]}).json()
    sid = sid.get("id") or sid.get("session", {}).get("id")
    return {"family": c.json()["id"], "session": sid, "unit": u["id"], "flat": "105", "model": mm.json()["id"], "present": f"/present/{sid}"}


def make():
    o = client_for("owner@vvinterio.test")
    d = make_card1(NAME)
    vc = vv_customers(d, NAME)
    mid = vc["A"]["model"]
    m = db.models.find_one({"id": mid}, {"_id": 0, "spaces": 1, "site_id": 1, "tower_id": 1})
    keep = [{"id": s["id"], "name": s["name"], "size_l": s.get("size_l"), "size_w": s.get("size_w")} for s in m["spaces"]]
    spaces = keep + [{"name": n, "size_l": 12, "size_w": 10} for i, n in enumerate(ROOMS) if i >= len(keep)]
    assert o.put(f"/vv/models/{mid}/spaces", json={"spaces": spaces}).status_code == 200
    sp = {s["name"]: s["id"] for s in db.models.find_one({"id": mid}, {"_id": 0, "spaces": 1})["spaces"]}
    living = next(k for k in sp if k.lower().startswith("living"))
    r = o.post(f"/vv/models/{mid}/pdfs", data={"target": "boards", "space_id": sp[living], "cat_id": ""}, files={"file": ("Custom InDesigns.pdf", open(make_pdf(), "rb"), "application/pdf")})
    assert r.status_code == 200, r.text[:300]
    jid = r.json()["id"]
    t0 = time.time()
    while True:
        j = o.get(f"/vv/pdfs/{jid}").json()
        if j["job"].get("status") in ("done", "failed"):
            break
        assert time.time() - t0 < 240, j["job"]
        time.sleep(2)
    cands = [c for g in j["pages"] for c in g["candidates"]]
    emb = [c for c in cands if c["kind"] == "embedded"]
    whole = [c for c in cands if c["kind"] == "page"][4:6]
    groups = [(living, [c["id"] for c in emb[:4]]), (next(k for k in sp if k.lower().startswith("master")), [c["id"] for c in emb[4:7]]),
              (next(k for k in sp if k.lower().startswith("kitchen")), [c["id"] for c in whole])]
    for name, ids in groups:
        assert o.post(f"/vv/pdfs/{jid}/assign", json={"ids": ids, "space_id": sp[name]}).status_code == 200
    add = o.post(f"/vv/pdfs/{jid}/add", json={"ids": [i for _, ids in groups for i in ids]})
    assert add.status_code == 200 and add.json()["added"] == 9, add.text[:400]
    out = {"model": mid, "site": m["site_id"], "tower": m["tower_id"], "a": vc["A"], "b": vc["B"], "c": zero_family(o, d, m, spaces), "project": d["project"], "pdf_job": jid, "pdf": PDF,
           "spaces": {k: sp[k] for k, _ in groups}, "counts": {k: len(v) for k, v in groups}, "embedded": len(emb), "pages": len([c for c in cands if c["kind"] == "page"])}
    json.dump(out, open(OUT, "w"), indent=1)
    return out


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop()
        print(json.dumps({"dropped": NAME}))
    else:
        print(json.dumps(make(), indent=1))
