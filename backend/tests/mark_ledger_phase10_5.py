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
}
NOTES = {k: "Built in 10.5a; UI verification (testing agent) pending" for k in ("X10.5.01", "X10.5.02", "X10.5.03", "X10.5.04", "X10.5.07", "X10.5.08", "X10.5.09")}
NOTES["X10.5.10"] = "Partly: DEMO chip on societies, society page, families list + profile, leads list + detail, finder; visit rows / calendar chips not yet"
NOTES["X10.5.17"] = "Partly: outbox rows for demo records marked [DEMO] (lead templates + seeding); Include demo switch drives family counts, lead tiles, utilisation, WoA report, society proof; full report audit pending"
for k in ("X10.5.18", "X10.5.19", "X10.5.20", "X10.5.21", "X10.5.22", "X10.5.23", "X10.5.24"):
    NOTES[k] = "Not built yet (Cycle 10.5 slice b — image viewer)"
NOTES["X10.5.25"] = "Pending: full serial regression for 10.5a"
now = datetime.now(timezone.utc).isoformat()
for i, t in enumerate(TITLES, 1):
    pid = f"X10.5.{i:02d}"
    v = VERIFIED.get(pid)
    d.pockets_v4.update_one({"id": pid}, {"$setOnInsert": {"id": pid, "area": "MASTER PLAN V4", "phase": "NAVIGATION · DEMO DATA · IMAGE VIEWER", "phase_code": "X10.5",
                                                           "phase_name": "Clear navigation, demo data, every image opens something", "phase_number": 39, "pdf_ref": "", "title": t}}, upsert=True)
    d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified" if v else "Pending", "pass": bool(v), "note": v or NOTES.get(pid, "Pending"), "updated_at": now, "updated_by": "E1 Cycle 10.5a"}})
print({s: d.pockets_v4.count_documents({"phase_code": "X10.5", "status": s}) for s in ("Verified", "Pending")}, d.pockets_v4.count_documents({}), d.pockets_v4.count_documents({"status": "Verified"}))
