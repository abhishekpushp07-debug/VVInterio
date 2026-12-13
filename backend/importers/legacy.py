import asyncio
import base64
import hashlib
import json
import mmap
import os
import re
from functools import lru_cache

from starlette.concurrency import run_in_threadpool

import logging

from core import SOURCE_DIR as SRC_DIR, AppError, db, fold, now_iso, source_path, stable_id
from media import make_asset

BUILD_NAME = "VV_Interior_V3_Build_Data.json"
WHOLEFLAT = os.path.join(SRC_DIR, "VV-Interio_Interactive-Whole-Flat-Catalogue.html")
CEILING = os.path.join(SRC_DIR, "VV-Interio_False-Ceiling-Catalogue.html")
PDF = os.path.join(SRC_DIR, "VV_Interior_V3_Emergent_Master.pdf")
PREFIX = b"data:image/webp;base64,"
IMG_RE = re.compile(r"^IMG(\d+)(?:#(.*))?$")
ROLE_LABEL = {"finished": "Finished view", "raw": "Raw view", "reference": "Reference view", "url": "Sheet photo",
              "sharp": "Sharp view", "isolated.finished": "Isolated finished", "isolated.raw": "Isolated raw"}
DIM_FIELDS = ("planningSize", "size", "dimensions", "dims")


@lru_cache
def build() -> dict:
    path = source_path(BUILD_NAME)
    if not path:
        logging.getLogger("vv.seed").warning("%s not found in VV_SOURCE_DIR or backend/source_data — build-data seeding skipped", BUILD_NAME)
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_path(path: str, default: str, ext: str) -> str:
    path = os.path.realpath(path or default)
    if not (path.startswith(os.path.realpath(SRC_DIR) + "/") or path.startswith("/tmp/")) or not path.endswith(ext):
        raise AppError(400, f"Choose a {ext} source file inside the studio source folder")
    if not os.path.isfile(path):
        raise AppError(404, "Source file not found")
    return path


_digests = {}


def file_digest(path: str):
    st = os.stat(path)
    k = (path, st.st_size, st.st_mtime_ns)
    if k not in _digests:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8 << 20), b""):
                h.update(chunk)
        _digests[k] = (h.hexdigest(), st.st_size)
    return _digests[k]


def verify_source(path: str) -> dict:
    sha, size = file_digest(path)
    src = build()["source"]
    if sha != src["sha256"] or size != src["bytes"]:
        raise AppError(409, "Source file does not match the manifest", code="manifest_mismatch")
    return {"path": path, "sha256": sha, "bytes": size, "matches_manifest": True}


def resolve(sa: dict, source_path: str):
    o = sa
    for part in source_path.replace("window.", "").split("."):
        o = o[part]
    return o


def walk_refs(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk_refs(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_refs(v, f"{path}[{i}]")
    elif isinstance(o, str):
        m = IMG_RE.match(o)
        if m:
            yield path, int(m.group(1)), m.group(2) or ""


def role_of(path: str) -> str:
    leaf = re.sub(r"\[\d+\]", "", path).split(".")[-1]
    if path.startswith("isolated."):
        return ROLE_LABEL[path]
    if path.startswith("sheet."):
        s = path.split(".", 1)[1]
        return "Laminate view" if s == "laminate" else f"Sheet view {int(s) + 1}" if s.isdigit() else "Sheet view"
    return ROLE_LABEL.get(leaf, leaf.replace("_", " ").capitalize() + " view")


def strip_refs(o):
    if isinstance(o, dict):
        return {k: strip_refs(v) for k, v in o.items()}
    if isinstance(o, list):
        return [strip_refs(v) for v in o]
    if isinstance(o, str) and IMG_RE.match(o):
        return "IMG" + IMG_RE.match(o).group(1)
    return o


@lru_cache
def plan() -> dict:
    """Joins items to IMGn from build data sourceArrays (mirrors of the HTML window.VV_* arrays)."""
    b = build()
    sa = b["sourceArrays"]
    idx = {it["key"]: it for it in b["itemIndex"]}
    fam_names = {f["key"]: f["name"] for f in b["existingFamilies"]}
    items, used, unresolved, shared = [], {}, [], []
    for order, fam in enumerate(b["existingFamilies"]):
        for e in resolve(sa, fam["sourcePath"]):
            sid = str(e.get("id"))
            key = f"{fam['key']}:{sid}"
            refs = list(walk_refs(e))
            raw = dict(e)
            if fam["key"] in sa["VV_SHARP"] and sa["VV_SHARP"][fam["key"]].get(sid):
                refs += [("sharp", n, h) for _, n, h in walk_refs(sa["VV_SHARP"][fam["key"]][sid])]
            if fam["key"] == "beds":
                refs += [("isolated." + p, n, h) for p, n, h in walk_refs(sa["vvIsolatedBeds"].get(sid, {}))]
                for ak in sorted(k for k in sa["ASSETS"] if k.startswith(sid + "-")):
                    refs += [("sheet." + ak[len(sid) + 1:].rsplit(".", 1)[0], n, h) for _, n, h in walk_refs(sa["ASSETS"][ak])]
            if fam["key"] == "benches":
                spec = sa["BENCH_SPEC"].get(sid.rsplit("-", 1)[-1])
                if spec:
                    refs += [(p, n, h) for p, n, h in walk_refs(spec)]
                    raw["spec"] = spec
            meta = idx.get(key)
            if not meta:
                unresolved.append({"item_id": key, "reason": "Source entry has no row in the build itemIndex"})
                continue
            images, seen = [], set()
            leaf = lambda r: re.sub(r"\[\d+\]", "", r[0]).split(".")[-1]
            for p, n, h in sorted(refs, key=lambda r: 0 if leaf(r) == "finished" else 2 if leaf(r) == "raw" else 1):
                if n in seen:
                    continue
                seen.add(n)
                if n in used:
                    shared.append({"imgn": f"IMG{n}", "item_id": key, "also": used[n]})
                used.setdefault(n, key)
                images.append({"imgn": n, "hint": h, "role": role_of(p)})
            dim = next((str(e[f]) for f in DIM_FIELDS if e.get(f)), None)
            if not dim and fam["key"] == "beds" and e.get("base"):
                dim = f"Mattress {' × '.join(str(x) for x in e['base'])} cm (W × L × H, planning only); default {e.get('default')}"
            items.append({"key": key, "family": fam["key"], "family_name": fam_names[fam["key"]], "string_id": sid,
                          "family_order": order, "title": meta["title"], "source_room": meta["sourceRoom"],
                          "form": meta["form"], "finish": meta["finish"], "dimension_text": dim,
                          "raw": strip_refs(raw), "images": images})
    found = {i["key"] for i in items}
    for k in idx:
        if k not in found:
            unresolved.append({"item_id": k, "reason": "itemIndex row has no source entry"})
    return {"items": items, "used": used, "unresolved": unresolved, "shared": shared}


def classify_unjoined(m, n: int) -> dict:
    sa = build()["sourceArrays"]
    media = {int(IMG_RE.match(v).group(1)): k for k, v in sa["vvMediaFiles"].items()}
    off = build()["mediaIndex"][n - 1]["sourceOffset"]
    if n == 1:
        return {"imgn": "IMG1", "kind": "page chrome", "reason": "CSS hero background of the catalogue page, not a catalogue item"}
    if n == 2:
        return {"imgn": "IMG2", "kind": "page chrome", "reason": "Navigation logo of the catalogue page, not a catalogue item"}
    if n in media:
        return {"imgn": f"IMG{n}", "kind": "orphaned", "reason": f"vvMediaFiles.{media[n]} — family-level media equipment image with no item ID in the itemIndex"}
    ctx = m[max(0, off - 8000):off].decode("utf-8", "replace")
    ids = re.findall(r'"id":"([^"]+)"', ctx)
    names = re.findall(r'"name":"([^"]+)"', ctx)
    eid, name = (ids[-1] if ids else None), (names[-1] if names else None)
    return {"imgn": f"IMG{n}", "kind": "orphaned", "item_id": eid,
            "reason": f"HTML entry '{eid}' (“{name}”) is not one of the 1,536 itemIndex rows — join not resolved, image kept private"}


def read_image(m, n: int):
    mi = build()["mediaIndex"][n - 1]
    start = mi["sourceOffset"]
    if m[start:start + len(PREFIX)] != PREFIX:
        raise ValueError("data URI not at manifest offset")
    b64 = m[start + len(PREFIX):start + len(PREFIX) + mi["base64Length"]]
    tail = m[start + len(PREFIX) + mi["base64Length"]:start + len(PREFIX) + mi["base64Length"] + 80]
    hint = tail[1:].split(b'"')[0].decode() if tail[:1] == b"#" else ""
    return base64.b64decode(b64, validate=True), hint


def open_map(path):
    f = open(path, "rb")
    return f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


async def dry_run(path: str) -> dict:
    path = check_path(path, WHOLEFLAT, ".html")
    src = await run_in_threadpool(verify_source, path)
    p = plan()
    b = build()
    f, m = await run_in_threadpool(open_map, path)
    try:
        unjoined = [classify_unjoined(m, n) for n in range(1, len(b["mediaIndex"]) + 1) if n not in p["used"]]
        occurrences = await run_in_threadpool(lambda: len(re.findall(PREFIX, m)))
    finally:
        m.close()
        f.close()
    imported = await family_imported_counts()
    fams = []
    for fam in b["existingFamilies"]:
        its = [i for i in p["items"] if i["family"] == fam["key"]]
        got = imported.get(fam["key"], {})
        fams.append({"key": fam["key"], "name": fam["name"], "source_items": len(its),
                     "source_images": sum(len(i["images"]) for i in its),
                     "imported_items": got.get("items", 0), "imported_images": got.get("images", 0)})
    return {"source": src, "written": False,
            "totals": {"families": len(fams), "items": sum(x["source_items"] for x in fams),
                       "images": occurrences, "joined_images": len(p["used"]), "unjoined_images": len(unjoined),
                       "manifest_images": b["source"]["mediaOccurrences"]},
            "families": fams, "unjoined": unjoined, "unresolved_items": p["unresolved"], "shared_images": p["shared"]}


async def family_imported_counts() -> dict:
    out = {}
    async for r in db.items.aggregate([{"$group": {"_id": "$family", "items": {"$sum": 1}, "images": {"$sum": "$image_count"}}}]):
        out[r["_id"]] = {"items": r["items"], "images": r["images"]}
    return out


async def import_structure() -> dict:
    b = build()
    sa = b["sourceArrays"]
    reg = sa["VV_FAMILY_REGISTRY"]
    aliases = {f["key"]: {f["name"], f["sourcePath"].replace("window.", "")} for f in b["existingFamilies"]}
    for k, r in reg.items():
        if k in aliases:
            aliases[k] |= {r.get("title"), r.get("parent")} - {None}
    for g in b["checklist"]:
        for line in g["lines"]:
            for fk in line["sourceFamilyLinks"]:
                if fk in aliases:
                    aliases[fk].add(line["label"])
    fam_names = {f["key"]: f["name"] for f in b["existingFamilies"]}
    new_fam = 0
    for order, f in enumerate(b["existingFamilies"]):
        r = await db.families.update_one({"key": f["key"]}, {"$setOnInsert": {
            "id": stable_id("family", f["key"]), "key": f["key"], "name": f["name"], "origin": "legacy",
            "source_path": f["sourcePath"], "source_count": f["sourceCount"], "order": order,
            "parent": reg.get(f["key"], {}).get("parent"), "intro": reg.get(f["key"], {}).get("intro"),
            "commissioning_ideas": f.get("commissioningIdeas"), "check": f.get("check"), "created_at": now_iso()},
            "$set": {"aliases": sorted(aliases[f["key"]])}}, upsert=True)
        new_fam += 1 if r.upserted_id else 0
    new_groups = 0
    for gi, g in enumerate(b["checklist"]):
        lines = [{"source_key": ln["sourceKey"], "label": ln["label"], "question": ln["question"],
                  "answer_options": ln["answerOptions"],
                  "family_links": [{"key": k, "name": fam_names.get(k, k)} for k in ln["sourceFamilyLinks"]],
                  "unresolved_links": ln["unresolvedSourceLinks"], "aliases": [ln["label"]]} for ln in g["lines"]]
        r = await db.checklist.update_one({"order": gi}, {"$setOnInsert": {"id": stable_id("checklist", gi), "order": gi,
                                                                          "group": g["group"], "lines": lines}}, upsert=True)
        new_groups += 1 if r.upserted_id else 0
    new_prop = 0
    for pf in b["proposedFamilies"]:
        r = await db.proposed_families.update_one({"code": pf["code"]}, {"$setOnInsert": {
            "id": stable_id("proposed", pf["code"]), "code": pf["code"], "name": pf["name"], "area": pf["area"],
            "theme_briefs": pf.get("themeBriefs"), "state": "Proposed", "page": pf.get("page")}}, upsert=True)
        new_prop += 1 if r.upserted_id else 0
    return {"new_families": new_fam, "checklist_groups": len(b["checklist"]),
            "checklist_questions": sum(len(g["lines"]) for g in b["checklist"]), "new_checklist_groups": new_groups,
            "proposed_families": len(b["proposedFamilies"]), "new_proposed_families": new_prop,
            "aliases": sum(len(v) for v in aliases.values())}


def item_search_text(it: dict, aliases: list) -> str:
    parts = [it.get("title"), it.get("finish"), it.get("form"), *(it.get("rooms") or []), it.get("source_room"),
             it.get("family_name"), *aliases, it.get("key")]
    return fold(" | ".join(str(p) for p in parts if p))


async def store_images(job_id: str, source: str, todo: list, read, progress, done_offset=0, total=None):
    """todo: list of (source_key, n, meta). Returns (new, failed list)."""
    new, failed, done = 0, [], done_offset
    total = total or len(todo)
    for i in range(0, len(todo), 24):
        batch = todo[i:i + 24]

        def work(entry):
            sk, n, meta = entry
            try:
                data, mime, extra = read(n)
                meta = {**meta, **extra}
                return make_asset(source, sk, data, mime, meta), None
            except Exception as e:  # recorded as broken, retried on resume
                return None, {"source_key": sk, "imgn": f"IMG{n}", "reason": f"Could not store image: {str(e)[:120]}"}
        results = await asyncio.gather(*[run_in_threadpool(work, e) for e in batch])
        for doc, err in results:
            if err:
                failed.append(err)
                continue
            r = await db.assets.update_one({"source_key": doc["source_key"]}, {"$setOnInsert": doc}, upsert=True)
            new += 1 if r.upserted_id else 0
        done += len(batch)
        await progress(stage="Storing images", done=done, total=total)
    return new, failed


async def run_commit(job: dict, progress) -> dict:
    path = check_path(job["params"].get("source_path"), WHOLEFLAT, ".html")
    await progress(stage="Verifying source digest", done=0, total=0)
    src = await run_in_threadpool(verify_source, path)
    b = build()
    p = plan()
    structure = await import_structure()
    stored = {d["source_key"] async for d in db.assets.find({"source": "wholeflat", "status": "stored"}, {"source_key": 1})}
    total = len(b["mediaIndex"])
    f, m = await run_in_threadpool(open_map, path)
    try:
        unjoined = {n: classify_unjoined(m, n) for n in range(1, total + 1) if n not in p["used"]}
        todo = [(f"wholeflat:IMG{n}", n, {"imgn": f"IMG{n}", "item_key": p["used"].get(n), "unjoined": unjoined.get(n)})
                for n in range(1, total + 1) if f"wholeflat:IMG{n}" not in stored]

        def read(n):
            data, hint = read_image(m, n)
            return data, "image/webp", {"hint": hint}
        new_images, failed = await store_images(job["id"], "wholeflat", todo, read, progress,
                                                done_offset=total - len(todo), total=total)
        hints = {}
        for n in p["used"]:
            mi = b["mediaIndex"][n - 1]
            e = mi["sourceOffset"] + len(PREFIX) + mi["base64Length"]
            hints[n] = m[e + 1:e + 80].split(b'"')[0].decode() if m[e:e + 1] == b"#" else ""
    finally:
        m.close()
        f.close()
    await progress(stage="Writing items", done=total, total=total)
    assets = {d["meta"]["imgn"]: d async for d in db.assets.find({"source": "wholeflat"}, {"_id": 0, "id": 1, "meta": 1, "variants.card": 1})}
    fam_alias = {d["key"]: d.get("aliases", []) async for d in db.families.find({}, {"key": 1, "aliases": 1})}
    broken = list(failed)
    new_items = 0
    for it in p["items"]:
        imgs = []
        for im in it["images"]:
            a = assets.get(f"IMG{im['imgn']}")
            if hints.get(im["imgn"]) != im["hint"]:
                broken.append({"item_id": it["key"], "imgn": f"IMG{im['imgn']}", "reason": "Fragment hint in HTML differs from build data — join refused"})
                continue
            if not a:
                if not any(x.get("imgn") == f"IMG{im['imgn']}" for x in failed):
                    broken.append({"item_id": it["key"], "imgn": f"IMG{im['imgn']}", "reason": "Image not stored"})
                continue
            imgs.append({"asset_id": a["id"], "imgn": f"IMG{im['imgn']}", "hint": im["hint"], "role": im["role"],
                         "w": a["variants"]["card"]["w"], "h": a["variants"]["card"]["h"]})
        if not imgs:
            broken.append({"item_id": it["key"], "imgn": None, "reason": "Item has no stored image"})
        doc = {"id": stable_id("item", it["key"]), "key": it["key"], "family": it["family"], "family_name": it["family_name"],
               "string_id": it["string_id"], "family_order": it["family_order"], "title": it["title"],
               "source_room": it["source_room"], "rooms": [it["source_room"]] if it["source_room"] else [], "form": it["form"], "finish": it["finish"],
               "dimension_text": it["dimension_text"], "raw_text": json.dumps(it["raw"], ensure_ascii=False),
               "status": "unreviewed", "theme": "unassigned", "audience": "private", "source": "wholeflat",
               "source_label": "Legacy whole-flat catalogue", "created_at": now_iso()}
        r = await db.items.update_one({"family": it["family"], "string_id": it["string_id"]}, {
            "$setOnInsert": doc,
            "$set": {"images": imgs, "image_count": len(imgs), "hero_asset": imgs[0]["asset_id"] if imgs else None,
                     "search_text": item_search_text(doc, fam_alias.get(it["family"], []))}}, upsert=True)
        new_items += 1 if r.upserted_id else 0
    await progress(stage="Reconciling", done=total, total=total)
    imported = await family_imported_counts()
    fams = []
    for fam in b["existingFamilies"]:
        its = [i for i in p["items"] if i["family"] == fam["key"]]
        got = imported.get(fam["key"], {})
        src_img = sum(len(i["images"]) for i in its)
        fams.append({"key": fam["key"], "name": fam["name"], "source_items": len(its), "source_images": src_img,
                     "imported_items": got.get("items", 0), "imported_images": got.get("images", 0),
                     "match": len(its) == got.get("items", 0) and src_img == got.get("images", 0)})
    stored_count = await db.assets.count_documents({"source": "wholeflat", "status": "stored"})
    card_bytes = [d["variants"]["card"]["bytes"] async for d in db.assets.find({"source": "wholeflat"}, {"variants.card.bytes": 1})]
    return {"source": src, "families": fams, "structure": structure,
            "totals": {"source_families": len(fams), "source_items": len(p["items"]), "source_images": total,
                       "imported_items": sum(x["imported_items"] for x in fams),
                       "imported_images_linked": sum(x["imported_images"] for x in fams),
                       "stored_images": stored_count, "derivatives": stored_count * 3,
                       "new_items": new_items, "new_images": new_images,
                       "avg_card_kb": round(sum(card_bytes) / max(1, len(card_bytes)) / 1024, 1)},
            "broken": broken, "orphaned": list(unjoined.values()), "unresolved_items": p["unresolved"],
            "shared_images": p["shared"]}
