# Cycle 10.2 — Journeys (leads, visits)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid. Test data marked TEST and cleaned up; seeded societies' "Show on website" restored after tests.
Superseded: JRN-343's "enquiry in staff inbox" now means the Leads inbox, which shows society + flat + visit type (fixes iteration_13 bug).

## Leads
- JRN-352 · steps: submit a website enquiry (Green Meadows, C-1102, site visit) · expected: Leads inbox row shows source "website", society, flat, visit type, New, 1-working-day timer.
- JRN-353 · steps: compare enquiry count before/after migration · expected: identical count; calculator enquiry still shows its estimate link.
- JRN-354 · steps: add walk-in lead without mobile · expected: "Enter a 10-digit mobile number"; with mobile → saved, source "walk-in".
- JRN-355 · steps: same mobile as an existing lead · expected: "Possible duplicate"; merge keeps both timelines.
- JRN-356 · steps: assign to consultant; add call log (No answer, next step tomorrow) · expected: timeline entries; lead in tomorrow's follow-ups.
- JRN-357 · steps: follow-up date yesterday · expected: highlighted Overdue; counted in Overdue tile.
- JRN-358 · steps: mark Lost without reason, then with "Budget" · expected: blocked, then saved.
- JRN-359 · steps: unassigned consultant views another's lead · expected: not listed; direct API 403; mobile masked where listed.
- JRN-360 · steps: Convert to family · expected: family created with name, mobile, Green Meadows / C / 1102 pre-filled; lead stage Selected stays linked.
- JRN-361 · steps: template "call-back" · expected: outbox entry with the lead's name; nothing sent.
- JRN-362 · steps: Owner CSV export; Consultant tries · expected: CSV downloads; Consultant denied.
- JRN-363 · steps: view lead score + tiles · expected: Hot/Warm/Cold shown; tiles show counts.

## Visits
- JRN-364 · steps: public flat page → Book a visit → showroom → pick slot → name + mobile → confirm · expected: ≤6 taps; confirmation "Visit booked" with IST time; lead created/linked; confirmation in outbox.
- JRN-365 · steps: two browsers pick the same slot and confirm · expected: first succeeds; second "That time was just taken — pick another".
- JRN-366 · steps: hold a slot and wait 10 min (time hook) · expected: slot released.
- JRN-367 · steps: request a holiday / outside hours · expected: no slots shown.
- JRN-368 · steps: staff books a site visit for family on C-1102 · expected: address pre-filled from flat profile; consultant + room chosen.
- JRN-369 · steps: book video visit; paste call link · expected: link stored and shown in confirmation.
- JRN-370 · steps: reschedule without reason, then with reason · expected: blocked, then old slot freed + logged.
- JRN-371 · steps: fully booked day → Join waitlist; cancel one booking · expected: waitlist outbox notice.
- JRN-372 · steps: Front desk Today → walk-in add → check-in · expected: family record opens ready for Present.
- JRN-373 · steps: mark a past visit No-show · expected: logged; utilisation no-show rate updates.
- JRN-374 · steps: day/week views + consultant's own calendar · expected: bookings in IST at the right times.
- JRN-375 · steps: 50 concurrent bookings for one slot (API) · expected: exactly 1 confirmed.
- JRN-376 · steps: booking + leads pages at 360 / 768 px · expected: no overflow.
