"""Append the picture-first plan (ID1–ID6, MB1–MB6 = 300 pockets, plan 'pictures') to the v4 ledger as Pending; names parsed from memory/product/plan_pictures.md. Idempotent; VERIFIED holds tested pockets."""
import os
import re
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PLAN = "/app/memory/product/plan_pictures.md"
T = "tests/test_vv_id1_pictures.py"
VERIFIED = {
    "ID1.01": f"pictures collection: room class + confidence, angle (wide/detail/evening, designer H = hero), style + style tags, level fit, 5-colour palette, materials, source, licence, credit, landing URL, focal point, size class, status Candidate/Pre-approved/Approved/Rejected; {T} decisions + rights audit",
    "ID1.02": "pictures_taxonomy: 19 picture classes mapped from all 20 area types incl. kitchen straight/L/U/parallel/island, TV wall, wardrobe wall, ceiling, pooja, foyer, balcony, utility, kids, study, bath; test_req645_646",
    "ID1.03": "Unsplash official API: hotlink only (images.unsplash.com, never stored — audit 0 stored), 'Photo by <name> on Unsplash' with utm links, download_location ping on approval (claimed atomically, budgeted), hourly budget with reserve from X-Ratelimit headers; viewer screenshot id1_viewer_unsplash_credit",
    "ID1.04": "Pixabay official API: stored private copy in object storage (largeImageURL — the API's max 1280 px; gate uses the source's original size), 'Image by <user> from Pixabay' + licence link; per-minute budget",
    "ID1.05": "Openverse (cc0,pdm,by,by-sa; size=large photographs; anonymous page_size 20) + Wikimedia Commons API (licence parsed from extmetadata; NC/ND/GFDL refused) stored with credit + licence link; Pexels dormant without PEXELS_API_KEY; Poly Haven / ambientCG CC0 textures stay on the X9.17 importer. Deviation: museum open-access art deferred to MB2 (board art). test_jrn432_licence_rules",
    "ID1.06": "Pinterest pins/boards shown only through the official pinit.js embed (embedPin / embedBoard) in the staff vault; never stored, never imported (403), absent from PDF/public; screenshot id1_vault_pinterest. Deviation: Owner's own boards via the Pinterest connector need the Owner to connect the account — not done in ID1",
    "ID1.07": "search_plan(): 1,050 deterministic style × room queries (30 styles × 19 classes, curated keyword lists in code, no AI), rooms interleaved; short form for Openverse/Wikimedia",
    "ID1.08": "pictures_clip: OpenCLIP ViT-B-32 laion2b_s34b_b79k on CPU, weights in /root/.cache/vv_models (outside /app); preview-only optional module (requirements-preview-curation.txt); production never imports torch — batch API answers 409 there",
    "ID1.09": "Zero-shot room classifier with confidence + top-3 + not-a-home share; reclassify from stored embeddings. Q-433 human review of contact sheets (db.picture_reviews): sample 1 (100 at conf ≥ 0.8) 8 wrong, prompts v2; sample 2 (100 new) 7 wrong → the classifier alone is 92–93% right, so automatic pre-approval stays OFF; all 196 approved pictures were reviewed by a person and corrected (0 wrong among approved)",
    "ID1.10": "Style match = 0.75 CLIP style probability + 0.25 palette distance to the style palette (15 InDesign palettes + 15 new); query style kept when in the top 3",
    "ID1.11": "Quality gate with recorded reasons: <1600 px long side, extreme aspect, blur (Laplacian), watermark/text (OpenCV stroke heuristic + CLIP), people as main subject, not a home interior, licence not allowed, duplicate; people/text check corrected after a contact-sheet review (181 earlier rejections re-gated, old records kept as Superseded)",
    "ID1.12": "Near-duplicate guard: 64-bit DCT pHash (Hamming ≤ 6) + CLIP cosine ≥ 0.95 against every kept picture; rejection records dup_of and the API returns the kept original; Q-435 audit 0 approved pairs",
    "ID1.13": "Indian-apartment fit (CLIP prompt pair) stored as a soft ranking signal; queue sort 'Indian fit'",
    "ID1.14": "5-colour k-means palette with nearest named colours (29 names) and shares; test_req649_652",
    "ID1.15": "Spectral-residual saliency focal point (0..1) stored; cards crop with object-position at the focal point",
    "ID1.16": "Stored copies get thumb/card/large WebP variants + the original (print) via make_asset; only downscaling; viewer shows native size (2000 px Unsplash hotlink, natural width checked)",
    "ID1.17": "Rights on every picture (licence code/label/url + credit) and on every stored asset (Private, rights label); shared Credit component (Unsplash / Pixabay / CC / VV own); Q-434 audit test: 0 without licence/credit, 0 NC/ND, 0 stored Unsplash files",
    "ID1.18": "VV project photo / render bulk upload (≤30, room, design, society, flat, consent rules; ranked first, Approved, Private 'Own photo'); private vault: any link saved as reference only (Google imgres parsed), 'Verify licence & import' only with licence code + licence link + source page + creator + evidence note + checkbox; NC/unknown refused; tests jrn436/437 + real CC import",
    "ID1.19": "AI render lane stub: Owner switch (default Off) + budget cap ₹ + images/month; render endpoint 423 when Off, 409 stub when On — zero AI calls (ai_calls unchanged)",
    "ID1.20": "Curation queue /studio/pictures: big grid, keyboard A/R/C/S/H/Space/⇧A/⇧R/Enter/U/arrows, bulk bar, filters by status/room/style/source + sorts, Consultant denied (403 + no-access panel); timed run 30 approvals in 3.3 s (Q-437); screenshot id1_curation_queue",
    "ID1.21": "Studio pre-approval (Owner-only, default OFF): thresholds + stricter classes (TV wall, ceiling, utility, study ≥ 0.95), sampled 'Pre-approved — designer may reject', apply per batch; positive + negative tests",
    "ID1.22": "Coverage dashboard /studio/pictures/coverage: room class × style approved / candidates / needed (target per cell), totals, reject reasons, provider usage vs limits (window, remaining, pings), batch runner, uploads, Owner settings; screenshot id1_coverage_dashboard",
    "ID1.23": "pictures_pack.py: approved picture metadata + stored-asset records → seed_data/pictures_pack.json.gz; boot step inserts by id only; import-twice test on a populated DB copy: added once, 0 changed / deleted (Q-438)",
    "ID1.25": "Serial regression (-n 0, paid real_retry deselected): 461 passed, 3 skipped; 4 known Universal-Key / AI-limit failures (2 Live Helper, phase7 classify, 9a x908). 4 source-file tests + test_pricing failed only because a container restart wiped /opt/vv_source; it was restored from the Owner's uploads and the 12 tests pass. tests/test_vv_id1_pictures.py 15 pass; /api/openapi.json 200; frozen-PDF SHA suites pass; testing agent iteration_34 all flows pass (fixes applied)",
    "ID1.24": "Media LRU + private 24 h cache headers reused; cards lazy + async decode; queue preloads the next 3 large pictures; Unsplash served from its CDN",
}
text = open(PLAN, encoding="utf-8").read()
rows = []
for m in re.finditer(r"^### ((?:ID|MB)\d) — (.+?)\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S):
    code, title, body = m.group(1), m.group(2).strip(), m.group(3)
    line = next((ln for ln in body.splitlines() if re.match(r"^01 ", ln.strip())), "")
    parts = re.split(r"\s·\s(?=\d{2} )", line.strip())
    names = {int(p[:2]): p[3:].strip() for p in parts if re.match(r"^\d{2} ", p)}
    for n in range(1, 26):
        rows.append((f"{code}.{n:02d}", code, title, names.get(n, f"{title} — pocket {n:02d}")))
now = datetime.now(timezone.utc).isoformat()
ORDER = ["ID1", "MB1", "ID2", "ID3", "MB2", "MB3", "MB4", "ID4", "MB5", "ID5", "MB6", "ID6"]  # plan_pictures.md §4 execution order
base = max(x.get("phase_number") or 0 for x in d.pockets_v4.find({"plan": {"$ne": "pictures"}}, {"phase_number": 1}))
for pid, code, title, name in rows:
    d.pockets_v4.update_one({"id": pid}, {"$setOnInsert": {"id": pid, "area": "PICTURE-FIRST PLAN", "plan": "pictures", "phase_code": code, "phase_name": title,
                                                           "phase": title.upper(), "pdf_ref": "", "title": name[:300]}}, upsert=True)
    d.pockets_v4.update_one({"id": pid}, {"$set": {"phase_number": base + 1 + ORDER.index(code)}})
    v = VERIFIED.get(pid)
    d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified" if v else "Pending", "pass": "PASS" if v else "", "note": v or "Pending (picture-first plan)", "updated_at": now, "updated_by": "E1 ID1"}})
print(len(rows), {s: d.pockets_v4.count_documents({"plan": "pictures", "status": s}) for s in ("Verified", "Pending")}, d.pockets_v4.count_documents({}), d.pockets_v4.count_documents({"status": "Verified"}))
missing = [r[0] for r in rows if "— pocket" in r[3]]
print("unnamed:", len(missing), missing[:6])
