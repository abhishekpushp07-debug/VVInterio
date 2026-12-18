# PRE3 journeys (earlier journeys stay valid unless listed in superseded)

superseded: earlier journeys asserting the old layout of the Inspiration chapter's top level (it now opens on the "Pattern · Specific · Inspirational · World of Aesthetics" toggle bar). Inspirational and World of Aesthetics content journeys stay valid.

- JRN-1418 · steps: open Present for fixture flat A → Inspiration · expected: toggle bar "Pattern · Specific · Inspirational · World of Aesthetics", Pattern selected; space chips in the model's order.
- JRN-1419 · steps: Pattern → tap Living room · expected: its 3–10 pattern cards (CARD1 card: image, ⓘ, ♥); the In-walkthrough one shows "Default"; chip shows "Default".
- JRN-1420 · steps: heart a pattern with Auto-advance ON · expected: chip "♥ Living room", space chip "✓", after ~0.6 s the next space without a pattern opens.
- JRN-1421 · steps: heart a second Living room pattern · expected: "Replaced · Undo"; Undo within 10 s restores the first.
- JRN-1422 · steps: turn Auto-advance OFF, heart a pattern · expected: stays on the same space.
- JRN-1423 · steps: Specific → Living room · expected: chosen pattern small on top; one row per category (e.g. Sofa, Cushions) with compact cards; progress "0/<n>".
- JRN-1424 · steps: heart a sofa, then another sofa · expected: "Replaced · Undo", only the latest kept; progress "1/<n>".
- JRN-1425 · steps: heart two cushions (allow several) · expected: both kept with ♥ chips.
- JRN-1426 · steps: heart a product, turn on "Also use in… Dining", Save · expected: chip "♥ Living room +1"; Dining's same category shows it hearted.
- JRN-1427 · steps: minimise the Sofa row, then maximise · expected: only that row collapses/expands; others unchanged.
- JRN-1428 · steps: in a 100-product category, scroll the row, tap "Show all (100)" · expected: first 12 at once, more load smoothly, all 100 reachable; no price anywhere.
- JRN-1429 · steps: turn on "Hearted only" · expected: each row shows only hearted cards; empty rows show "Nothing hearted yet".
- JRN-1430 · steps: open a space with no patterns / a category with no products · expected: "Nothing here yet"; staff hint "Add in Studio → Veena Vatika" on tablet only, not on TV.
- JRN-1431 · steps: open Present for flat B on a different model · expected: only B's model/tower/project items; none of A's model items or A's hearts.
- JRN-1432 · steps: open Present for an older (non-VV) family flat → Inspiration · expected: existing Inspiration content with "Patterns for this home are coming soon"; nothing broken.
- JRN-1433 · steps: with a TV paired, switch Pattern/Specific, change space, open a card · expected: TV mirrors each within 2 s; no staff hints or controls.
- JRN-1434 · steps: after hearting patterns and products, open Choose items and Summary · expected: every heart listed under its space/category.
- JRN-1435 · steps: open Inspirational and World of Aesthetics · expected: same content as before this phase.
- JRN-1436 · steps: an item that was hearted, then archived in Studio · expected: not offered as a card; the existing heart stays with "No longer available".
- JRN-1437 · steps: tap ⓘ on the fixture item with no details · expected: "No details yet".
- JRN-1438 · steps: open Pattern and Specific at 390 px, 1024 px and TV size · expected: no overlaps or sideways scroll; ♥/ⓘ ≥ 44 px.
