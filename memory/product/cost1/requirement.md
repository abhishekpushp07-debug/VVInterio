# COST1 — quotation from measured quantities

Version: cost1 (17 Dec 2026). Builds on SPACE1 quantities ([../space1/requirement.md](../space1/requirement.md)), CUS1 measurements, CUS2 deals ([../cus2/](../cus2/)) and the rate book / price bands (pricing.py, selprice.py).

## Goal
A consultant turns a family's chosen designs and measured rooms into a real, itemised quotation. Each line has a quantity (nos / running ft / sq ft), a rate and an amount, plus discount, GST and total. The quotation is versioned, downloadable as a PDF for sales staff, and can become the family's deal value in one step. Prices stay private to sales roles.

## Decisions (root, as CTO)
- Quantities come from the family's own applied measurements (L/W, plus measured H where known). Where a room has none, the plan size is used and the line is marked "Not measured yet". (interpreted)
- Quantity basis per item kind follows SPACE1 BASIS:
  - **nos:** bed, sofa, table, and anything without a measurable basis.
  - **rft:** TV unit, counter, loft, storage.
  - **sqft:** wardrobe front (length × height) and ceiling area.
- The default rate is the middle of the rate book's low–high range for the family's chosen level (Minimal / Modern / Luxe), rounded to ₹10. Owner and Estimator can override any line rate, with a reason. (interpreted)
- Retained items cost ₹0. Switched-off and out-of-scope rooms are left out, the same as the existing selection price engine.
- GST is added on top after discount, using the same deal_calc rules as CUS2.
- No paid AI. The AI price narrative stays unused.

## Functional requirements
- REQ-1140 [always] The system shall show a "Quotation" tab on the family profile for Owner, Consultant and Estimator.
- REQ-1141 [event] When staff tap "Make quotation", the system shall create draft Q-YYYY-NNNN v1 from the family's chosen designs, rooms in scope and applied measurements.
- REQ-1142 [unwanted] If the family has no chosen design, then the system shall refuse with "Choose a design first".
- REQ-1143 [always] The system shall show each line as room · item · basis · quantity · rate · amount.
- REQ-1144 [always] The system shall compute line quantities from the item kind's basis and the room's applied measurements.
- REQ-1145 [state] While a room has no applied measurement, the system shall use the plan size and label its lines "Not measured yet".
- REQ-1146 [always] The system shall price retained items at ₹0.
- REQ-1147 [always] The system shall leave out switched-off items and out-of-scope rooms.
- REQ-1148 [always] The system shall show subtotal, discount, taxable amount, GST and total, with GST added on top after discount.
- REQ-1149 [event] When the Owner or Estimator changes a line rate, the system shall require a reason and record it on the line.
- REQ-1150 [event] When a consultant edits a quantity, the system shall record the old and new value on the line.
- REQ-1151 [unwanted] If a discount exceeds the subtotal, then the system shall refuse with "Discount cannot exceed the subtotal".
- REQ-1152 [event] When staff tap "Send", the system shall freeze that version so its lines, rates and totals never change.
- REQ-1153 [event] When staff edit a sent quotation, the system shall create the next version (v2, v3 …) and leave the sent one intact.
- REQ-1154 [event] When sales staff tap "Download PDF", the system shall produce a quotation PDF with studio details, family, home, lines, totals, GST and terms.
- REQ-1155 [always] The system shall keep internal band, confidence and override reasons off the PDF.
- REQ-1156 [event] When the Owner or a Consultant taps "Use as deal value" on a version, the system shall set the family deal's value, discount and GST from that version.
- REQ-1157 [unwanted] If the deal already has receipts, then the system shall ask "Deal has payments — update the value?" before changing it, keeping receipts unchanged.
- REQ-1158 [always] The system shall log quotation create, send, new version and use-as-deal on the family Timeline, visible to money roles only.
- REQ-1159 [unwanted] If a Designer, Front desk user or signed-out user calls a quotation API, then the system shall refuse with 403 (signed-out 401).
- REQ-1160 [always] The system shall keep quotations off Present, TV, share links and selection PDFs.
- REQ-1161 [always] The system shall leave existing deals, receipts, agreements, estimates and the rate book unchanged until staff act.

## Quality
```
Q-1140 Tag: Money.Correctness
       Scale: ₹ difference between quotation total and an independent recomputation (Σ qty×rate − discount + GST)
       Meter: pytest over 3 families × all levels
       Must: 0
       Plan: 0
Q-1141 Tag: Money.Privacy
       Scale: non-money-role or public responses containing quotation amounts
       Meter: API sweep of all quotation + Present/TV/share endpoints as Designer, Front desk, signed-out
       Must: 0
       Plan: 0
Q-1142 Tag: Versions.Integrity
       Scale: changed fields on a sent version after later edits
       Meter: pytest snapshot compare
       Must: 0
       Plan: 0
Q-1143 Tag: Speed
       Scale: seconds from "Make quotation" to lines shown (3 BHK)
       Meter: browser check, 3 trials
       Must: 5
       Plan: 2 (estimate)
Q-1144 Tag: Clarity
       Scale: minutes for a consultant to make, adjust and download a quotation unaided
       Meter: human
       Must: 10
       Plan: 4 (estimate)
Q-1145 Tag: PDF.Look
       Scale: PDF pages with clipped text, overlapping columns or missing ₹ symbols
       Meter: render the PDF to images and review them by eye
       Must: 0
       Plan: 0
```
