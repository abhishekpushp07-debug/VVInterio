"""Append X10.3.01–X10.3.25 (Pending) to the v4 ledger; mark the pockets tested in Cycle 10.3 slice 1 Verified. Idempotent."""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
TITLES = [
    "Enquiry / booking creates the lead at once (no lazy migration)", "Archive tscheck residue + suites clean up after themselves",
    "Footer / Visit us read Studio → Branches (fallback website content)", "Move-in plan with Owner durations + 'Tight — book by'",
    "Payment comfort: milestones + indicative EMI 6/12/24", "Style quiz: 6 contrasting public pairs + scoring rule",
    "Style quiz in Present (≤8 taps) + TV mirror, saved on family", "Room photo upload (object storage, private to family)",
    "Your room in this style — Nano Banana Pro edit, architecture kept", "Evening-light variant + Selection PDF toggle (new versions)",
    "Society proof counts per society / tower (hidden below 3)", "Finished-work photos (Owner upload, consent, Public-eligible)",
    "Why VV blocks — Owner CMS seeded 'Edit me'", "Why VV in Present chapter + public page + optional PDF page",
    "Offers CRUD (dates, societies, levels)", "Offer countdown in Review, family page, new PDFs; expired vanish",
    "Family microsite link (14 days, revocable)", "Microsite content + Book next step (10.2 booking)",
    "Seen tracking + notices + 2 d / 5 d reminders", "3D model viewer (CC0 glTF, credits)", "AR on supported phones",
    "Pitch coach (Claude Sonnet 5.5, staff only, fallback)", "Testimonials (text / YouTube, consent)", "Referral codes + reward Pending / Earned / Paid",
    "Privacy guard (TV / public / family page) + regression 10.3",
]
VERIFIED = {
    "X10.3.01": "Public website + calculator enquiries call leads.attach() at insert; GET /api/leads/{id} works at once; no lead_migrations row per enquiry; migrate() records runs only at startup (test_vv_c10_3_step0)",
    "X10.3.02": "archive_residue.py archives (never deletes) tscheck leads 137, families 164, visits 14 + expired anonymous holds; idempotent; e1_tests session teardown calls it",
    "X10.3.03": "public/site content.branches comes from active non-TEST Branches (name, address, hours text, map link https only) else website content",
    "X10.3.04": "GET /api/families/{fid}/move-in-plan; defaults 2/1/5/2/1 weeks Owner-editable (/studio/pitch); tight when handover is after the move-in month or <14 days slack (test_vv_c10_3_pitch)",
    "X10.3.13": "whyvv.py: six blocks seeded 'Edit me' (no numbers / brands invented), Owner-only PUT, factory vs local table; public /why-vv shows only really written blocks and fully filled tables (test_vv_c10_3_whyvv; public page part of X10.3.14 done, Present chapter + PDF page pending)",
    "X10.3.06": "quiz.py: 6 pairs of 12 different editorial boards, Public-eligible ready images only (via /api/public/img), contrasting level + light/dark palette; score → level + one style available for the flat type + one-line reason; wrong / missing picks 400 / 422 (test_vv_c10_3_quiz, test_t1_c10_3_slice2)",
    "X10.3.11": "proof.py GET /api/societies/{site_id}/proof: Confirmed families + Won leads per society / tower, TEST/tscheck names excluded, hidden below 3; public society page shows the line only at 3+ (test_vv_c10_3_proof; Present placement pending)",
    "X10.3.15": "offers.py: Owner CRUD (title, start, end, societies, levels), state Live / Scheduled / Expired / Off, consultant 403, validation (test_vv_c10_3_offers)",
    "X10.3.17": "microsite.py: private 14-day token link, a new link revokes the old (410), revoke now, WhatsApp text to the test outbox only (test_vv_c10_3_microsite)",
    "X10.3.18": "Public /f/<token>: first name, flat, chosen look film, favourites, latest frozen Selection PDF, live offer, Book next step → /book-visit?…&fp= (urlencoded); no price / budget / notes / phone in the payload",
    "X10.3.19": "Seen tracking (staff previews and repeats within 10 s ignored), one internal 'Seen' notice + timeline line; +2 d / +5 d outbox reminders via the visits scheduler only without a booking; booking via fp stops them",
    "X10.3.23": "proof.py testimonials: Owner CRUD, text or https YouTube link, only consented + published ones reach /api/public/site; withdrawing consent hides at once",
    "X10.3.24": "Referral codes for Confirmed families only (stable on repeat), code on website / calculator / booking links the lead, reward Pending → Earned (lead Won) → Paid (Owner; only from Earned)",
    "X10.3.05": "Consultant toggle PUT /families/{fid}/payment-comfort; Owner default milestones 10/40/40/10; EMI 6/12/24 at Owner rate, 'Indicative — subject to lender approval'; staff screen only",
}
PAUSED = "Paused by Owner (Universal Key)"
NOTES = {"X10.3.08": PAUSED, "X10.3.09": PAUSED, "X10.3.10": PAUSED, "X10.3.22": PAUSED,
         "X10.3.07": "Partly built: quiz runs full-screen from the family profile (7 taps), saved on the family; Present chapter + TV mirror not built yet",
         "X10.3.12": "Not built yet: Finished-work upload needs Emergent object storage (next cycle)",
         "X10.3.14": "Public /why-vv done (slice 1); Present chapter + optional PDF page for new versions not built yet",
         "X10.3.16": "Partly built: live countdown on the family profile and the family page; Review chapter + new-PDF countdown not built yet",
         "X10.3.20": "Not built yet (3D viewer, CC0 glTF) — handover", "X10.3.21": "Not built yet (AR) — handover",
         "X10.3.25": "Partly: privacy checks on the family page + public site pass; TV / Present guard for new chapters pending"}
now = datetime.now(timezone.utc).isoformat()
for i, t in enumerate(TITLES, 1):
    pid = f"X10.3.{i:02d}"
    v = VERIFIED.get(pid)
    d.pockets_v4.update_one({"id": pid}, {"$setOnInsert": {"id": pid, "area": "MASTER PLAN V4", "phase": "SALES PITCH BOOSTERS", "phase_code": "X10.3", "phase_name": "Sales pitch boosters",
                                                           "phase_number": 38, "pdf_ref": "", "title": t}}, upsert=True)
    d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified" if v else "Pending", "pass": bool(v), "note": v or NOTES.get(pid, "Not built yet (Cycle 10.3 slice 2)"), "updated_at": now, "updated_by": "E1 Cycle 10.3"}})
print({s: d.pockets_v4.count_documents({"phase_code": "X10.3", "status": s}) for s in ("Verified", "Pending")}, d.pockets_v4.count_documents({}), d.pockets_v4.count_documents({"status": "Verified"}))
