# INSP5 journeys (earlier journeys stay valid unless listed in superseded)

superseded: any PRE3/PRE4 journey asserting the old grid column counts (Pattern 5 columns / Specific 6–8 columns at desktop) or the native filter dropdowns.

- JRN-1627 · steps: Present → Inspiration → Pattern at 1280, 1024 and 390 · expected: cards ≥ 460 px at 1280 (2 columns at 1024–1599, 1 on phone); images sharp, never stretched.
- JRN-1628 · steps: Specific at 1280, 1024 and 390 · expected: cards ≥ 286 px at 1280 (4 columns), 3 at 1024, 2 on phone.
- JRN-1629 · steps: Inspirational and World of Aesthetics at 1280 · expected: cards ≥ 286 px; no stretched images.
- JRN-1630 · steps: open a Pattern viewer, press → 10 times, then ← 10 times; repeat 3 runs; do the same in Specific, WoA, an InDesign board and the GAL1 gallery · expected: every warm step ≤ 120 ms (must ≤ 200), no blank frame.
- JRN-1631 · steps: open Inspiration fresh and scroll down · expected: skeletons the size of the final cards; layout shift ≤ 0.02; only visible rows + one screen ahead downloaded; thumbnails (not originals) on cards.
- JRN-1632 · steps: a card whose image is missing · expected: a neutral placeholder with the title, no broken-image icon.
- JRN-1633 · steps: WoA → scroll · expected: aisles in order Sofas, Chairs, Tables, Beds, Wardrobes, Storage, Lighting, Decor, Rugs, Curtains, Others; "Sofa" and "Sofas & Sectionals" are one aisle; chips stay stuck under the chapter bar; tapping "Lighting" scrolls to Lighting.
- JRN-1634 · steps: change a filter · expected: the app's glass dropdown opens (not the browser's native list); the filter works.
- JRN-1635 · steps: ♥ a WoA item for Master bedroom, then open the hub and Summary · expected: it shows under Master bedroom; Undo removes it.
- JRN-1636 · steps: heart 2 patterns for the same room; heart 2 products of one category without "Allow several"; switch "Hearted only" · expected: one-per-room / one-per-category replacement with Undo as before; Hearted only shows just the hearted; room progress counts update.
- JRN-1637 · steps: with a TV paired, open Inspiration and step a viewer · expected: TV shows the larger grid and the same item within 2 s; no prices on tablet or TV.
- JRN-1638 · steps: open a room with no patterns and a category with no items · expected: "No patterns for this room yet" / "No items in this category yet".
- JRN-1639 · steps: an older (non-VV) family's Inspiration · expected: same content and hearts as before; only sizes and speed changed.
- JRN-1640 · steps: run `uitest_ind2_fixture.make('<new name>')` twice with the VV project present · expected: both runs build an older family and a VV customer with a session, no 409 / duplicate-phone errors.
