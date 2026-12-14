"""Mark MB1 (poster engine) pockets Verified with evidence. Idempotent. Run after tests/test_vv_mb1_posters.py passes."""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
T = "tests/test_vv_mb1_posters.py"
V = {
    "MB1.01": "Board v2 = `poster` sub-document on editorial boards (template, title, subtitle, palette, mood words, slot overrides, version, updated_by) + `poster_renders` versions (credits, used refs, QA, timings, content hash); assignment/TV/PDF untouched; PUT validation tests",
    "MB1.02": "posters_render.py: Playwright + system Chromium (preview only, memory-checked, one at a time) → 2160×2700 JPEG + one-page A4 PDF (fitz: 1 page, 595×842 pt); production without Chromium answers 409 'Rendering runs in the studio workspace' (unit test + UI note)",
    "MB1.03": "Bundled OFL fonts in backend/fonts: Cormorant Garamond (VF + italic), Manrope VF, Pinyon Script (+ OFL text); served by /api/posters/static/fonts for the live preview",
    "MB1.04": "Arch Grid — sample /app/test_reports/mb1_poster_arch_grid.jpg reviewed at full size",
    "MB1.05": "Scrapbook Script — sample mb1_poster_scrapbook.jpg reviewed; fixed title/accent overlap and photo overlap",
    "MB1.06": "Editorial Sheet — sample mb1_poster_editorial.jpg reviewed; fixed bath-picture hero (hero = VV imagery only), dynamic room panel title, label wrap, overlay contrast",
    "MB1.07": "Concrete Pinboard — sample mb1_poster_concrete.jpg reviewed; labels moved inside as tags, chip labels aligned",
    "MB1.08": "Product Pinboard — sample mb1_poster_product.jpg reviewed; material strip kept inside the margin",
    "MB1.09": "Washi Paper — sample mb1_poster_washi.jpg reviewed; palette dots clear of tape",
    "MB1.10": "Flat-lay — sample mb1_poster_flatlay.jpg reviewed; flat-lay slot sized so the source never upscales; tile tags",
    "MB1.11": "Material Stack — sample mb1_poster_stack.jpg reviewed; layers inside the canvas, labels readable",
    "MB1.12": "CC0 ambientCG grounds (concrete, paper, linen, plaster, grey plaster) bundled in poster_assets/textures with LICENSE; credit 'Textures: ambientCG (CC0)'",
    "MB1.13": "Vector binder clip + pin SVG, washi tape (clip-path), arches, white borders, polaroids, shadows in CSS",
    "MB1.14": "Palette from the board roles with names; unnamed swatches get the nearest of 29 colour names (ID1 k-means names); Owner/Designer can override via PUT (hex validated)",
    "MB1.15": "Focal-point crop per slot (ID1 focal or saliency), exact LANCZOS downscale to slot × 2; refuses to upscale; assignment test over the 8 boards",
    "MB1.16": "Auto-fit text (shrink to a minimum) in the page; anything still overflowing fails QA (test: 60-char title → Render QA failed, nothing published)",
    "MB1.17": "Credit line: unique credits of every used picture (VV AI concept imagery labelled, Pixabay / CC credits verbatim) + textures",
    "MB1.18": "VV INTERIO mark + MB-<code> number on every poster and on the A4 sheet",
    "MB1.19": "PUT → version+1 → re-render; previous versions + assets kept; studio versions list with viewer + PDF",
    "MB1.20": "poster_jobs queue + single worker (spawned on demand, memory check, boot step requeues interrupted jobs)",
    "MB1.21": "QA blocks publishing: empty slot, broken image, text overflow; low-res prevented at assignment ('Needs images' with required px) — render API 409",
    "MB1.22": "Live template preview (/api/posters/boards/{code}/preview, root-relative so cookies/fonts work; Unsplash hotlinked with credit only here); Studio /studio/posters Owner/Designer only; screenshot mb1_studio_template_preview.jpeg; testing agent iteration_35",
    "MB1.23": "Poster assets: thumb/card/large WebP + original JPEG (Private, 'VV Interio poster') + PDF object; additive content pack v2 carries poster_renders + assets (insert by id; no Unsplash in files)",
}
now = datetime.now(timezone.utc).isoformat()
for pid, note in V.items():
    d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified", "pass": "PASS", "note": note, "updated_at": now, "updated_by": "E1 MB1"}})
reg = os.environ.get("MB1_REGRESSION")
if reg:
    d.pockets_v4.update_one({"id": "MB1.24"}, {"$set": {"status": "Verified", "pass": "PASS", "note": reg, "updated_at": now, "updated_by": "E1 MB1"}})
    d.pockets_v4.update_one({"id": "MB1.25"}, {"$set": {"status": "Verified", "pass": "PASS", "note": "MB1 ledger marked from evidence (tests/mark_ledger_mb1.py)", "updated_at": now, "updated_by": "E1 MB1"}})
print({s: d.pockets_v4.count_documents({"phase_code": "MB1", "status": s}) for s in ("Verified", "Pending")}, d.pockets_v4.count_documents({}), d.pockets_v4.count_documents({"status": "Verified"}))
