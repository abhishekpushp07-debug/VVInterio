# IND2 journeys (earlier journeys stay valid unless listed in superseded)

superseded: any CARD1/PRE3 journey asserting the card-grid InDesign as the default view or the "Classic view (staff)" toggle; any journey asserting raw pool pictures in InDesign → Inspiration; the audit1 state "VV flat InDesign shows 'no flat type yet'".

- JRN-1608 · steps: open Present → InDesign for a VV flat and for an older family · expected: classic tabs Designs · Inspiration · Home Vibe · Room by Room · Colours with content; no "Classic view (staff)" toggle; no "no flat type yet" for the VV flat.
- JRN-1609 · steps: Owner sets InDesign view to "Cards" in Studio → Settings, opens Present, then sets it back · expected: card grid appears; after resetting, classic is back; no hearts lost.
- JRN-1610 · steps: open Designs on the older-family fixture and the VV fixture · expected: every cover is a render or a board collage; 0 duplicate cover assets on the page; no fit reference picture (egg chair etc.) used as a cover.
- JRN-1611 · steps: open InDesign → Inspiration · expected: only curated mood/inspiration boards; 0 raw pool pictures (e.g. "a kitchen with a refrigerator…").
- JRN-1612 · steps: open Inspiration → World of Aesthetics · expected: categorised pool pictures appear under their category aisle; nothing duplicated.
- JRN-1613 · steps: on a design, tap ♥ → tap "Master bedroom" · expected: saved in 2 taps; ♥ filled with a "Master bedroom" chip; Undo toast; Undo empties it.
- JRN-1614 · steps: heart a second board · expected: picker preselects Master bedroom (last room).
- JRN-1615 · steps: on Home Vibe tap ♥ · expected: Whole home preselected; saved as a Whole home vibe.
- JRN-1616 · steps: on Colours heart a palette for Living room · expected: saved to Living room.
- JRN-1617 · steps: after hearting design, board, vibe, palette, open the hub / Choose items, Your picks and Summary · expected: all 4 appear under their room / Whole home.
- JRN-1618 · steps: open an older family that had Love and Maybe reactions · expected: Love shows filled ♥ on the same item; Maybe shows a "Maybe" tag; DB records unchanged.
- JRN-1619 · steps: make saving fail (backend refuses) · expected: "Couldn't save — try again"; ♥ stays unfilled.
- JRN-1620 · steps: Studio model page → InDesign type · expected: auto-guessed (e.g. "3 BHK" for 3 bedrooms); change it; Present InDesign follows the new type.
- JRN-1621 · steps: open a board's large viewer and press → 10 times · expected: each warm step ≤ 150 ms; images never stretched.
- JRN-1622 · steps: with a TV paired, change InDesign tab, open a board, heart it · expected: TV mirrors within 2 s; no prices on tablet or TV.
- JRN-1623 · steps: GAL1 Your home at 1024 and 1280 · expected: player ≥ 82% of the first-screen height.
- JRN-1624 · steps: gallery reader with production mode simulated and GAL1_ALLOW_LOOPBACK=1, import a 127.0.0.1 link · expected: refused with "Couldn't read photos from this link — add photos manually" (interpreted).
- JRN-1625 · steps: pair a TV to a family with nothing to show · expected: TV reads "<Family> · Waiting for the presentation" (interpreted).
- JRN-1626 · steps: an older family's Your home, Choose, Summary, book · expected: unchanged apart from the InDesign view and ♥.
