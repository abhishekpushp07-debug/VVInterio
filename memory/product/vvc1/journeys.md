# VVC1 journeys (all earlier journeys stay valid)

- JRN-1561 · steps: Front desk opens VV → Customers → Add customer, enters "Sharma family", primary phone, 2 members → Save · expected: profile opens inside the red VV shell; listed in Customers.
- JRN-1562 · steps: add another customer with the same phone · expected: "This phone belongs to Sharma family (Veena Vatika)" with Open; no duplicate.
- JRN-1563 · steps: profile → Connect flat → Olive → 116 · expected: flat shown on the profile; the Olive tower flat dialog for 116 shows "Sharma family · Open profile".
- JRN-1564 · steps: connect Olive 116 to a second family as Front desk, then as Sales Manager · expected: Front desk can't move; Sales Manager sees "Olive 116 belongs to Sharma family — Move here?", moves, Undo restores.
- JRN-1565 · steps: connect a second flat (Pearl 202) to Sharma, then unlink it · expected: 2 flats; unlink shows "Unlinked · Undo".
- JRN-1566 · steps: add a note, a call log entry, change stage Lead → Visit booked · expected: saved with author/time; stage logged.
- JRN-1567 · steps: upload an attachment (PDF/photo) · expected: stored in storage, opens inline.
- JRN-1568 · steps: open the Olive flat dialog for a flat with no family · expected: "Connect customer" opens Add with the flat prefilled.
- JRN-1569 · steps: open the main Families list · expected: VV families hidden; note "<n> Veena Vatika customers are managed in Veena Vatika → Customers"; non-VV families unchanged.
- JRN-1570 · steps: open the old family URL of a VV family · expected: redirects into VV → Customers → profile.
- JRN-1571 · steps: Owner moves an existing non-VV fixture family into VV, then Undo · expected: it appears in VV Customers and disappears from the main list; Undo reverts.
- JRN-1572 · steps: delete a family with a confirmed version; delete one without · expected: first refused "Has a confirmed book — archive instead"; second soft-deleted with Undo.
- JRN-1573 · steps: Estimator opens Customers · expected: view only, no add/edit/move.
- JRN-1574 · steps: search by phone, name and flat code; filter tower Olive + stage Lead · expected: correct results and counts.
- JRN-1575 · steps: open Customers and a profile at 390 and 1024 px · expected: no overlap, targets ≥ 44 px, no prices.
- JRN-1576 · steps (FIX1 carry-over) · expected: in a browser, dark-mode success/warning/error toasts are readable (≥ 4.5:1); Mark ready → Back to In progress; Delete → Undo; GLB upload ticks 3D.
