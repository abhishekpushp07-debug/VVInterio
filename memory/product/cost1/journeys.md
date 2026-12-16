# COST1 journeys

- id: JRN-770
  steps: Consultant opens a tscheck family with a chosen design and measured rooms → Quotation → Make quotation.
  expected: A draft Q-YYYY-NNNN v1 shows lines grouped by room with basis, quantity, rate and amount, plus subtotal, discount, taxable, GST and total.
- id: JRN-771
  steps: Check a wardrobe line and a TV unit line against the room's measured size.
  expected: The wardrobe is in sq ft (length × height), the TV unit in rft, and the bed in nos. The quantities match the measurements.
- id: JRN-772
  steps: Make a quotation for a family with one room not measured.
  expected: That room's lines say "Not measured yet" and use the plan size.
- id: JRN-773
  steps: Make a quotation for a family with no chosen design.
  expected: "Choose a design first", and no quotation is created.
- id: JRN-774
  steps: In the source family, one item is retained and one is switched off.
  expected: The retained line shows ₹0. The switched-off item is absent.
- id: JRN-775
  steps: Owner changes a line rate without a reason, then with a reason.
  expected: Without a reason it is refused. With a reason the amount and totals update, and the reason is stored.
- id: JRN-776
  steps: Enter a discount larger than the subtotal.
  expected: "Discount cannot exceed the subtotal", and the totals are unchanged.
- id: JRN-777
  steps: Recompute the total by hand (Σ qty × rate − discount, then GST on top).
  expected: It equals the shown total to the paisa.
- id: JRN-778
  steps: Send v1, then edit a quantity.
  expected: v2 is created with the edit. v1 is unchanged and still downloadable.
- id: JRN-779
  steps: Download the PDF of v1.
  expected: The PDF shows studio details, family, home, lines, totals, GST and terms. There is no band, confidence or override reason, and no clipped text.
- id: JRN-780
  steps: Owner taps "Use as deal value" on v2 for a family with no receipts.
  expected: The deal value, discount and GST match v2, and the Timeline shows the change.
- id: JRN-781
  steps: Use as deal value for a family whose deal already has a receipt.
  expected: The confirm "Deal has payments — update the value?" appears. After confirming, the receipts are unchanged.
- id: JRN-782
  steps: Designer and Front desk open the family profile and call the quotation APIs; a signed-out user calls them too.
  expected: There is no Quotation tab. The APIs return 403, or 401 signed out.
- id: JRN-783
  steps: Open Present, the TV view and a share link for that family.
  expected: No quotation amount, rate or Q-number appears anywhere.
- id: JRN-784
  steps: Compare existing deals, receipts, agreements, estimates and the rate book before and after.
  expected: 0 changed, except the deal deliberately updated in JRN-780/781 on tscheck families.
