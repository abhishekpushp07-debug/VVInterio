# IND4 · tester facts — InDesign "Home ♥" custom boards per space (replaces IND3)

## IND3
- **UI removed:** the "InDesigns for this flat" section and the "Made for your flat" blocks are gone. The IND3 backend sits behind a switch, OFF (`GET /api/vv/ind3/settings` → `{"on": false}`).
- **Data:** 0 non-test IND3 InDesigns existed, so 0 were converted to boards (`ind4.convert_ind3()` → 0). The IND3 fixture and tests were dropped.

## Staff — "Upload custom InDesigns" (VV model page `/vv/models/<mid>`, `ind4-section`)
- Every model space is listed (`ind4-space-<name>`) with its boards and `n / 20` (`ind4-count-<name>`). Each space has **From PDF** (`ind4-pdf-<name>`) and **Add pictures** (`ind4-add-<name>`; JPG / PNG / WebP, many at once, ≤ 25 MB, exact duplicates skipped, HEIC refused).
- **20 per space:** a bigger batch adds up to 20 and reports "20 boards is the limit for a space — N not added". A full space shows `ind4-full-<name>` instead of the buttons.
- **From PDF** reuses the existing shared cutter with nothing new: **pdf1** (job worker: page render, embedded picture cutting, built-in OCR, progress, retry, 30-day expiry) plus **pdf2** (VV model place, new target `"boards"`) plus the existing review page **VvPdf.jsx / pdfParts.jsx / pdfPage.jsx** at `/vv/pdfs/<job>`. That page keeps its select all / page ranges / Needs review / Re-read page / Show page / name edit / crop / "Improve with AI" (paid, pdf2 cap, only when tapped) / space picker.
  - For boards, **whole pages** (`kind "page"`) can be ticked as well as cut pictures. The button reads "Add N as boards". Boards are added in page order.
  - Not used for boards: the product category picker and "Sort into categories" — boards have no category.
- **Board card → details sheet** (`ind4-details`): Name, Move to another space (refused when that space has 20), Replace picture, Archive, Show on flats (hide per flat). Arrows reorder. Every change toasts Undo, and History also has Undo for 30 days. **The sheet closes as the action fires, so the toast's Undo is clickable.** Archived boards sit under the space with Restore (keeps the 20 limit).
- **Roles:** Owner and Designer edit. Front desk and Consultant/Estimator are read-only: `can_edit=false`, and writes return 403.

## Meeting — InDesign chapter
- **Tabs:** "Home ♥" (`p2-sub-home`) and "World of Vibes" (`p2-sub-vibeboard`, the Vibe Board unchanged). Home ♥ appears and opens by default only when the flat has boards. A flat with none shows World of Vibes only.
- **Home ♥ layout** (`p2-home`): spaces run down the page in model order (`hb-space-<name>`); each space is a horizontal row of its boards (`hb-row-<name>`, cards `hb-card-<id>`, ♥ `hb-heart-<id>` preset to that space). Spaces with 0 boards are hidden.
- **Board viewer** (`hb-detail`): the same sheet and the same picture box as the Vibe Board viewer (contain, max-h 78vh), measured equal — 620 × 624 px at 1280 and 738 × 842 px at 1920.
  - Tools: ‹ Back, ♥ (+ NOTE2 "Add note" once hearted), Previous / Next within the space (also ← → keys), Zoom · full screen (the shared viewer, mirrored to the TV), and the TV follows the open board (`tv-home-board`). The TV shows the rows when no board is open (`tv-home`).
  - Hidden, because a board has no data for them: Use this vibe, palette swatches, looks, rooms, "In this board" products, Also in this vibe, story.
- **Hearts:** standard card1 hearts with `kind "design"`, key `hboard:<id>`, source "Home ♥". **Many per space, no picker:** the board ♥ saves straight to the board's own space, and the popover only offers Remove and the note. The server also forces a board heart to its own space, even when sent as Whole home. The one-look-per-room rule is unchanged for every other kind.
  - They flow through Heart / Summary / Confirm (sel_sig) / version / New design book. In the book, the room's hero is its most recently hearted board, and the other boards appear in that room's details pages.

## COPY1
- **Tree and columns:** boards copy by space name. The Choose tree shows "Home ♥ boards" rows (`copy-tree-cat-<space>-boards`), and the preview and history have a "boards" column.
- **Rules:** files are reused (same asset ids). Skip / Replace / Add alongside apply. A space never goes past 20: extras are skipped and named (`copy-limited-<target>`). Undo for 30 days.

## Fixture (test only)
- `python e1_tests/uitest_ind4_fixture.py` (`--drop`). Ids are in `memory/product/ind4/fixture.json`; a re-run replaces them.
  - Current: model bd3532642e8d.
  - Family A (flat 103) `/present/2c711e8374c4`. Family B (flat 104, same model) `/present/b382c5bfe925`.
  - **Family C, 0 boards** (JRN-2150): flat 105, own model d848ac2557d0, same 8 spaces, family 28d6d9e64cc0, `/present/cc65c57bfc84`. Its InDesign chapter shows World of Vibes only.
  - Tester residue was removed by the re-make (archived Study boards, old PDF jobs). Only the fixture's own PDF job `pdf-0afc4e3dedbf` remains.
- `memory/product/ind4/fixture_boards.pdf` is a real 6-page PDF made of 8 approved Vibe Board posters: 4 one-up pages and 2 two-up pages.
  - The cutter found 8 pictures plus 6 page renders.
  - Boards: Living room 4 and Master bedroom 3 (cut pictures), Kitchen 2 (whole pages).

## Tests
- `pytest -n 0 e1_tests/test_tscheck_ind4.py` — 8 passed (adds: 0-board flat → no Home ♥; many board hearts per space incl. a Whole-home attempt → all under the space in Heart / version, book hero = latest board, others in the room's section).
- Covers: PDF → boards in page order, roles, upload rules + 20 limit, name / order / replace / move / hide / archive each with Undo, Home ♥ layout, heart → Confirm → version → book hero, COPY1 by space with Skip / alongside / 20-limit naming / Undo.
- Snapshot of patterns / vibe boards / packages / other hearts / versions / books shows 0 changes. 0 paid AI.
