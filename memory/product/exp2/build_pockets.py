"""Builds /app/memory/product/exp2/pockets.json — the 250-pocket register with integrator evidence (E1) and TBV (to be verified
by the independent tester). Tester results in pockets_tester.json override TBV. Run again after testing to reconcile totals."""
import json
import os

P = json.load(open("/tmp/pockets.json")) if os.path.exists("/tmp/pockets.json") else json.load(open("/app/memory/product/exp2/register_source.json"))
json.dump(P, open("/app/memory/product/exp2/register_source.json", "w"), indent=0)
BUILD = "EXP2 working tree on git d5656c3+ (see reply 002 §1), yarn build Compiled successfully, main.js 457,233 B"
DEV = "Playwright Chromium (headless) desktop 1280-1440px; emulation only"
E = {
 "001": "Workspace /app (Emergent preview pod), git branch main, checkpoints 0aec9a1 (pre-EXP1) · d9d187c (EXP1) · 95b7189 (EXP1 polish) · 4c175c0 (EXP2)",
 "002": "git status after EXP2 commits: only build output / test reports untracked; nothing in preview is outside the saved revision",
 "003": "Pre-integration tree = commit 0aec9a1 (contains completed CUS1/CUS2); customer changes are in that commit and earlier",
 "004": "Last reversible point before Marine = 0aec9a1 'Checkpoint before EXP1'",
 "005": "patch.zip SHA-256 d3ffbf7e9416e6fabfc44617ad02521f32475b9d27f093306db9fdd46bfb736f = brief reference",
 "006": "diff -rq ZIP vs app: public/experience identical; 11 src files differ, all integrator edits (resolver, pending states) listed in reply 002",
 "007": "Viewer code only in frontend/src/experience and frontend/public/experience",
 "008": "Shared: App.js (lazy route), site/ExperienceGate.jsx (gate), SiteShell.jsx + i18n.js (menu), WebsiteAdmin.jsx (Owner setting), backend public_site.py (setting/config)",
 "009": "git diff 0aec9a1..HEAD package.json yarn.lock requirements.txt = 0 lines",
 "010": "App.js reuses the host BrowserRouter and its Suspense boundary",
 "011": "<Route path='/experience/*'> registered before the SiteShell routes (sibling)",
 "012": "Browser: 90 deep links open the viewer, none land in staff app",
 "013": "Off: /experience, /experience/marine, /experience/marine/rooms/kitchen?light=night show the public 404 inside SiteShell",
 "014": "Stored setting is preview-scoped: public config honours it only when the request host ends with EXPERIENCE_PREVIEW_HOST_SUFFIX; other hosts get off",
 "015": "Backend rejects ON/Marine/''/x (400); gate normalises anything but marine/all to off; viewer default availability is now 'off'",
 "016": "Gate renders an empty busy box until config resolves; viewer module is lazy-imported only after Marine/All",
 "017": "Sitemap never lists /experience (pytest test_sitemap_never_lists_experience); robots.txt unchanged; live host returns mode off",
 "019": "Marine: header link 'Experience Centre' → /experience/marine (browser)",
 "021": "Off → Marine → Off → Marine: menu link 0/1/0/1, routes 404/viewer/404/viewer (browser)",
 "022": "Live-host simulation (Host: vvinterio.com, *.emergent.host, look-alike host) returns {mode: off, media_base: ''} while preview is 'all' (pytest)",
 "024": "Homepage + /homes: 6 scripts loaded, 0 contain viewer code; no /experience assets fetched",
 "025": "Commits d9d187c, 95b7189, 4c175c0 + file list in reply 002",
 "026": "Studio → Website → Experience Centre → 'Media library address' (site_content.settings.experience_media_base)",
 "027": "Preview runs with empty base; app starts, overview usable",
 "028": "paths.js media(stableKey|original selector) = mediaBase + '/marine/' + CURRENT listed file; old mount removed; no viewer code builds filenames",
 "029": "No code reads manifest.readPath; manifest not bundled",
 "030": "Base is a library root; '/marine/' added once in media()",
 "031": "'https://cdn.example.com/x///' saved as 'https://cdn.example.com/x' (pytest)",
 "032": "'https://media.invalid/v1' kept; resolves …/v1/marine/d0.jpg",
 "033": "Base read at runtime from /api/public/site; no rebuild needed",
 "035": "Official v2 (rev 2): 41 assetIds → 61 stableVariantIds → 61 exact filenames; viewer index media.json built from it (61 keys)",
 "036": "Official manifest.json validates against manifest.schema.json (jsonschema); schemaVersion 2, revision 2, 61 files, 184,382,924 B, roles 41/11/9, 26 cues, 8 rooms",
 "037": "rooms.json: 8 slugs; film timeline: 8 rooms × (room, storage, ceiling) + film + part=plan = 26 paths",
 "038": "Thumbs, fonts, plan SVGs are local /experience/* files, served with image/* types before the SPA fallback",
 "039": "0 requests to /api/experience* across 90 routes",
 "040": "In-memory rehearsal on the official v2: 41 new, replay 0, one replacement 1 change, guest-night chain 1 change per revision, omitted asset → review list, nothing deleted",
 "041": "v1/provisional v2 contain only public file metadata: no assignments, families, prices or credentials",
 "042": "No storage calls in experience code; no media copied to Emergent storage; public/experience = 256 KB thumbs/SVG only",
 "051": "Hero uses local thumbs/d{i}.jpg while media is pending (screenshot exp2_overview.jpeg)",
 "059": "Gallery routes render pending notice; filmstrip thumbs and prev/next stay usable; no full image mounted",
 "077": "/model with empty base: no .glb request, pending notice",
 "102": "All 8 /rooms/{slug} routes show the pending notice with empty base, URL preserved",
 "103": "All 8 ?light=night routes keep the query and show pending",
 "104": "16 ?detail=ceiling|storage routes open, keep the query, show pending",
 "106": "/experience/marine/rooms/attic → intentional unavailable view",
 "127": "8 /walk?room= links keep their query (route check)",
 "151": "21 film?room&part links keep room/part while pending",
 "152": "With empty base the <video> has no src/poster attribute (media() returns ''), status starts as failed: no blank-URL request",
 "153": "timeline.js: opening + 8 rooms + plan = 10 chapters inside 180 s",
 "154": "24 cues = start(i)=10+20i with storage +9, ceiling +13; master ceiling 02:03, kitchen storage 00:59",
 "155": "readCue(part=plan) = 170 s = 02:50",
 "157": "Downloads: links rendered without href, aria-disabled, dimmed, with 'This view is being prepared…' explanation (screenshot exp2_downloads.jpeg)",
 "158": "Downloads lists 5 PDF titles and 2 film entries",
 "160": "Overview made 0 film/heavy requests (request log)",
 "176": "/experience/plan/clean.svg 200 image/svg+xml 34,147 B",
 "184": "rooms.json areas sum 581.36 sq ft incl. balcony 33.91",
 "187": "geometry.seed = 36 default pieces",
 "188": "geometry.catalog = 26 types",
 "196": "model.initial(): localStorage error → alert 'Use Save file to keep your edits.' (code path)",
 "202": "All route checks run signed out (fresh context, no family link or flat)",
 "205": "Parser over 6 experience CSS files: 0 selectors outside .vx*; index.css/App.css untouched",
 "210": "Gate adds <meta name=robots content='noindex, nofollow'> on /experience/*; sitemap has no /experience",
 "211": "Assignment proofs (fixture DB, dropped) + PRES1–4 / SIM2 Present pytest 158 passed",
 "212": "assignment_proof.json: society/tower/flat-type inheritance, additions, hide/restore, 4 levels",
 "226": "Preview https://vv-interiors--7a7aqah4.preview.emergentagent.com · build git 4c175c0 · 16 Dec 2026 · E1 + testing agent",
 "227": "yarn build (production mode) Compiled successfully",
 "228": "90 distinct paths (R01–R90) + /experience, /rooms, missing room, unpublished collection: 0 failures",
 "229": "Devices: headless Chromium desktop + phone-width emulation only; NO physical Android device available (gap recorded)",
 "232": "Main bundle 455,250 → 457,233 B (+1,983 B since pre-EXP1); homepage loads 0 viewer chunks",
 "236": "pytest CUS1 + CUS2 41/41 earlier + regression run 158 passed",
 "237": "tscheck-exp2 family: payment ₹94,400 @18% recorded",
 "238": "taxable 8,000,000 paise (₹80,000) + GST 1,440,000 (₹14,400); PDF shows Taxable value + GST @ 18% (included)",
 "239": "Deal ₹2,00,000 − ₹20,000 discount, GST 18% on top = ₹32,400, total ₹2,12,400",
 "240": "Oldest stored receipt VV-R-2026-0001 bytes = stored SHA-256 (unchanged)",
 "241": "Two simultaneous ₹60,000 payments on a ₹1,00,000 deal",
 "242": "Exactly one 200 and one 409 'more than the balance'; paid stays ₹60,000",
 "243": "Family timeline shows 'Payment recorded (UPI)' on the next read, no amounts (API); UI refresh → tester",
 "244": "Historical 8/8 (CUS1) and 11/11 (CUS2) kept as baseline; current runs green",
 "245": "Off hides Marine only; Families/Payments regression unchanged (pytest)",
 "246": "reply_002.md contains the ten-point report with open MEDIA tests listed",
}
BLOCKED = {"132": "Needs a reachable library to load the other walk files while route.json alone is missing; cannot be emulated with an empty base."}
PLAN = {"214": "reply_002.md §Mapping", "215": "reply_002.md §Whole set vs single item", "216": "reply_002.md §Meeting PDF exception",
        "217": "reply_002.md §Reference-only plan download", "218": "reply_002.md §Hides and public access", "219": "reply_002.md §Fallback",
        "220": "reply_002.md (this reply)", "250": "reply_002.md §Release and rollback checklist"}
tester = {}
tp = "/app/memory/product/exp2/pockets_tester.json"
if os.path.exists(tp):
    tester = {x["id"]: x for x in json.load(open(tp))}
# Integrator follow-ups after the independent run (iteration_67); independent retest still owed for 131 and 208
AFTER = {"131": "FIXED in spatial/index.jsx: pending + failed states now name the start room ('Your walk starts in: Balcony.'); E1 browser check, independent retest pending",
         "208": "FIXED in experience/index.jsx Panel: the opener is re-focused when the dialog closes; E1 browser check: Esc on Share returns focus to the Share button; independent retest pending",
         "213": "PRES1 pytest TestPlans::test_signed_out_401 uploads a test 2D PDF plan and downloads the original via /api/plans/{id}/pdf (200 signed-in, 401 signed-out) in the EXP2 regression run (158 passed)"}
out = []
for p in P:
    i, st = p["id"], p["stage"]
    r = {"id": i, "stage": st, "check": p["text"], "build": BUILD, "device": DEV, "tester": "E1", "retest_owner": "independent tester"}
    if st == "MEDIA":
        r.update(status="Pending", observed="Waiting for the approved media host", next="Report B after the owner supplies mediaBase", device="-")
    elif st == "PLAN":
        r.update(status="Documented", observed="Proposal only — no implementation", evidence=PLAN[i], next="Owner decision")
    elif i in BLOCKED:
        r.update(status="Blocked", observed=BLOCKED[i], next="Owner / Experience team")
    elif i in E:
        r.update(status="Pass", observed=E[i], next="-")
    else:
        r.update(status="TBV", observed="", next="Independent tester")
    if i in tester and r["status"] in ("TBV",) or (i in tester and tester[i].get("status") == "Fail"):
        t = tester[i]
        r.update(status=t["status"], observed=t.get("observed", ""), tester="testing agent", device=t.get("device", DEV), evidence=t.get("evidence"), next=t.get("next", "-"))
    if i in AFTER:
        r.update(status="Pass", observed=AFTER[i], tester="E1 after fix" if i != "213" else "E1 (pytest)", next="Independent retest" if i != "213" else "-")
    out.append(r)
json.dump(out, open("/app/memory/product/exp2/pockets.json", "w"), indent=1)
from collections import Counter
print(len(out), Counter(x["status"] for x in out), Counter((x["stage"], x["status"]) for x in out))
print("TBV:", ",".join(x["id"] for x in out if x["status"] == "TBV"))
