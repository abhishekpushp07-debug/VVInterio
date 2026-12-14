"""Mark V20.01–V20.25 and V21.01–V21.25 Verified in the v4 ledger (Cycle 10.2) after the serial suites + testing agent iterations 27/28."""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
L, V = "test_vv_phase20_leads", "test_vv_phase21_visits"
NOTES = {
    "V20.01": f"Leads extend enquiries; inbox shows source, society, flat, visit type, created IST, owner (JRN-352; {L}, iteration_27 UI)",
    "V20.02": "lead_source calculator / website / walk-in / phone; migration maps old rows; source filter",
    "V20.03": "Assign (Owner/Front desk any consultant; consultant takes unassigned) + timeline entry (JRN-356)",
    "V20.04": "Next follow-up date (dd/mm/yyyy picker), call log can set it; Today's follow-ups tile/filter is the reminder (no outbox for staff)",
    "V20.05": "Pipeline New → Contacted → Visit booked → Visited → Selected → Quoted → Won / Lost; visits move the stage",
    "V20.06": "Lost needs a reason from the list (JRN-358: blocked, then Budget saved)",
    "V20.07": "Possible duplicate by mobile (lead or family) + merge keeps both timelines (JRN-355)",
    "V20.08": "Notes + call log (outcome, duration, next step, follow-up); Connected moves New → Contacted",
    "V20.09": "Estimate link kept by migration (Q-407 before = after = 33, field compare 0 changed); family link after convert",
    "V20.10": "98••••3210 masking except Owner + assigned consultant; Front desk audited Show number (Q-408, JRN-359)",
    "V20.11": "Search name / mobile / society / flat + filters stage, source, society, consultant, overdue, today",
    "V20.12": "Call within 1 working day (Mon–Sat 10–19 IST, branch holidays) timer + breach flag; unit test of add_working",
    "V20.13": "Owner and Front desk see all leads",
    "V20.14": "Owner bulk assign (consultant 403)",
    "V20.15": "Owner-only CSV, masked mobiles by default, masked=false optional; export audited (JRN-362)",
    "V20.16": "Templates call-back / visit confirmation / reminder → test outbox only, name filled (JRN-361)",
    "V20.17": "Convert to family pre-fills name, mobile, Green Meadows / C / 1102 + estimate; links an existing family (JRN-360)",
    "V20.18": "Society + flat tag on every lead (website enquiry, booking, staff edit); society filter",
    "V20.19": "Today's follow-ups list (filter + tile)",
    "V20.20": "Overdue follow-ups / breached timers highlighted red, Overdue tile (JRN-357)",
    "V20.21": "Activity timeline (IST) of every change incl. visits and messages",
    "V20.22": "Consultant own + unassigned only, 403 on others; designer 403; owner-only CSV/audit/bulk",
    "V20.23": "Lead score Hot / Warm / Cold — rule documented in the inbox footer and PRD",
    "V20.24": "Tiles New, Overdue, Today's follow-ups, Visits this week, Won this month",
    "V20.25": "lead_audit row for every change (GET /api/leads/audit Owner)",
    "V21.01": f"Showroom 90 / site 60 / video 45 min, Owner-editable in steps of 15 ({V})",
    "V21.02": "Branches with hours, holidays, meeting rooms; TEST branch seeded (no real address)",
    "V21.03": "Consultant weekly availability + leave (Owner or the consultant); leave day = No availability",
    "V21.04": "10-minute holds; expired hold releases the slot (JRN-366); scheduler expires holds and tells the waitlist",
    "V21.05": "Public booking from flat page / Visit us / shared estimate: 5 taps (Q-411), lead created or linked",
    "V21.06": "Staff booking with consultant + room for a lead / family / new contact",
    "V21.07": "Reschedule needs a reason, claims the new time atomically, frees the old slot, logs it (JRN-370)",
    "V21.08": "Cancel needs a reason, frees the slot, logs it",
    "V21.09": "Waitlist on fully booked days; freed slot writes outbox notices (JRN-371)",
    "V21.10": "Front desk walk-in add (lead + visit now, Waiting if nobody is working)",
    "V21.11": "Front desk Today agenda per branch with counts, masked phones, Show number",
    "V21.12": "Check-in opens the family (created / linked from the lead) ready for Present; lead → Visited (JRN-372)",
    "V21.13": "24 h + 2 h reminders to the outbox once each (scheduler every 60 s; /api/visits-tick)",
    "V21.14": "Unique slot_claims per consultant / room per 15-min block: 50 concurrent bookings → exactly 1 confirmed; 50 public holds → 1 (Q-406)",
    "V21.15": "Business hours + holidays + Sunday closed respected by slots, holds and walk-ins (JRN-367)",
    "V21.16": "Stored UTC, shown IST everywhere (labels 'IST'; calendar minute check, Q-410)",
    "V21.17": "Video-call link pasted by staff (https only), shown in confirmation (JRN-369)",
    "V21.18": "Site address pre-filled from the flat profile (JRN-368)",
    "V21.19": "Day / week calendar views (IST)",
    "V21.20": "Consultant sees My calendar with own visits only",
    "V21.21": "No-show only after start; logged; utilisation no-show rate (JRN-373)",
    "V21.22": "Confirmation page 'Visit booked' with IST time + ref; outbox confirmation",
    "V21.23": "Permissions: designer 403; consultant own visits; Owner-only settings/branches; utilisation Owner/Front desk",
    "V21.24": "Booking history on lead and family timelines",
    "V21.25": "Utilisation report booked vs available hours per consultant and room + no-show rate",
}
now = datetime.now(timezone.utc).isoformat()
for pid, note in NOTES.items():
    r = d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified", "pass": True, "note": note, "updated_at": now, "updated_by": "E1 Cycle 10.2"}})
    assert r.matched_count, pid
print({s: d.pockets_v4.count_documents({"id": {"$regex": r"^V2[01]\."}, "status": s}) for s in ("Verified", "Pending")}, d.pockets_v4.count_documents({}),
      d.pockets_v4.count_documents({"status": "Verified"}))
