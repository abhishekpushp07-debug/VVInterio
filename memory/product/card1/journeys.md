# CARD1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: any earlier journey asserting the staff label "Move to…" in Present (now "Re-file (staff)"); any earlier journey asserting a text block on InDesign cards.

- JRN-1403 · steps: open Present for a fixture family → InDesign → each of Designs, Inspiration, Home Vibe, Room by Room, Colours · expected: every item is an image card with ⓘ and ♥; no text block; no price anywhere.
- JRN-1404 · steps: tap a card image, swipe/press → twice, press Esc · expected: opens large at full quality (not stretched), moves to the next 2 items of the same list, closes back to the same scroll position.
- JRN-1405 · steps: tap ⓘ on an item with size and material, then on one with none · expected: first shows name, room, W×D×H in ft-in and m, material, notes, source; second shows "No details yet".
- JRN-1406 · steps: in Room by Room → Living room, tap ♥ on a board, turn on "Dining" in "Also use in…", Save · expected: card shows filled ♥ and "Living room +1"; selections saved for Living room and Dining.
- JRN-1407 · steps: in Home Vibe, ♥ a vibe, turn on "Whole home", Save · expected: chip "Whole home"; one whole-home selection saved.
- JRN-1408 · steps: ♥ a pattern for Living room, then ♥ another pattern for Living room (fixture/API) · expected: toast "Replaced · Undo"; only the second is selected; Undo within 10 s restores the first exactly.
- JRN-1409 · steps: ♥ two products in a normal category, then two in an "allow several" category (fixture/API) · expected: normal keeps only the latest ("Replaced · Undo"); allow-several keeps both.
- JRN-1410 · steps: un-heart a card selected for 2 rooms · expected: ♥ empty, chip gone, both its selections removed, other selections unchanged.
- JRN-1411 · steps: open a space with nothing hearted · expected: the "In walkthrough" item shows a "Default" chip.
- JRN-1412 · steps: Save while the network fails (test) · expected: sheet stays open with "Couldn't save — try again"; nothing changed.
- JRN-1413 · steps: open an existing family that had hearts before this phase (e.g. BOOK1 fixture 7211078ba654) · expected: same items show ♥ with their saved rooms (or "Whole home"); count equal to before; book and share token iUFCyTjSnL9tFYaOJQ6uLMTIKDFyiPBk show the same loved items.
- JRN-1414 · steps: with a TV paired, heart/un-heart an item · expected: TV shows the new ♥ state within 2 s; no staff controls on TV.
- JRN-1415 · steps: as staff, open an item's staff menu · expected: label "Re-file (staff)"; hidden on TV and share.
- JRN-1416 · steps: family A hearts an item; open family B on another flat · expected: B shows no ♥ from A; API for B returns none of A's selections.
- JRN-1417 · steps: open each sub-tab at 390 px and on TV size · expected: no overlaps, ♥/ⓘ targets ≥ 44 px, sheet fits the screen.
