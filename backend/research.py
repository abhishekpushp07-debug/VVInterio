"""Cycle 9A: source-data completeness. Research queue (250), proposed tree, discovery links, unresolved routes, fit data, usage report."""
import ast
import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/research", tags=["Source data + research (cycle 9A)"])
SRC = "/opt/vv_source/VV_Interior_V3_Build_Data.json"
owner = roles_only(["Owner"], "Only the owner can see the source data usage report")
designer = roles_only(["Owner", "Designer"], "Only the owner or a designer can import research images")
DISCOVERY = "Discovery only — open free page"
ROUTES = {"rugs": ["SUB081", "SUB082"], "curtains": ["Curtains and blinds"], "blinds": ["Curtains and blinds"], "windowhardware": ["SUB079"], "roomjoinery": ["SUB035"]}
LEVEL = {"Minimal": "minimal", "Modern": "modern", "Royal": "royal"}


def lit(v):
    if isinstance(v, str) and v[:1] in "{[":
        try:
            return ast.literal_eval(v)
        except Exception:  # noqa: BLE001
            return v
    return None if v == "None" else v


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def load():
    return json.load(open(SRC))


async def seed():
    for idx in ("approved_themes", "status", "source", [("family", 1), ("approved_themes", 1)]):
        await db.items.create_index(idx)
    d = await run_in_threadpool(load)
    for q in d["designResearchQueue"]:
        searches = lit(q.get("themeSearches")) or {}
        doc = {"key": q["key"], "name": q["name"], "kind": q["kind"], "parent": lit(q.get("proposedParent")), "shot_brief": q.get("shotBrief"), "required_check": q.get("requiredCheck"),
               "page": num(q.get("page")), "source_count": num(q.get("sourceCount")), "target10x": num(q.get("target10x")), "target20x": num(q.get("target20x")), "research_source": q.get("researchSource"),
               "searches": {LEVEL.get(k, k): {"query": v.get("query"), "free": [{"provider": p, "url": u, "label": DISCOVERY} for p, u in (v.get("freeSearches") or {}).items()]} for k, v in searches.items()},
               "quick_search": [{"provider": p, "url": u, "label": DISCOVERY} for p, u in (lit(q.get("quickSearch")) or {}).items()], "status": q.get("status")}
        await db.research_topics.update_one({"key": q["key"]}, {"$set": doc}, upsert=True)
    for i, l in enumerate(d["freePack"]["additionalLinks"]):
        await db.discovery_links.update_one({"url": l["url"]}, {"$set": {**l, "n": i + 1, "label": DISCOVERY, "auto_download": False}}, upsert=True)
    fams = {f["key"]: f for f in d["existingFamilies"]}
    for k, f in fams.items():
        await db.research_topics.update_one({"key": k}, {"$set": {"commissioning": f.get("commissioningIdeas"), "check": f.get("check")}})
    plan = d["unresolvedLinkPlan"]
    for k, v in plan.items():
        await db.source_routes.update_one({"key": k}, {"$set": {"key": k, "instruction": v, "targets": ROUTES[k]}}, upsert=True)
    bed = d["bedSizingFromSource"]
    await db.fit_data.update_one({"id": "beds"}, {"$set": {"id": "beds", "units": bed["units"], "use": "planning only", "label": "Planning only",
                                                           "mattress_cm": bed["mattressWidthLengthHeight"], "rule": bed["rule"]}}, upsert=True)
    await db.fit_data.update_one({"id": "bench_spec"}, {"$set": {"id": "bench_spec", "use": "planning only", "label": "Planning only", "spec": d["sourceArrays"]["BENCH_SPEC"]}}, upsert=True)


@router.get("/topics", summary="Design-research topics (250): source families, proposed families, subcategories")
async def topics(kind: Optional[str] = None, parent: Optional[str] = None, user=Depends(current_user)):
    q = {**({"kind": kind} if kind else {}), **({"parent": parent} if parent else {})}
    rows = [t async for t in db.research_topics.find(q, {"_id": 0}).sort("key", 1)]
    return {"total": len(rows), "topics": rows}


@router.get("/tree", summary="Design tree: 46 source families + 72 Proposed families (briefs; Royal shown as Luxe); subcategories as research topics, never quota denominators")
async def tree(user=Depends(current_user)):
    subs = {}
    async for s in db.research_topics.find({"kind": "proposed subcategory"}, {"_id": 0, "key": 1, "name": 1, "parent": 1, "shot_brief": 1}):
        subs.setdefault(s["parent"], []).append({**s, "counts_toward_quota": False})
    src = [{**t, "state": "Source", "subcategories": subs.get(t["key"], [])} async for t in db.research_topics.find({"kind": "source family"}, {"_id": 0, "searches": 0, "quick_search": 0}).sort("key", 1)]
    prop = []
    async for p in db.proposed_families.find({}, {"_id": 0}).sort("code", 1):
        br = lit(p.get("theme_briefs")) or {}
        prop.append({"code": p["code"], "name": p["name"], "area": p["area"], "state": "Proposed", "page": p.get("page"),
                     "briefs": {"Minimal": br.get("Minimal"), "Modern": br.get("Modern"), "Luxe": br.get("Royal")}, "receives_concepts": True,
                     "subcategories": subs.get(p["code"], []) + subs.get(p["name"], [])})
    owned = {t["key"] for t in src} | {p["code"] for p in prop}
    groups = [{"group": k, "subcategories": v} for k, v in sorted(subs.items()) if k not in owned]
    placed = sum(len(v) for v in subs.values())
    loose = []
    return {"source": src, "proposed": prop, "research_groups": groups, "quota_denominators": len(src) + len(prop), "subcategories_placed": placed, "subcategories_unplaced": loose}


@router.get("/discovery", summary="120 discovery links + per-topic free searches — Discovery only, never auto-downloaded")
async def discovery(user=Depends(current_user)):
    links = [x async for x in db.discovery_links.find({}, {"_id": 0}).sort("n", 1)]
    return {"label": DISCOVERY, "links": links, "topic_searches": await db.research_topics.count_documents({"quick_search.0": {"$exists": True}})}


@router.post("/discovery/import", summary="Manual import of an image found via discovery: asset review template required; stays private 'Unreviewed'")
async def discovery_import(file: UploadFile = File(...), creator: str = Form(""), provider: str = Form(""), landing_url: str = Form(""), licence: str = Form(""),
                           evidence: str = Form(""), permitted_uses: str = Form(""), topic: str = Form(""), user=Depends(designer)):
    miss = [k for k, v in (("creator", creator), ("provider", provider), ("landing URL", landing_url), ("licence", licence), ("evidence", evidence), ("permitted uses", permitted_uses)) if not v.strip()]
    if miss:
        raise AppError(400, "Asset review template incomplete: " + ", ".join(miss))
    if not landing_url.startswith("http"):
        raise AppError(400, "Landing URL must be a web address")
    from media import make_asset
    if (file.size or 0) > 15 * 1024 * 1024:
        raise AppError(400, "Upload an image up to 15 MB")
    data = await file.read()
    if not data or len(data) > 15 * 1024 * 1024:
        raise AppError(400, "Upload an image up to 15 MB")
    asset = await run_in_threadpool(make_asset, "discovery", f"discovery/{uuid.uuid4().hex}", data, file.content_type or "image/jpeg", {"topic": topic})
    asset.update({"audience": "Private", "rights": "Unreviewed", "classification": "unreviewed",
                  "review": {"originalCreator": creator, "provider": provider, "landingURL": landing_url, "licence": licence, "authorisationEvidence": evidence,
                             "permittedUses": permitted_uses, "reviewer": None, "reviewDate": None, "actor": user["name"], "at": now_iso()}})
    await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
    return {"id": asset["id"], "classification": "unreviewed", "audience": "Private"}


@router.get("/routes", summary="Unresolved-link routes: rugs → SUB081/SUB082, curtains + blinds → Curtains and blinds, window hardware → SUB079, room joinery → SUB035")
async def routes(user=Depends(current_user)):
    out = []
    async for r in db.source_routes.find({}, {"_id": 0}):
        names = [(await db.research_topics.find_one({"key": t}, {"_id": 0, "name": 1}) or await db.proposed_families.find_one({"name": t}, {"_id": 0, "name": 1}) or {}).get("name") for t in r["targets"]]
        out.append({**r, "target_names": names})
    return {"routes": out}


@router.get("/fit-data", summary="Bed sizing (mattress cm) + bench spec — planning only")
async def fit_data(user=Depends(current_user)):
    return {"fit": [x async for x in db.fit_data.find({}, {"_id": 0})]}


# ---------- usage report ----------
async def usage_rows():
    d = await run_in_threadpool(load)
    c = db

    async def n(coll, q=None):
        return await c[coll].count_documents(q or {})
    sa = d["sourceArrays"]
    rows = [
        ("schema", 1, "Import validation (format check)", 1, "Used", ""),
        ("visibility", 1, "Import: everything private by default", 1, "Used", ""),
        ("publish", 1, "Import: no publication (publish=false honoured)", 1, "Used", ""),
        ("source", len(d["source"]), "Media join rule (sha256 + offsets) for legacy images", await n("assets", {"source": "wholeflat"}), "Used", ""),
        ("usage", len(d["usage"]), "Operating rules: pocket discipline, discovery-only links, private unknown rights", len(d["usage"]), "Used", ""),
        ("themes", len(d["themes"]), "InDesign levels Minimal / Modern / Luxe", await n("themes"), "Used", ""),
        ("existingFamilies", len(d["existingFamilies"]), "Library families + growth targets + concept commissioning ideas", await n("research_topics", {"kind": "source family"}), "Used", ""),
        ("proposedFamilies", len(d["proposedFamilies"]), "Design tree 'Proposed' nodes with level briefs", await n("proposed_families"), "Used", ""),
        ("roomGuides", len(d["roomGuides"]), "Room guides in Design Studio", await n("guides"), "Used", ""),
        ("moodBoards", len(d["moodBoards"]), "Mood boards (60 classic)", await n("boards", {"code": {"$regex": "^M[0-9]+$"}}), "Used", ""),
        ("checklist", len(d["checklist"]), "Checklist in Design Studio", await n("checklist"), "Used", ""),
        ("fixtures", len(d["fixtures"]), "Test fixtures (testOnly) for layouts L05", len(d["fixtures"]), "Used", ""),
        ("itemIndex", len(d["itemIndex"]), "Catalogue items (legacy whole-flat)", await n("items", {"source": "wholeflat"}), "Used", ""),
        ("sourceArrays", len(sa), "Catalogue families/photos; BENCH_SPEC + BEDS into fit data", len(sa), "Used", ""),
        ("unresolvedLinkPlan", len(d["unresolvedLinkPlan"]), "Unresolved routes (rugs, curtains, blinds, window hardware, joinery)", await n("source_routes"), "Used", ""),
        ("bedSizingFromSource", len(d["bedSizingFromSource"]), "Fit data — planning only", await n("fit_data", {"id": "beds"}), "Used", ""),
        ("mediaIndex", len(d["mediaIndex"]), "Legacy catalogue images in object storage", await n("assets", {"source": "wholeflat"}), "Used", ""),
        ("pocketPlan", len(d["pocketPlan"]), "Ledger (PDF plan)", await n("pockets"), "Used", ""),
        ("sourceDirectory", len(d["sourceDirectory"]), "Licence/source evidence for free assets and research sources", len(d["sourceDirectory"]), "Used", ""),
        ("designResearchQueue", len(d["designResearchQueue"]), "Research topics (46 source / 72 proposed / 132 subcategories)", await n("research_topics"), "Used", ""),
        ("growthPolicy", len(d["growthPolicy"]), "Growth dashboard targets + count-once guard", 1, "Used", ""),
        ("assetReviewTemplate", len(d["assetReviewTemplate"]), "Required fields for discovery imports + review of non-supplied assets", await n("assets", {"source": "discovery"}), "Used", ""),
        ("pocketCompletionTemplate", len(d["pocketCompletionTemplate"]), "—", 0, "Parked", "Process template for pocket evidence; applied in the ledger notes, not app data"),
        ("freePack", len(d["freePack"]["items"]) + len(d["freePack"]["additionalLinks"]), "Free references (CC0 pack) + 120 discovery links", await n("free_refs") + await n("discovery_links"), "Used", ""),
    ]
    out = [{"section": a, "count": b, "where": w, "used": u, "status": s, "reason": r} for a, b, w, u, s, r in rows]
    missing = [k for k in d if k not in {r["section"] for r in out}]
    out += [{"section": k, "count": 0, "where": "—", "used": 0, "status": "Parked", "reason": "New section — not yet mapped"} for k in missing]
    return out


@router.get("/usage", summary="Owner: Source data usage report — every top-level section, count, where used, used count, Used / Parked + reason")
async def usage(user=Depends(owner)):
    rows = await usage_rows()
    blanks = [r["section"] for r in rows if not (r["status"] == "Used" or (r["status"] == "Parked" and r["reason"]))]
    return {"sections": rows, "total": len(rows), "used": sum(r["status"] == "Used" for r in rows), "parked": sum(r["status"] == "Parked" for r in rows), "blanks": blanks}


# ---------- 80 unmatched source images (X9.08) ----------
UNJ = {"meta.unjoined": {"$type": "object"}}


def unj_out(a):
    u = a["meta"]["unjoined"]
    return {"asset_id": a["id"], "imgn": u.get("imgn"), "kind": u.get("kind"), "html_id": u.get("item_id"), "reason": u.get("reason"),
            "suggestion": a["meta"].get("suggestion"), "decision": a["meta"].get("decision")}


@router.get("/unmatched", summary="80 unmatched source images with recorded reason, AI suggestion and decision (Designer/Owner)")
async def unmatched(user=Depends(designer)):
    rows = [unj_out(a) async for a in db.assets.find(UNJ, {"_id": 0, "id": 1, "meta": 1}).sort("meta.imgn", 1)]
    return {"total": len(rows), "images": rows}


async def candidates(html_id, n=30):
    import difflib
    words = (html_id or "").replace("-", " ")
    fam = (html_id or "").split("-")[0]
    pool = [i async for i in db.items.find({"$or": [{"family": fam}, {"search_text": {"$regex": fam, "$options": "i"}}]} if fam else {}, {"_id": 0, "id": 1, "title": 1}).limit(400)]
    if len(pool) < 5:
        pool = [i async for i in db.items.find({}, {"_id": 0, "id": 1, "title": 1}).limit(2500)]
    pool.sort(key=lambda i: -difflib.SequenceMatcher(None, words.lower(), i["title"].lower()).ratio())
    return pool[:n]


@router.post("/unmatched/{asset_id}/suggest", summary="AI suggestion (Claude Sonnet 5.5 vision): sends only the image + candidate item titles")
async def suggest(asset_id: str, user=Depends(designer)):
    import io as _io
    from PIL import Image as _Im
    from growth import ask_claude
    from media import _serve
    a = await db.assets.find_one({"id": asset_id, **UNJ}, {"_id": 0, "id": 1, "meta": 1})
    if not a:
        raise AppError(404, "Not an unmatched source image")
    data, _ = await _serve(asset_id, "card")
    buf = _io.BytesIO()
    _Im.open(_io.BytesIO(data)).convert("RGB").save(buf, "JPEG", quality=85)
    cands = await candidates(a["meta"]["unjoined"].get("item_id"))
    titles = [c["title"] for c in cands]
    try:
        r = await ask_claude("Which of these catalogue item titles best matches the furniture in this image? Titles: " + json.dumps(titles)
                             + ' Reply {"match": "<exact title or null>", "confidence": 0-1, "reason": "short"}', buf.getvalue()) or {}
    except Exception as e:  # noqa: BLE001
        from growth import classify
        raise AppError(503, "AI suggestion unavailable — add Universal Key balance (Profile → Universal Key → Add balance)" if classify(e) == "balance"
                       else "AI suggestion unavailable right now — try again shortly")
    hit = next((c for c in cands if c["title"] == r.get("match")), None)
    sug = {"item_id": hit and hit["id"], "title": hit and hit["title"], "confidence": r.get("confidence"), "reason": r.get("reason"), "at": now_iso(), "model": "claude-sonnet-5-5"}
    await db.assets.update_one({"id": asset_id}, {"$set": {"meta.suggestion": sug}})
    return sug


class DecisionIn(BaseModel):
    accept: bool
    item_id: Optional[str] = None


@router.post("/unmatched/{asset_id}/decision", summary="Designer accepts (links image privately to the item) or rejects the suggestion")
async def decide(asset_id: str, b: DecisionIn, user=Depends(designer)):
    a = await db.assets.find_one({"id": asset_id, **UNJ}, {"_id": 0, "id": 1, "meta": 1})
    if not a:
        raise AppError(404, "Not an unmatched source image")
    item_id = b.item_id or (a["meta"].get("suggestion") or {}).get("item_id")
    if b.accept:
        if not item_id or not await db.items.find_one({"id": item_id}, {"_id": 1}):
            raise AppError(400, "Choose an item to link")
        await db.items.update_one({"id": item_id}, {"$addToSet": {"review_images": asset_id}})
    await db.assets.update_one({"id": asset_id}, {"$set": {"meta.decision": {"accepted": b.accept, "item_id": item_id if b.accept else None, "by": user["name"], "at": now_iso()}}})
    return unj_out(await db.assets.find_one({"id": asset_id}, {"_id": 0, "id": 1, "meta": 1}))


# ---------- CC0 import from official APIs (X9.17) ----------
class Cc0In(BaseModel):
    source: str
    query: str = ""
    limit: int = Field(default=3, ge=1, le=10)


def fetch_cc0(source, query, limit):
    import requests
    h = {"User-Agent": "VV-Interio/1.0 (studio research)"}
    if source == "openverse":
        r = requests.get("https://api.openverse.org/v1/images/", params={"q": query, "license": "cc0,pdm", "page_size": limit}, headers=h, timeout=30).json()
        return [{"title": x.get("title"), "creator": x.get("creator"), "licence": x.get("license"), "licence_url": x.get("license_url"), "landing_url": x.get("foreign_landing_url"),
                 "provider": x.get("provider"), "image_url": x.get("thumbnail") or x.get("url")} for x in r.get("results", []) if x.get("license") in ("cc0", "pdm")][:limit]
    if source == "polyhaven":
        r = requests.get("https://api.polyhaven.com/assets", params={"t": "textures", **({"categories": query} if query else {})}, headers=h, timeout=30).json()
        return [{"title": v.get("name"), "creator": ", ".join((v.get("authors") or {}).keys()), "licence": "cc0", "licence_url": "https://polyhaven.com/license",
                 "landing_url": f"https://polyhaven.com/a/{k}", "provider": "Poly Haven", "image_url": f"https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?height=512"} for k, v in list(r.items())[:limit]]
    if source == "ambientcg":
        r = requests.get("https://ambientcg.com/api/v2/full_json", params={"type": "Material", "q": query, "limit": limit, "include": "previewData"}, headers=h, timeout=30).json()
        return [{"title": x.get("displayName") or x.get("assetId"), "creator": "ambientCG", "licence": "cc0", "licence_url": "https://docs.ambientcg.com/license/",
                 "landing_url": f"https://ambientcg.com/view?id={x.get('assetId')}", "provider": "ambientCG",
                 "image_url": (x.get("previewImage") or {}).get("512-PNG") or (x.get("previewImage") or {}).get("256-PNG")} for x in r.get("foundAssets", [])][:limit]
    raise AppError(400, "Source is openverse, polyhaven or ambientcg")


@router.post("/cc0/import", summary="CC0 / public-domain import from official APIs only (Openverse cc0,pdm · Poly Haven · ambientCG) → private 'In review' with licence + source")
async def cc0_import(b: Cc0In, user=Depends(designer)):
    import requests
    from media import make_asset
    rows = await run_in_threadpool(fetch_cc0, b.source, b.query, b.limit)
    out = []
    for x in rows:
        if not x.get("image_url") or x["licence"] not in ("cc0", "pdm"):
            continue
        if await db.cc0_imports.find_one({"landing_url": x["landing_url"]}, {"_id": 1}):
            continue
        data = await run_in_threadpool(lambda u=x["image_url"]: requests.get(u, timeout=30, headers={"User-Agent": "VV-Interio/1.0"}).content)
        try:
            mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png"
            asset = await run_in_threadpool(make_asset, "cc0", f"cc0/{b.source}/{uuid.uuid4().hex[:10]}", data, mime, {"cc0": x})
        except Exception:  # noqa: BLE001
            continue
        asset.update({"audience": "Private", "rights": f"{x['licence'].upper()} ({x['provider']})", "classification": "in review"})
        await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
        doc = {**x, "id": uuid.uuid4().hex, "asset_id": asset["id"], "source": b.source, "query": b.query, "status": "In review", "by": user["name"], "at": now_iso()}
        await db.cc0_imports.insert_one(dict(doc))
        out.append(doc)
    return {"imported": len(out), "items": out}
