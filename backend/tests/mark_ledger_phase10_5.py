"""Append X10.5.01–X10.5.25 (Pending) to the v4 ledger; mark the pockets tested in Cycle 10.5 slice a Verified. Idempotent."""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
TITLES = [
    "Sidebar grouped Today · Sell · Design · Societies & flats · Studio setup · Data & growth", "Role-filtered groups, collapsible with remembered state",
    "Labels 'Societies' and 'Families' (routes unchanged, old URLs work)", "'+ New' menu (society, tower, flat type, family, lead, visit)",
    "Ctrl/⌘-K quick finder (societies, towers, flats, families, leads, looks, items, pages)", "Breadcrumbs on staff detail pages",
    "Studio home 'Start here' panel (8 steps)", "Guided demo tour (10 steps, Next / Back, progress)", "Society action bar (Add tower, Generate flats, Add flat type, Import CSV, Show on website)",
    "DEMO flag on every record + DEMO chip in staff screens", "4 DEMO societies with towers, flats, flat types and active looks",
    "12 DEMO families across stages + 4 confirmed v2 Selection PDFs", "20 DEMO leads, 15 visits, 2 offers, 4 testimonials, referral links",
    "Show on website for the demo societies + Green Meadows", "Remove demo data (archive, counts confirm) + Load restores idempotently",
    "Archive tscheck-* societies and test residue out of every list", "Demo isolation: no real messages; excluded from Owner reports unless Include demo",
    "Shared full-screen image viewer (caption, credit, AI label)", "Viewer next / prev, swipe, pinch-zoom, keys, thumbnail strip",
    "Viewer context actions (item, board, look, Get this look)", "Public inspiration board pages /inspiration/<slug>", "Public flat look cards open the look gallery",
    "Viewer mirrored on the paired TV (no private data)", "Native-size only, large variant loaded on open", "Regression 10.5 (earlier suites, frozen PDFs)",
]
VERIFIED = {
    "X10.5.05": "nav.py GET /api/nav/find: 'C-1102' → Green Meadows C-1102 first, 5 runs ≤0.5 s (≈15 ms), Enter opens /societies/<id>/flats/C-1102; families / leads hidden from Estimator; phones masked; 401 signed out (test_vv_c10_5a_nav_demo)",
    "X10.5.06": "GET /api/nav/crumbs: Societies › Green Meadows › Tower C · Champa › C-1102; families, leads, flat types, estimates, packages; none on list pages; top bar shows them (screenshot)",
    "X10.5.11": "demo.py seeds through the real APIs: Lotus Crest, Skyline Residency (Pune), Palm Grove, Sea Breeze Towers (Mumbai); 2 towers × 12 floors × 4; 2–4 flat types with full room sizes (Green Meadows templates); recipe-engine looks created + activated (no AI)",
    "X10.5.12": "12 DEMO families: New 2 · In meeting 3 · Selected 3 · Confirmed 4; briefs, members, retained sofa, reactions, chosen look, swaps, favourites, flat + room boards with mood words, remarks, engine price; 4 frozen v2 Selection PDFs open (%PDF)",
    "X10.5.13": "20 DEMO leads in all 8 stages and 4 sources; 15 visits on the TEST branch (9 booked this week + next, 3 checked in, 2 completed, 1 no-show); 2 offers; 4 consented testimonials; referral links",
    "X10.5.14": "Show on website ON for the 4 demo societies + Green Meadows; public /api/public/site lists them",
    "X10.5.15": "POST /api/demo/remove needs confirm_count = live count (400 otherwise, 403 non-Owner); archives (never deletes) sites, families, leads, visits, offers, testimonials, referrals; website off; Load restores the same counts, no duplicates",
    "X10.5.16": "archive_residue.py now also archives the 19 tscheck-* societies; masters / societies / sites / search / public lists skip archived; Societies list shows exactly the 6 societies",
    "X10.5.01": "Sidebar regrouped (components/nav/config.js): Today · Sell · Design · Societies & flats · Studio setup · Data & growth; every old entry mapped (testing agent iteration_32; screenshot cycle10_5a_sidebar_owner)",
    "X10.5.02": "Role filtering (Consultant: no Owner-only entries, People locked) + collapsible groups persisted in localStorage vv.nav.open; mobile drawer at 360/768 (iteration_32; cycle10_5a_sidebar_consultant)",
    "X10.5.03": "'Societies' / 'Families' labels; routes unchanged, /masters /projects /families still open (iteration_32)",
    "X10.5.04": "+ New menu: society, tower / flat type via pick-society, family, lead, visit — same-route opening fixed (URL-synced state), role-gated to editors (iteration_32 + self-check; cycle10_5a_new_menu)",
    "X10.5.07": "Studio home Start here panel: 8 working step links (iteration_32; cycle10_5a_start_here)",
    "X10.5.08": "Guided demo tour: 10 steps, Next / Back / progress / finish, Present chapters, PDF link 200 (iteration_32; cycle10_5a_tour_step)",
    "X10.5.09": "Society action bar: Add tower, Generate flats, Add flat type, Import CSV, Show on website; ?tab= synced (iteration_32 created TEST 105a Society + tower → 40 flats, archived)",
    "X10.5.10": "DEMO chip on societies, society page, families list + profile, leads list + detail, finder, visit rows (front desk / list) and calendar cells (iteration_32 + Visits.jsx)",
    "X10.5.17": "Include demo audit: lead tiles, utilisation, WoA most-favourited, society proof, family counts exclude demo by default and include it only with the switch (test_include_demo_reports_audit); demo outbox rows [DEMO]; growth / source usage have no demo records",
    "X10.5.18": "components/viewer/Viewer.jsx: one shared light viewer (ViewerProvider in App.js) for staff, Present and public; caption, credit, AI labels; focus trap, focus to Close on open and back to the trigger on close, accessible labels, reduced motion (iteration_33 + self-check)",
    "X10.5.19": "Next / prev, thumbnail strip, ← → keys (captured, not leaking to Present), + / − zoom, Esc; phone 360: full screen, swipe, pinch (no swipe after a pinch), no overflow (iteration_33; cycle10_5b_phone_viewer_360)",
    "X10.5.20": "Context actions: product → Open item / Heart (favourite saved); board → Back to board / Use for this room (closes so Undo is reachable); look → gallery; public → Find my flat / Book a visit / Get my estimate (iteration_33; cycle10_5b_present_board_viewer)",
    "X10.5.21": "Public /inspiration/<slug>: collage, palette, materials, rooms, Get this look; Public-eligible images only; SEO title / description / OG; 24 URLs in sitemap; unknown slug → missing page (test_vv_c10_5b_viewer; cycle10_5b_inspiration_page, cycle10_5b_public_viewer)",
    "X10.5.22": "Public flat look cards open GET /api/public/looks/<id>/gallery room by room (board walk when room renders are private); film button kept; 404 for looks not on the website (test_vv_c10_5b_viewer; cycle10_5b_look_gallery)",
    "X10.5.23": "Present → paired TV: PatchPresent.viewer sanitised to asset id + caption + whitelisted AI label; tv_extra adds it and whitelists the asset for the TV token; paired /tv shows the image full size and clears when the tablet closes (test_vv_c10_5b_viewer; cycle10_5b_tv_mirror)",
    "X10.5.25": "Full serial regression (paid test skipped): 456 passed, 4 skipped; only the 4 known Universal-Key / AI-limit tests fail (2 Live Helper, phase7 classify, 9a suggest). Two run-order issues fixed and green on rerun (TEST society residue archived; viewer test no longer binds Motor to its own loop); /api/openapi.json 200; frozen PDFs unchanged (8C SHA suites pass)",
    "X10.5.24": "Large variant on open, shown at natural size (never upscaled: 1402 px natural → 775 px; small swatches at native size); Q-420 DOM audit tests/audit_q420_clickable.py = 0 non-clickable content images over 16 pages (public, staff, Present chapters)",
}
NOTES = {k: "Built in 10.5a; UI verification (testing agent) pending" for k in ("X10.5.01", "X10.5.02", "X10.5.03", "X10.5.04", "X10.5.07", "X10.5.08", "X10.5.09")}
NOTES["X10.5.10"] = "Partly: DEMO chip on societies, society page, families list + profile, leads list + detail, finder; visit rows / calendar chips not yet"
NOTES["X10.5.17"] = "Partly: outbox rows for demo records marked [DEMO] (lead templates + seeding); Include demo switch drives family counts, lead tiles, utilisation, WoA report, society proof; full report audit pending"


now = datetime.now(timezone.utc).isoformat()
for i, t in enumerate(TITLES, 1):
    pid = f"X10.5.{i:02d}"
    v = VERIFIED.get(pid)
    d.pockets_v4.update_one({"id": pid}, {"$setOnInsert": {"id": pid, "area": "MASTER PLAN V4", "phase": "NAVIGATION · DEMO DATA · IMAGE VIEWER", "phase_code": "X10.5",
                                                           "phase_name": "Clear navigation, demo data, every image opens something", "phase_number": 39, "pdf_ref": "", "title": t}}, upsert=True)
    d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified" if v else "Pending", "pass": bool(v), "note": v or NOTES.get(pid, "Pending"), "updated_at": now, "updated_by": "E1 Cycle 10.5a"}})
print({s: d.pockets_v4.count_documents({"phase_code": "X10.5", "status": s}) for s in ("Verified", "Pending")}, d.pockets_v4.count_documents({}), d.pockets_v4.count_documents({"status": "Verified"}))
