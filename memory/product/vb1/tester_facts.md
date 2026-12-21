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
- **Flagged boards** (item list doesn't match the picture): 96 of the 198 room boards.
  - **74 have seen products.** These go under "In this board", the listed items go under "Also in this vibe", and a note says the seen pieces are above. Example: MB-004 (Scandinavian · Kitchen).
  - **22 have none.** The board reader found nothing in their picture, e.g. MB-089, MB-023, MB-038. They show only "Also in this vibe", with the note "This board's list doesn't match its picture; pieces are shown as listed."
- **Palette, M01**: colours only. "Use these colours" saves a colour choice that never replaces a room's board products.
- **Moonlight, UVB1M**: a test-only fixture board. It is never on the Vibe Board.
- **Counts are live, never hard-coded.** Preview today: 101 vibes (41 Inspirational + 60 palettes) and 83 duplicates collapsed.
  - **Room boards: 258 vs 198.** `/api/vb1/boards` → `room_boards` = **258** counts every board in every vibe. That is the 198 Inspirational room boards left after removing duplicates, plus the 60 palettes (one colour board each).
  - The 198 is the Inspirational-only figure used for the picture-rate audit.
  - The Inspirational tab itself shows 281 boards, which is 198 plus 83 duplicates. Rows: For your whole home 26 · Indian & heritage 20 · Minimal & calm 8 · Modern 9 · Luxe 4 · Colour palettes 60.

## Fixtures
Standing fixture: `e1_tests/uitest_vb1_fixture.py`, with IDs in `vb1/fixture.json`.
- **A plain run restores it to its clean state and keeps the same IDs.** It removes any extra VB1 choices, hearts, unticks and room-plan edits that tests added. Each meeting goes back to InDesign → Vibe Board.
- `--reset` rebuilds it with new IDs, and `--drop` removes it.

Fixtures:
- **Moonlight whole-home fixture**: family `83932600f4d6`, session `2a030eed3feb`.
  - Rooms: Living room, Dining, Master bedroom, Bedroom 2, Guest bedroom.
  - Moonlight is the Whole home vibe, chosen through VB1 (planner `vb1`).
  - **Untick check:** the Moonlight **Living room** plan has a rug ("Moonlight jute rug"). Untick it there and it stays in the other rooms.
- **3-beds fixture**: family `667dc20ec447`, session `c16686cd82ab`.
  - Moonlight is the Whole home vibe.
  - "uitest Hearted bed 1 / 2 / 3" are hearted in Master bedroom / Bedroom 2 / Guest bedroom.

## TV in one browser (pair by API)
1. Sign in as staff on page 1 and open the meeting, e.g. `/vv/meet/2a030eed3feb?chapter=indesign`.
2. Get the 6-digit code with a POST to `/api/present/<session>/tv`, using the page's own cookies. In Playwright: `await page.request.post(BASE + "/api/present/2a030eed3feb/tv")` → `{"code": "065343", "minutes": 10}`. The code is valid for 10 minutes.
3. Open a second page in the same browser context (`page.context.new_page()`) at `BASE + "/tv"`. Click `[data-testid="tv-code-input"] input` and type the 6 digits; it pairs by itself.
4. The TV now shows `[data-testid="tv-vb-rows"]`. Open a board on page 1 and the TV shows `[data-testid="tv-vb-board"]`. Show All shows `[data-testid="tv-vb-showall-grid"]`. "Use this vibe" adds `[data-testid="tv-vb-toast"]` ("<room> now uses <vibe>").
5. Optional, without the code screen: POST `/api/public/tv/claim {"code": …}` → `{"token": …}`. Then set `localStorage['vv_tv_token']` on the TV page and reload.

End the pairing with `/api/present/<session>/tv/end`. No helper endpoint is needed; the normal staff API is enough. Checked on 21 Dec with a screenshot.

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
