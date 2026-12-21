# VB1 tester facts (pocket 25)

Logins: see /app/memory/test_credentials.md. All seeded accounts use the same password.
- Owner: owner@vvinterio.test
- Front desk (Vibe search shows names and masked phones only): frontdesk@vvinterio.test

## Where things are
- **Vibe Board**: open a meeting, go to the InDesign chapter. "Vibe Board" is its only sub-tab, e.g. `/vv/meet/<session>?chapter=indesign`.
- **Old sub-tabs** (Designs / Inspiration / Home Vibe / Room by Room / Colours): Studio → Settings → InDesign view → "Old InDesign sub-tabs: Hidden / Shown" (Owner only). They are hidden, never deleted.
- **Vibe search**: Studio → Image library → Vibe search, at `/studio/vibe-search`.
- **TV**: `/tv`, paired with the meeting's 6-digit code (⋯ → Show on TV). The TV follows the Vibe Board rows, the Show All page and the open board, and shows the "<room> now uses <vibe>" message.

## Boards
- **Japandi, MB-010**: the vibe for the UI journeys. It has Living, Master bedroom and Dining room boards.
  - It is in the "For your whole home" row and the Minimal & calm row.
  - It has its own crops and seen products under "In this board" (e.g. Taupe sofa, Cane lounge chair).
- **Flagged board, MB-089** (item list doesn't match the picture): its seen products are under "In this board", its listed items under "Also in this vibe", with a note.
- **Palette, M01**: colours only. "Use these colours" saves a colour choice that never replaces a room's board products.
- **Moonlight, UVB1M**: a test-only fixture board. It is never on the Vibe Board.
- **Counts are live, never hard-coded.** Preview today: 101 vibes (41 Inspirational + 60 palettes), 198 room boards, 83 duplicates collapsed. Rows: For your whole home 26 · Indian & heritage 20 · Minimal & calm 8 · Modern 9 · Luxe 4 · Colour palettes 60.

## Fixtures
Standing fixture `e1_tests/uitest_vb1_fixture.py`. It is idempotent; `--reset` recreates it and `--drop` removes it. IDs are in `vb1/fixture.json`.
- **Moonlight whole-home fixture**: family `82dde0b114c9`, session `cdb6885d6d01`.
  - Rooms: Living room, Dining, Master bedroom, Bedroom 2, Guest bedroom.
  - Moonlight is the Whole home vibe, chosen through VB1 (planner `vb1`).
- **3-beds fixture**: family `f48f21905951`, session `d8a6dc7f8548`.
  - Moonlight is the Whole home vibe.
  - "uitest Hearted bed 1 / 2 / 3" are hearted in Master bedroom / Bedroom 2 / Guest bedroom.

## Answer key (Moonlight, Whole home)
- Living room: sofa, pendant, rug.
- Dining: dining table, pendant, rug.
- Each bedroom: bed, bedside table, pendant, rug.
- **3-beds fixture**: each bedroom shows its own hearted bed, labelled "You chose ♥" and "replaces Moonlight upholstered bed". Everything else stays Moonlight.

## Rules worth checking
- A vibe or heart made before VB1 is read with the exact pre-VB1 SEL1 rules. A room moves to the VB1 planner only through a new "Use this vibe" choice for that room.
  - Proof: `vb1/legacy_plan_diff.json` shows 72 of 72 families byte-identical and 0 newly "changed since vN".
- A whole board or room picture never stands in for a product.
- A library look-alike is marked `ai_lookalike` internally. Customers see "From the vibe", never "In this board".
- A seen product has a descriptive name ("Taupe sofa"), or just its category when it has no tags. Its caption is "Seen in this board".
- No prices anywhere: Vibe Board, detail, Heart, Summary, book or TV.
