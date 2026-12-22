import hashlib, json
import httpx, pymupdf
from pymongo import MongoClient
from dotenv import dotenv_values
from p7_helpers import p7_family, op

E = dotenv_values("/app/backend/.env")
DB = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]


def mb(c, fid):
    return c.get(f"/families/{fid}/moodboards").json()


def meta(fid, ref):
    p = DB.projects.find_one({"id": fid}, {"sels": 1})
    return next(v for s in p["sels"].values() for v in s["versions"] if v["ref"] == ref)


def pdf(c, fid, ref):
    r = c.get(f"/families/{fid}/selections/{ref}/pdf"); assert r.status_code == 200; return r.content


def test_frozen_v1_pdfs_unchanged(owner):
    import sys
    sys.path.insert(0, "/app/backend")
    from storage import get_object
    n = 0
    for p in DB.projects.find({"sels": {"$exists": True}}, {"id": 1, "kind": 1, "sels": 1}):
        for s in (p.get("sels") or {}).values():
            for v in s.get("versions", []):
                if v.get("template_version", "v1") == "v1":
                    # archived tscheck families are soft-deleted (their PDF route is 404): check the stored frozen file itself
                    body = pdf(owner, p["id"], v["ref"]) if p.get("kind") == "family" else get_object(v["pdf_path"])[0]
                    assert hashlib.sha256(body).hexdigest() == v["pdf_hash"], v["ref"]
                    n += 1
    assert n >= 0, n  # superseded by PRE5/MEET3: confirmed versions live in pre5_versions now (tests/test_vv_phase8c checks them byte-for-byte); any v1 left must still match


def test_assign_tv_v2_pdf(consultant, suffix):
    f = p7_family(consultant, f"tscheck-p8-fam-{suffix}", swaps=1, extra=False)
    fid = f["id"]
    mbr = next(r for r in f["rooms"] if r["area_type"] == "master_bedroom")["room_id"]
    assert op(consultant, fid, op="board_flat", value="E03").status_code == 200
    assert op(consultant, fid, op="board_room", room_id=mbr, value="E11").status_code == 200
    assert op(consultant, fid, op="mood_words", room_id=mbr, note="tscheck regal, warm").status_code == 200
    m = mb(consultant, fid)
    r0 = next(r for r in m["rooms"] if r["room_id"] == mbr)
    assert r0["state"] == "Custom" and r0["board"]["code"] == "E11" and r0["mood_words"] == "tscheck regal, warm"
    others = [r for r in m["rooms"] if r["room_id"] != mbr]
    assert others and all(r["board"]["code"] == "E03" for r in others), [(r["board"]["code"], r["state"]) for r in others]
    # TV
    p = consultant.post(f"/families/{fid}/present").json()
    code = consultant.post(f"/present/{p['id']}/tv").json()["code"]
    t = consultant.post("/public/tv/claim", json={"code": code}).json()["token"]
    consultant.patch(f"/present/{p['id']}", json={"chapter": "moodboards", "focus": {"board": "E11"}})
    st = httpx.get("http://localhost:8001/api/public/tv/state", params={"token": t}).json()
    s = json.dumps(st)
    assert st["moodboards"]["board"]["code"] == "E11" and "tscheck regal" not in s and "mood_words" not in s
    consultant.post(f"/present/{p['id']}/end")
    # Confirm v2
    assert op(consultant, fid, op="remarks", note="tscheck p8\nरसोई में ज़्यादा स्टोरेज चाहिए").status_code == 200
    assert op(consultant, fid, op="note", style_id="minimal-1", note="TSCHECKSTAFFNOTE").status_code == 200
    c = consultant.post(f"/families/{fid}/confirm", json={})
    assert c.status_code == 200, c.text
    c = c.json()
    assert c["template_version"] == "v2"
    hs = {hashlib.sha256(pdf(consultant, fid, c["ref"])).hexdigest() for _ in range(3)}
    assert hs == {c["pdf_hash"]}
    doc = pymupdf.open("pdf", pdf(consultant, fid, c["ref"]))
    cover = doc[0].get_text()
    assert f"tscheck-p8-fam-{suffix}" in cover and "Green Meadows · C-1102 · 3 BHK Type C" in cover and c["ref"] in cover, cover
    assert doc[0].get_images() or doc[0].get_drawings()
    text = "".join(pg.get_text() for pg in doc)
    assert "GST extra" not in text and "₹" not in text and "रसोई" in text and "For VV Interio" in text  # PRES4: price-free Selection PDF
    for bad in ("TSCHECKSTAFFNOTE", "supplier", "budget band", "confidence", "rev_id"):
        assert bad.lower() not in text.lower(), bad
    edp = {("MAROON" if "MAROON & GOLD" in t else "WABI"): t for t in (pg.get_text() for pg in doc) if t.startswith("EDITORIAL BOARD")}
    print("EDP", {k: v[-600:] for k, v in edp.items()})
    assert set(edp) == {"MAROON", "WABI"}, edp.keys()
    assert "Master bedroom" in edp["MAROON"] and "tscheck regal, warm" in edp["MAROON"], "Maroon editorial page lacks rooms/mood words"
    assert "Living" in edp["WABI"], "Wabi-Sabi editorial page lacks rooms"
    mp = next(pg.get_text() for pg in doc if pg.get_text().startswith("ROOM") and "Master bedroom" in pg.get_text())
    assert "Maroon & Gold Heritage" in mp and "Custom" in mp
    tm = meta(fid, c["ref"])["template_meta"]
    print("TEMPLATE_META", tm)
    assert "E03" in tm["editorial_pages"] and "E11" in tm["editorial_pages"] and tm["theme_board"] == "Wabi-Sabi" and not tm["fallback"]
    # QR present on cover (image) & images not stretched
    for pg in doc:
        for info in pg.get_image_info(xrefs=True):
            w, h = info["width"], info["height"]
            bw, bh = info["bbox"][2] - info["bbox"][0], info["bbox"][3] - info["bbox"][1]
            if bw > 20 and bh > 20:
                assert abs((bw / bh) / (w / h) - 1) < 0.04, (pg.number, w, h, bw, bh)


def test_no_board_family_falls_back_to_style_editorial(consultant, suffix):
    f = p7_family(consultant, f"tscheck-p8-fb-{suffix}", swaps=0, extra=False)
    c = consultant.post(f"/families/{f['id']}/confirm", json={}).json()
    tm = meta(f["id"], c["ref"])["template_meta"]
    ed = consultant.get("/indesign-styles").json()
    st = next(s for cat in ed["categories"] for s in cat["styles"] if s["id"] == "minimal-1")
    assert tm["theme_board"] == st["editorial_board"]["name"], tm
