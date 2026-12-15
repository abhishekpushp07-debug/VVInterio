# CUS2 — journeys

Requirement: [requirement.md](requirement.md).

superseded: [JRN-680] partly — Owner / Consultant now see real Payments and Agreement sections instead of "Coming in the next step"; Estimator / Front desk still see neither.

- id: JRN-684
  steps: Owner → Settings "Payments & agreement" → set legal name, address, GSTIN, prefix "VV-R", milestones, terms → Save.
  expected: Saved; used by the next receipt and agreement.
- id: JRN-685
  steps: Consultant → family profile → Payments → Deal: value ₹8,50,000, discount ₹50,000, GST 18%.
  expected: GST amount ₹1,44,000.00; total ₹9,44,000.00.
- id: JRN-686
  steps: Change GST to amount ₹40,000 (clear %).
  expected: GST % shows 5.00; total ₹8,40,000.00.
- id: JRN-687
  steps: Clear both GST fields.
  expected: "No GST"; total ₹8,00,000.00.
- id: JRN-688
  steps: Enter discount above deal value; GST 30%; a negative value.
  expected: Each refused with "Check this amount".
- id: JRN-689
  steps: Use default payment plan; change milestones to add up to 90%.
  expected: Default 10 / 40 / 40 / 10 filled with ₹ amounts; at 90% shows "Plan adds up to ₹X of ₹Y" and still saves.
- id: JRN-690
  steps: Record payment ₹94,400 UPI, ref UTR123, milestone Booking, GST 18% → download receipt.
  expected: Receipt VV-R-2026-0001 (or next number); PDF shows letterhead, family, home, ₹94,400.00, "Rupees Ninety-Four Thousand Four Hundred Only", UPI UTR123, GST lines, GSTIN; Paid ₹94,400 and the Balance update; ≤8 taps.
- id: JRN-691
  steps: Record a payment with no GST.
  expected: Receipt has no GST lines.
- id: JRN-692
  steps: Reprint a receipt 3 times.
  expected: Byte-identical PDFs.
- id: JRN-693
  steps: Record a payment larger than the balance.
  expected: Asked "This is ₹X more than the balance — record as advance / extra?"; saved only on confirm.
- id: JRN-694
  steps: Cancel a payment with reason "Cheque bounced".
  expected: Shown "Cancelled" with reason; totals exclude it; receipt number not reused by the next payment.
- id: JRN-695
  steps: Script: 20 payments in parallel across both servers.
  expected: 20 distinct consecutive receipt numbers.
- id: JRN-696
  steps: Milestone with a past due date, not fully paid.
  expected: Shows "Overdue".
- id: JRN-697
  steps: Agreement → "Make agreement" → edit scope and timeline → "Sent".
  expected: Draft filled with parties, home, scope, value, discount, GST, total, plan, terms; on Sent the PDF is frozen (reprint identical).
- id: JRN-698
  steps: Upload signed copy (PDF).
  expected: Stored in Documents · Agreement; agreement "Signed" with date; locked.
- id: JRN-699
  steps: Change deal value after Signed → "Make version 2".
  expected: v2 draft created; v1 still downloadable and unchanged.
- id: JRN-700
  steps: As Estimator, Front desk, Designer and signed-out: open profile, call deal / payment / receipt / agreement APIs; check meeting, TV, public pages, share links, Selection PDF.
  expected: Sections hidden; APIs 403/401; no money data anywhere listed.
- id: JRN-701
  steps: Families list as Owner and as Front desk.
  expected: Owner sees "Paid ₹X of ₹Y"; Front desk does not.
- id: JRN-702
  steps: Deal history after 3 changes.
  expected: Lists who, when, old → new.
- id: JRN-703
  steps: Do JRN-685, 690, 697 at 390 px and 1024 px.
  expected: Usable; no overflow; ≥44 px targets; no green chrome.
- id: JRN-704
  steps: Before/after diff; AI log; re-run CUS1, SIM1, SIM2 checks.
  expected: No change to existing data / frozen PDFs; 0 paid AI; FM2b off; checks pass.
