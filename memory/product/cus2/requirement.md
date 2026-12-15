# CUS2 — Families: deal, payments (GST optional), receipts, agreement

Version: cus2 (Dec 2026). Overview: [../overview.md](../overview.md) F-84, F-86. Builds on CUS1 (done, e2e iteration_32 8/8). Journeys: [journeys.md](journeys.md).

Owner's words: "Everything in one go: payments, agreement… Payment में GST optional रखना, लेकिन रखना ज़रूर: percentage भी और amount भी. Dono optional."

## Goal
In the family profile, sales staff set the deal, record every payment with optional GST, hand over a numbered receipt, and produce the deal agreement. All of it is private and exact to the paisa.

## CTO decisions
- Payments are recorded by staff (cash / UPI / bank transfer / cheque / card). There is no online payment gateway in this phase.
- Money is stored as integer paise. Rounding is half-up to the paisa, shown as ₹ with Indian grouping (₹1,23,456.00).
- GST is optional in two places, the deal and each payment. Each takes a percentage OR an amount, and both may stay empty. Entering one fills in the other; if staff type both, the amount wins and the % is shown as calculated.
- A receipt is never deleted. It can only be cancelled with a reason, and its number is never reused.

## Functional requirements
### Deal
- REQ-1028 [always] The system shall show in the profile's "Payments" section a Deal card: home, scope (chosen design + level, editable text), deal value, optional discount, optional GST (% or amount), and the total.
- REQ-1029 [event] When staff enter a GST percentage, the system shall fill in the GST amount from (deal value − discount).
- REQ-1030 [event] When staff enter a GST amount, the system shall show the matching percentage (to 2 decimals).
- REQ-1031 [state] While both GST fields are empty, the system shall show "No GST" and total = deal value − discount.
- REQ-1032 [unwanted] If a value is negative, the discount is above the deal value, or GST % is above 28, then the system shall refuse it with "Check this amount".
- REQ-1033 [always] The system shall let staff set a payment plan of milestones (name, % or amount, due date optional), starting from an Owner-editable default (Booking 10% · Design sign-off 40% · Material at site 40% · Handover 10%).
- REQ-1034 [unwanted] If milestones don't add up to the total, then the system shall show "Plan adds up to ₹X of ₹Y" and still allow saving.
- REQ-1035 [always] The system shall keep a history of deal changes (who, when, old → new).
### Payments
- REQ-1036 [event] When staff record a payment (date, amount, mode, reference, received by, milestone, note, optional GST % or amount), the system shall add it as "Received".
- REQ-1037 [always] The system shall show the totals: Paid, Balance due, and per milestone Paid / Due / Overdue (past due date and not fully paid).
- REQ-1038 [unwanted] If a payment would make the total paid more than the deal total, then the system shall ask "This is ₹X more than the balance — record as advance / extra?" before saving.
- REQ-1039 [event] When staff cancel a payment with a reason, the system shall mark it and its receipt "Cancelled", remove it from the totals, and keep it visible.
### Receipts
- REQ-1040 [event] When a payment is recorded, the system shall create a receipt with a unique number (prefix + year + running number, e.g. VV-R-2026-0001), never reused.
- REQ-1041 [always] The system shall make a branded receipt PDF (VV letterhead, family, home, amount in figures and words, mode, reference, milestone, GST lines when entered, company GSTIN when set, received by) that reprints byte-identical.
- REQ-1042 [unwanted] If two payments are recorded at the same time (two servers), then the system shall still give distinct consecutive numbers.
### Agreement
- REQ-1043 [event] When staff press "Make agreement", the system shall create a draft from the Owner-editable template filled with parties, home, scope, deal value, discount, GST, total, payment plan, timeline and terms.
- REQ-1044 [always] The system shall let staff edit the draft's scope, timeline and extra terms before sending.
- REQ-1045 [event] When staff mark it "Sent", the system shall freeze that version's PDF (byte-identical reprints).
- REQ-1046 [event] When staff upload the signed copy, the system shall store it in Documents (category Agreement), mark the agreement "Signed" with date, and lock it.
- REQ-1047 [event] When the deal changes after Sent or Signed, the system shall offer "Make version 2", keeping earlier versions downloadable.
### Settings and access
- REQ-1048 [always] The system shall give the Owner a "Payments & agreement" settings page: company legal name, address, GSTIN (optional), receipt prefix, default milestones, agreement terms.
- REQ-1049 [always] The system shall show deal, payments, receipts and agreement only to the Owner and Consultants (including Sales Managers); other roles see neither the sections nor the APIs (403).
- REQ-1050 [always] The system shall never show deal, payment, receipt or agreement data on the meeting, the TV, public pages, share links, the Experience Centre or the Selection PDF.
- REQ-1051 [always] The system shall show on the families list a small "Paid ₹X of ₹Y" line for Owner and Consultant.
### All
- REQ-1052 [always] The system shall build in the LG kit (light, no green chrome), plain English, ≥44 px touch targets, phone / tablet / desktop, no paid AI, and keep CUS1 / SIM1 / SIM2 / PRES1–4, existing families, chosen designs and frozen PDFs unchanged, with FM2b off.

## Quality
```
Q-986  Tag: Money.Exact      Scale: paise mismatches across 50 scripted deals/payments with GST %, GST amount, none, discount   Meter: script vs UI vs PDF   Must: 0   Plan: 0
Q-987  Tag: Receipt.Unique   Scale: duplicate or skipped receipt numbers under 20 parallel records on 2 servers   Meter: script   Must: 0 duplicates   Plan: 0 duplicates, 0 gaps
Q-988  Tag: Receipt.Same     Scale: reprints not byte-identical (10 receipts, 3 reprints each)   Meter: hash   Must: 0   Plan: 0
Q-989  Tag: Money.Private    Scale: deal/payment/receipt/agreement data reachable by Estimator, Front desk, Designer, signed-out, meeting, TV, public, share, Selection PDF   Meter: API + DOM probes   Must: 0   Plan: 0
Q-990  Tag: Ease.Payment     Scale: taps to record a payment and download its receipt   Meter: e2e   Must: ≤8   Plan: ≤5
Q-991  Tag: Look.PDF         Scale: receipt / agreement PDFs with overflow, missing brand, wrong amount in words   Meter: human-style render review of 5   Must: 0   Plan: 0
Q-992  Tag: Data.Safe        Scale: changed existing records / frozen PDFs   Meter: before/after diff   Must: 0   Plan: 0
```
