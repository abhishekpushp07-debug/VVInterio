# CUS3 — Collections view + GST summary (Owner money overview)

Version: cus3 (Dec 2026). Builds on CUS2 (done, iteration_33/34). CTO-chosen next pocket while the Experience rev 2 package is awaited. Journeys: [journeys.md](journeys.md).

## Goal
The Owner sees every family's money at a glance: balance due, overdue milestones, this month's collections. The accountant gets a monthly GST summary. Everything is read-only, private and exact to the paisa.

## Functional requirements
- REQ-1065 [always] The system shall show a "Collections" page (Owner + Consultants incl. Sales Manager) listing families with a deal: total, paid, balance, next due milestone + date, overdue amount.
- REQ-1066 [always] The system shall show header totals: Total deals, Collected, Balance due, Overdue, Collected this month.
- REQ-1067 [always] The system shall let staff filter by Overdue / Due in 7 days / Fully paid / All, search by family name, and sort by balance or due date.
- REQ-1068 [event] When staff tap a row, the system shall open that family's profile at the Payments section.
- REQ-1069 [always] The system shall show a "GST summary" per month (Owner + Consultants): receipts count, amount received, taxable value, GST collected (from receipts with GST), cancelled receipts excluded and listed separately.
- REQ-1070 [event] When staff press "Download CSV" on the GST summary, the system shall download that month's receipt lines (receipt no., date, family, amount, taxable, GST %, GST, mode, reference, status).
- REQ-1071 [always] The system shall compute all figures from existing payments and receipts without changing them; old GST-on-top receipts (12 preview tests) are reported exactly as stored.
- REQ-1072 [always] The system shall refuse these pages and APIs to Designer, Front desk, Estimator (403) and signed-out (401), and never show them on public pages, TV, meeting or share links.
- REQ-1073 [always] The system shall use the LG kit, plain English, ₹ Indian grouping, phone / tablet / desktop, no paid AI, and change nothing else.

## Quality
```
Q-998   Tag: Money.Exact    Scale: paise mismatches between Collections / GST summary / CSV and the family Payments sections across 20 families   Meter: script   Must: 0   Plan: 0
Q-999   Tag: Money.Private  Scale: roles or contexts that can read these figures beyond Owner / Consultant   Meter: API + DOM probes   Must: 0   Plan: 0
Q-1000  Tag: Speed          Scale: ms to show Collections with 200 families (p90)   Meter: e2e   Must: ≤1500   Plan: ≤700
```
