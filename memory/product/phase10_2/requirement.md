# Cycle 10.2 — Leads inbox & follow-ups · Visit booking & front desk (plan phases 20–21)

Version: cycle-10.2
Overall product: `/app/memory/product/overview.md`; pockets in `master_plan_v4.md` phases 20 (V20.01–25) and 21 (V21.01–25). Builds on cycles 1–10; every earlier journey keeps passing. Design: light UI per `design_system.md`. IST everywhere. No real SMS / WhatsApp / email: messages go to the test outbox.

## Goal
Every enquiry — calculator, website, walk-in, phone — lands in one leads inbox with an owner, a follow-up date and a pipeline stage, and converts into a family in one tap. Families (from the website, the calculator or staff) book showroom, site or video visits into real capacity with no double bookings; the front desk sees today's agenda, and check-in opens the existing family flow.

## Functional requirements

### Leads (plan phase 20)
- REQ-548 [always] The system shall show one Leads inbox containing calculator, website, walk-in and phone enquiries, each with source, society, flat, visit type, created time and owner.
- REQ-549 [always] The system shall migrate existing enquiries into leads without loss, keeping their ids, estimate links and history. (interpreted: leads extend the existing enquiries collection)
- REQ-550 [event] When a staff member adds a walk-in or phone lead, the system shall require name and a 10-digit mobile.
- REQ-551 [always] The system shall move a lead through New → Contacted → Visit booked → Visited → Selected → Quoted → Won / Lost.
- REQ-552 [event] When a lead is marked Lost, the system shall require a lost reason from a list.
- REQ-553 [event] When a lead is assigned, the system shall record the consultant and add a timeline entry; Owner can bulk assign.
- REQ-554 [always] The system shall show each lead's next follow-up date, a "Today's follow-ups" list and overdue highlighting.
- REQ-555 [always] The system shall show a "call within 1 working day" timer on New leads and flag breaches. (interpreted: working days Mon–Sat, 10:00–19:00 IST, holidays from the visit calendar)
- REQ-556 [event] When a new lead has the same mobile as an existing lead or family, the system shall suggest "Possible duplicate" with a merge action that keeps both histories.
- REQ-557 [always] The system shall keep notes and a call log (outcome, duration, next step) per lead.
- REQ-558 [always] The system shall mask mobiles (98••••3210) for roles other than Owner and the assigned consultant.
- REQ-559 [event] When "Convert to family" is tapped, the system shall create a family (or link the existing one) pre-filled with name, mobile, society, tower, flat and the linked estimate.
- REQ-560 [always] The system shall offer search, filters (stage, source, society, consultant, overdue) and Owner-only CSV export with masked phones optional.
- REQ-561 [always] The system shall provide message templates (call-back, visit confirmation, reminder) that write to the test outbox with the lead's name filled in.
- REQ-562 [always] The system shall compute a simple lead score (source, society shown on website, estimate value band, recency) shown as Hot / Warm / Cold.
- REQ-563 [always] The system shall show count tiles (New, Overdue, Visits this week, Won this month) and an audit log of every lead change.
- REQ-564 [always] The system shall let consultants see only their own and unassigned leads; Owner and Front desk see all.

### Visits (plan phase 21)
- REQ-565 [always] The system shall offer showroom, site and video visit types with durations (showroom 90 min, site 60 min, video 45 min — Owner-editable).
- REQ-566 [always] The system shall hold branches with business hours, holidays and meeting rooms, and each consultant's weekly availability and leave.
- REQ-567 [event] When a slot is selected, the system shall hold it for 10 minutes and release it if not confirmed.
- REQ-568 [unwanted] If two bookings target the same consultant or meeting room at overlapping times, then the system shall accept only the first and show the second "That time was just taken — pick another".
- REQ-569 [event] When a family books from the public website, flat page or calculator estimate, the system shall show only free slots for the next 21 days and create a lead or link the existing one.
- REQ-570 [event] When staff books for a family, the system shall allow choosing consultant and room, and pre-fill the site address from the flat profile for site visits.
- REQ-571 [event] When a video visit is booked, the system shall attach a video-call link field (staff paste link; no auto-meeting integration). (interpreted)
- REQ-572 [event] When a visit is rescheduled or cancelled, the system shall require a reason, free the old slot and log it.
- REQ-573 [event] When a fully booked day is requested, the system shall offer "Join waitlist" and notify staff (outbox) if a slot frees.
- REQ-574 [always] The system shall send confirmation and reminder messages (24 h and 2 h before) to the outbox.
- REQ-575 [always] The system shall show the front desk "Today" agenda per branch with walk-in add, check-in and no-show marking.
- REQ-576 [event] When a family is checked in, the system shall open the family's record ready for Present mode.
- REQ-577 [always] The system shall show day and week calendar views and each consultant's own calendar.
- REQ-578 [always] The system shall keep booking history on the family and lead timelines.
- REQ-579 [always] The system shall show a utilisation report (booked vs available hours per consultant and room, no-show rate).

## Quality requirements
```
Q-406  Tag: Booking.NoDouble      Scale: overlapping confirmed bookings for one consultant or room
       Meter: 50 concurrent booking attempts on one slot (API)   Must: 0   Plan: 0
Q-407  Tag: Leads.NoLoss          Scale: existing enquiries missing or changed after migration
       Meter: before/after count + field compare                 Must: 0   Plan: 0
Q-408  Tag: Leads.Privacy         Scale: unmasked mobiles visible to unassigned consultants / public
       Meter: API checks by role                                 Must: 0   Plan: 0
Q-409  Tag: Booking.Speed         Scale: s to show free slots for 21 days
       Meter: API timing, 5 runs                                 Must: ≤1.5   Plan: ≤0.6
Q-410  Tag: Time.IST              Scale: times shown or stored ambiguous / not IST in UI
       Meter: e2e checks across DST-free IST + UTC server        Must: 0   Plan: 0
Q-411  Tag: Ease.Booking          Scale: taps for a family to book a visit from the flat page
       Meter: e2e                                                Must: ≤6   Plan: ≤4
```
