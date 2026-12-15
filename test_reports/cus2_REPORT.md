# CUS2 — Deal, payments, receipts, agreement (Dec 15 2026)
- Backend `cus2.py` (/api/cus2/*). Owner + Consultants (Sales Managers are Consultants) only; Designer and Front desk get 403 on all endpoints.
  - Money is integer paise, rounded half-up. Shown as ₹ in Indian grouping (₹12,34,567.89); amounts in words Indian style (lakh/crore).
  - Upper bound ₹10,000 crore; NaN / Infinity / huge values → 400 "Check this amount".
- Deal:
  - Value, discount and optional GST (% or amount; typing one fills the other, amount wins). Both empty shows "No GST".
  - Refused with "Check this amount": negative values, a discount above the value, GST over 28%.
  - Scope, home and payment plan (default 10/40/40/10 from Owner settings). "Plan adds up to ₹X of ₹Y" shows but saving is still allowed.
  - Change history (who / when / old → new; plan shown as text). The GST entry mode is remembered, so 18% stays 18% when the value changes.
- Payments (manual: Cash / UPI / Bank transfer / Cheque / Card):
  - Totals: Paid, Balance due, and Paid / Due / Overdue per milestone.
  - Overpaying asks "This is ₹X more than the balance — record as advance / extra?".
  - Cancel needs a reason; the payment stays visible, leaves the totals, and the number is never reused.
- Receipts:
  - Number is prefix + year + running number (VV-R-2026-0001) from an atomic Mongo `$inc` counter. 6 parallel posts got 6 distinct, consecutive numbers.
  - The branded PDF (letterhead, GSTIN when set, amount in words, GST lines) is stored once in Object Storage; reprints are the stored bytes. 46/46 re-hashed identical.
- Agreement:
  - Template → Draft (edit scope / timeline / extra terms; live preview).
  - Sent freezes the PDF (identical bytes, hash matches).
  - Signed copy is uploaded to Documents · Agreement, then the version is Signed and Locked.
  - When the deal changes, "Make version N" appears (scope taken from the deal if it changed); earlier versions stay downloadable. With no deal change after Sent it returns 409.
- Owner settings at /settings/payments: legal name, address, GSTIN (optional; uppercased; 400 "GSTIN must be 15 letters or digits"), receipt prefix, default milestones, terms.
- Privacy:
  - The family timeline holds no amounts or receipt numbers.
  - Deal, payment, agreement and private-document events, plus the Agreement and Invoices & receipts documents, are hidden from Designer and Front desk.
  - No module other than cus2 reads deals, payments or agreements. Leak probe: meeting and TV have no ₹ or receipt numbers.
  - The families list shows "Paid ₹X of ₹Y" to Owner / Consultant only.
- CUS1 leftovers: "Use a flat plan" has search (ignores spaces) and BHK groups ("3BHK" and "3 BHK" are one group). tscheck-cus1 residue archived.
- Tests:
  - iteration_64: 27/28 + one HIGH (timeline leak), fixed.
  - iteration_65: 84/84 backend, 100% of the retested UI items. Its 3 minor items (doc-event wording, plain labels, plan line) and the plan search are fixed.
  - After the fixes: test_cus2 + test_cus2_retest 57/57 · test_cus1 13/13 · test_sim2_present 14/14.
- Safety: frozen PDFs 98/98 identical · double boot made no changes and no duplicates · health and openapi return 200 · FM2b off, 0 jobs · 0 paid AI · test data archived.
- Known (low): the over-balance check isn't locked across simultaneous payments (receipt numbers are still unique). The Timeline section refreshes on reload.

## CTO fix round (after iteration_33)
1. Payment GST is INCLUSIVE. GST = amount × p / (100 + p), rounded half-up to the paisa; taxable = amount − GST. A typed GST amount is also inside the amount (its % is shown as GST / taxable).
   - ₹94,400 @ 18% → taxable ₹80,000 + GST ₹14,400 (checked through the API and in the PDF text).
   - New receipts show "Taxable value" and "GST @ 18% (included)". The payment form shows "GST is inside the amount: taxable ₹X + GST ₹Y"; payment rows say "GST ₹… included".
   - Deal GST is unchanged (on top of value − discount).
   - Old receipts are frozen, not regenerated: 12 receipts (all in preview, all test families) used the old on-top rule; 146/146 receipt PDFs re-hashed identical.
   - test_cus2 assertions updated and marked superseded.
2. Plans with no bedrooms now group as "Other" (0 plans report "0 BHK").
3. Over-balance check is atomic. paid_total lives on the deal and moves with a conditional $inc inside a find_one_and_update; it is rolled back if saving fails and taken back on cancel (cancel only acts on a Received payment).
   - Proof: 5 simultaneous payments of 60% of the balance → [200, 409, 409, 409, 409], 0 extras.
   - Timeline updates without a reload after deal, payment and agreement actions. Browser proof: timeline 6 → 7 rows ("Payment recorded (UPI)") right after Record payment.
4. Stale check cus1-profile-sections-docs-timeline: the Payments section is now real.
   - Expect profile-sec-payments to show deal-form (no deal yet) or deal-card with deal-total / deal-paid / deal-balance, pay-add and payments-list, instead of coming-payments.
   - The Agreement section shows agreement-need-deal or agreement-make, instead of coming-agreement.
   - Both are hidden for Designer and Front desk.
- Tests: test_cus2 + test_cus2_retest 57/57 · test_cus1 13/13.
- Safety: frozen PDFs 98/98 identical · double boot clean · health and openapi return 200 · FM2b off, 0 jobs · 0 paid AI.
