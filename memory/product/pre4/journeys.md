# PRE4 journeys (earlier journeys stay valid unless listed in superseded)

superseded: JRN-1435 (Inspirational and WoA "unchanged"): they now show CARD1 cards that can be hearted.

- JRN-1439 · steps: fixture flat A → Inspiration → Inspirational · expected: CARD1 cards grouped by category; "Pool" and "From Pearl · Model P" labels; none of flat A's own patterns/products appear.
- JRN-1440 · steps: open World of Aesthetics · expected: existing boards/pictures as CARD1 cards labelled "World of Aesthetics".
- JRN-1441 · steps: ♥ a "From Pearl" sofa → sheet shows Living room on and category "Sofa" prefilled → Save · expected: chip "♥ Living room"; Specific → Living room → Sofa shows it as the pick; progress counts it.
- JRN-1442 · steps: ♥ a pool picture with no category · expected: Save disabled until a category is chosen; then saved with that category.
- JRN-1443 · steps: ♥ another sofa from Pool for Living room · expected: "Replaced · Undo"; Undo within 10 s restores the Pearl sofa exactly.
- JRN-1444 · steps: ♥ a WoA board → "Use as room look" for Bedroom 2; ♥ another → "Whole home" · expected: chips "♥ Bedroom 2 · Look" and "♥ Whole home".
- JRN-1445 · steps: open Choose items and Summary · expected: these picks listed under their rooms with source labels; no prices.
- JRN-1446 · steps: turn on room filter "Kitchen" and category toggle "Wardrobe" · expected: only matching cards, with a count; empty → "Nothing here yet".
- JRN-1447 · steps: look at the first 12 cards with no filter · expected: mostly items for flat A's spaces and its chosen pattern's style.
- JRN-1448 · steps: the same image exists in Pearl and Orion models (fixture) · expected: it appears once.
- JRN-1449 · steps: scroll a 300-item category, tap "Show all (n)" · expected: 12 first, rest load smoothly.
- JRN-1450 · steps: with TV paired, switch to Inspirational, filter Kitchen, open a card · expected: TV mirrors each within 2 s; shows labels but no family, flat code, price or staff hints.
- JRN-1451 · steps: Owner opens Studio → Veena Vatika → Coverage · expected: per tower and model: total, used by flats, shown in Inspirational. Consultant gets 403 and doesn't see it.
- JRN-1452 · steps: open an existing real family that had pool/WoA hearts · expected: same hearts show with rooms or "Whole home"; count unchanged.
- JRN-1453 · steps: Owner opens Asset sync → Where files landed · expected: env `local` test uploads hidden by default; "Show test files" reveals them.
- JRN-1454 · steps: drop the PRE4 fixture · expected: its Supabase files and records are gone; real trial rows untouched.
- JRN-1455 · steps: heart, replace, undo once each · expected: 3 audit entries with who, family, item, room, time.
- JRN-1456 · steps: open Inspirational and WoA at 390, 1024 and TV · expected: no overlaps or sideways scroll; targets ≥ 44 px.
