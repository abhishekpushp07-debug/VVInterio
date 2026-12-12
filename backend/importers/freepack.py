import re

import pymupdf
from starlette.concurrency import run_in_threadpool

from core import db, now_iso, stable_id
from importers.legacy import PDF, build, file_digest, store_images

CHIP = "PxHere / Wikimedia Commons • CC0"
SWATCH_CAPTION = "Base colour map — match a physical sample before specifying"
INSPIRATION = {"R024", "R007", "R033"}


def extract(path: str) -> dict:
    """Maps each R/T code to the image directly above its caption on pp. 251–273."""
    doc = pymupdf.open(path)
    out = {}
    for pno in range(250, 273):
        page = doc[pno]
        W = page.rect.width
        imgs = [(i["bbox"], i["xref"]) for i in page.get_image_info(xrefs=True) if i["bbox"][2] - i["bbox"][0] > 60]
        lines = []
        for b in page.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                lines.append((ln["bbox"], " ".join(s["text"] for s in ln["spans"]).strip()))
        for bbox, text in lines:
            m = re.match(r"^([RT]\d{3})\s*/\s*(.+)$", text)
            if not m or bbox[1] < 140:
                continue
            col = bbox[0] < W / 2
            cands = [(bbox[1] - ib[3], x) for ib, x in imgs if ((ib[0] + ib[2]) / 2 < W / 2) == col and -5 <= bbox[1] - ib[3] < 40]
            below = [(lb[1] - bbox[3], t) for lb, t in lines if (lb[0] < W / 2) == col and 0 <= lb[1] - bbox[3] < 20 and t]
            if not cands:
                continue
            xref = min(cands)[1]
            img = doc.extract_image(xref)
            out[m.group(1)] = {"page": pno + 1, "xref": xref, "header": m.group(2), "caption": min(below)[1] if below else None,
                               "data": img["image"], "mime": "image/" + ("jpeg" if img["ext"] in ("jpg", "jpeg") else img["ext"])}
    return out


async def run(job: dict, progress) -> dict:
    await progress(stage="Reading master PDF pages 251–275", done=0, total=0)
    sha, size = await run_in_threadpool(file_digest, PDF)
    found = await run_in_threadpool(extract, PDF)
    pack = {x["id"]: x for x in build()["freePack"]["items"]}
    codes = sorted(c for c in found)
    stored = {d["source_key"] async for d in db.assets.find({"source": "freepack", "status": "stored"}, {"source_key": 1})}
    todo = [(f"freepack:{c}", i, {"code": c, "page": found[c]["page"]}) for i, c in enumerate(codes) if f"freepack:{c}" not in stored]
    before = await db.assets.count_documents({"source": "freepack"})

    def read(i):
        c = codes[i]
        return found[c]["data"], found[c]["mime"], {}
    new_images, failed = await store_images(job["id"], "freepack", todo, read, progress,
                                            done_offset=len(codes) - len(todo), total=len(codes))
    assets = {d["meta"]["code"]: d async for d in db.assets.find({"source": "freepack"}, {"_id": 0, "id": 1, "meta": 1, "variants": 1})}
    mismatches, new_refs = [], 0
    for c in codes:
        meta, f = pack.get(c, {}), found[c]
        if meta and f["caption"] and not meta["name"].startswith(f["caption"]):
            mismatches.append({"code": c, "pdf_caption": f["caption"], "pack_name": meta["name"]})
        a = assets.get(c)
        is_room = c.startswith("R")
        name = f["caption"] or meta.get("name")
        if meta and f["caption"] and meta["name"].startswith(f["caption"]):
            name = meta["name"]  # caption wraps onto a second line in the PDF
        doc = {"id": stable_id("freeref", c), "code": c, "kind": "room" if is_room else "swatch",
               "pdf_header": f["header"], "area": meta.get("area"),
               "suggested_theme": meta.get("suggestedDirection"), "page": f["page"], "source": meta.get("source"),
               "source_url": meta.get("sourcePage"), "licence": meta.get("licence"), "credit": meta.get("credit"),
               "role": meta.get("role"), "original_size": [meta.get("width"), meta.get("height")],
               "labels": (["Illustrative reference"] + (["Inspiration"] if c in INSPIRATION else [])) if is_room else ["Base colour map"],
               "chip": CHIP if is_room else f"{meta.get('source', 'Poly Haven')} • CC0",
               "caption": None if is_room else SWATCH_CAPTION,
               "ceiling_detail": is_room and (meta.get("area") == "Ceilings"), "created_at": now_iso()}
        r = await db.free_refs.update_one({"code": c}, {"$setOnInsert": doc, "$set": {
            "name": name, "asset_id": a["id"] if a else None,
            "img": {k: a["variants"][k]["w"] for k in ("card", "large")} if a else None}}, upsert=True)
        new_refs += 1 if r.upserted_id else 0
    new_models = 0
    for m in (x for x in build()["freePack"]["items"] if x["kind"] == "gltf"):
        r = await db.free_models.update_one({"code": m["id"]}, {"$setOnInsert": {
            "id": stable_id("model", m["id"]), "code": m["id"], "name": m["name"], "path": m["file"],
            "dependencies": len(m.get("dependencies", [])), "page": m["page"], "status": "File not supplied",
            "poly_haven_url": m["sourcePage"], "licence": m["licence"], "credit": m["credit"]}}, upsert=True)
        new_models += 1 if r.upserted_id else 0
    after = await db.assets.count_documents({"source": "freepack"})
    return {"source": {"path": PDF, "sha256": sha, "bytes": size},
            "totals": {"room_references": sum(1 for c in codes if c.startswith("R")),
                       "swatches": sum(1 for c in codes if c.startswith("T")),
                       "models": await db.free_models.count_documents({}), "new_asset_ids": after - before,
                       "new_images": new_images, "new_references": new_refs, "new_models": new_models},
            "caption_mismatches": mismatches, "broken": failed}
