# CUS3 — journeys

- id: JRN-714
  steps: Owner opens Collections.
  expected: Header totals and one row per family with a deal (total, paid, balance, next due, overdue); figures equal each family's Payments section.
- id: JRN-715
  steps: Filter Overdue, then Due in 7 days, then Fully paid; search a name; sort by balance.
  expected: Lists change correctly; counts match.
- id: JRN-716
  steps: Tap a row.
  expected: Family profile opens at Payments.
- id: JRN-717
  steps: GST summary for this month.
  expected: Receipts count, received, taxable, GST collected; cancelled receipts excluded and listed separately; ₹94,400 @18% included counts as taxable ₹80,000 + GST ₹14,400.
- id: JRN-718
  steps: Download CSV.
  expected: One line per receipt with the listed columns; totals equal the summary.
- id: JRN-719
  steps: As Designer, Front desk, Estimator, signed-out: open pages and APIs.
  expected: 403 / 401; no menu entry for those roles.
- id: JRN-720
  steps: 390 px and 1024 px.
  expected: Usable, no overflow, ≥44 px targets.
- id: JRN-721
  steps: Before/after diff; re-run CUS2 checks.
  expected: No payment / receipt / PDF changed; CUS2 checks pass.
