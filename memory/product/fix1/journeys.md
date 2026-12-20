# FIX1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: MOD1 journeys asserting that Confirm requires ≥ 3 patterns in every space and ≥ 10 products per category (these are now advice), and the "Draft"/"Confirmed" status words (now "In progress"/"Ready").

- JRN-1544 · steps: Owner creates a model from a flat, taps "Add 8 spaces", adds walkthrough/gallery/2D/3D, 2 patterns in Living room, 3 sofas · expected: top banner "Still to add": "Living room: add 1 more pattern", "Dining: add 3 patterns", "Living room · Sofa: add 7 more products"…; each has "Go".
- JRN-1545 · steps: tap "Go" on "Living room · Sofa: add 7 more products" · expected: scrolls to the Sofa category and highlights it.
- JRN-1546 · steps: tap "Mark ready" · expected: status "Ready (n gaps)"; gaps stay listed as advice; Present works.
- JRN-1547 · steps: on a model with no spaces tap "Mark ready" · expected: "Add at least one space first" with Go; stays In progress.
- JRN-1548 · steps: Owner taps "Back to In progress" · expected: status In progress.
- JRN-1549 · steps: open a new model · expected: suggested chips are outlines; "Spaces 0"; after "Add 8 spaces" chips are solid and "Spaces 8".
- JRN-1550 · steps: edit a space size and a pattern name · expected: "Saved ✓ <time>"; after reload the values are there. With the network blocked → "Not saved — Retry", value kept.
- JRN-1551 · steps: a pattern row → Edit, Archive, Delete visible; Delete → "Deleted · Undo" → Undo · expected: item back; Delete again → restorable from Archive.
- JRN-1552 · steps: Delete a product hearted by a fixture family · expected: "Used by 1 family — archive instead"; nothing deleted.
- JRN-1553 · steps: Delete a model used only by its own source flat · expected: deleted (with confirm); a model used by a family → refuse with archive advice.
- JRN-1554 · steps: upload the fixture catalogue PDF (text pages, scanned pages, sizes like Ø18×H32, codes) · expected: ≥ 90% products found, scanned pages split into product crops, no whole-page pictures from text-only pages, sizes/codes filled, names from captions; per-page status with "Re-read page".
- JRN-1555 · steps: PDF AI with a simulated key-budget failure, provider error and cap · expected: the matching plain sentence each time; cap counts only real spend.
- JRN-1556 · steps: Owner turns `pdf2` OFF, taps "Improve with AI" · expected: "AI is switched off by the Owner"; no call.
- JRN-1557 · steps: Owner opens Studio → Settings → AI; Consultant tries the same · expected: Owner sees every paid feature (incl. pdf2, hj) with switch, cap, month spend, last 20 calls; Consultant 403 / hidden.
- JRN-1558 · steps: upload a GLB 3D plan to a model · expected: accepted (≤ 50 MB), checklist ticks 3D plan.
- JRN-1559 · steps: trigger success, warning and error toasts in light mode and dark mode · expected: all readable, contrast ≥ 4.5:1, solid surfaces; no white-on-white.
- JRN-1560 · steps: query families named "TEST tscheck…" · expected: 0 left; real family count unchanged.
