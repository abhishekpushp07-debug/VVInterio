# VBL1 · tester facts

Credentials: `/app/memory/test_credentials.md` (Owner `owner@vvinterio.test`; staff password `SEED_STAFF_PASSWORD` in backend/.env). "PDF in meeting" stays OFF.

## Fixtures
- **Vibe Board meeting** (SEL1 VV): session `1a5ab5c416c1`, family `64b2b99c2cb9`. Read only; just open InDesign → Vibe Board.
- **Home Vibe** look: `VB-MB-001` ("Scandinavian", rooms Living / Master bedroom / Kids room / Kitchen / Dining; `VB-MB-001@Kitchen` is its Kitchen look). **Design**: `LUX-22` ("Burgundy Club"; its stored `hidden: True` stays as it is).
- **For hearts / Confirm / PDF**: use a borrowed flat, never a real family. In `e1_tests/test_tscheck_vbl1_kinds.py`, `uitest_vb1_fixture.flat(o, tag)` borrows the flat and the fixture's cleanup gives it back.
- **Throwaway "live" DB**: `vvtest_vbl1_live`, made and dropped by `e1_tests/test_tscheck_vbl1_roundtrip.py`. It has every board except Designs, their posters and pictures, and no vibe_boards.

## Expected
- `/api/vb1/boards`:
  - `looks_total` 504 (homevibe 347, design 56, inspirational 41, palette 60) and `count` 159 (grouped cards in the rows).
  - `every` holds the 504 look cards, unique codes, with `looks: 1`.
- **Vibe Board header**: "504 vibes". "Show All 504" opens 21 pages at 1280 and 51 at 390, with 0 cards without a picture. Burgundy gives 22 cards.
- **Import card** (Studio → Import library from preview → "Vibe boards"):
  - Testids: `vibe-import-dry`, `vibe-import-dry-result`, `vibe-import-count-{homevibe|designs|source_boards|posters|pictures|picture_records}`, `vibe-import-confirm`, `vibe-import-apply`, `vibe-import-done`, `vibe-import-gate-running|done`, `vibe-import-undo`, `vibe-import-error`, `vibe-import-nothing`.
  - In preview the dry run shows 0 to add (everything is already here). Do not press Import in preview.
- **Bundle**: `sb://vv-assets/preview/bundles/vibe-2026-12-21.json.gz`, pointer `preview/bundles/vibe-latest.json` (rewritten on every Publish).
- **API**: `POST /api/lib1/live/vibe/publish`, `POST /api/lib1/live/vibe/import-from-preview {dry_run, confirm}`, `GET /api/lib1/live/vibe/import/{batch}`, `POST /api/lib1/live/vibe/undo/{batch}`.
- **Studio Vibe search** (`/api/vb1/search?q=`): finds `VB-MB-001`, "Scandinavian", `LUX-22`, "Burgundy Club" and "burgundy".

## Not in this phase
- WoA category search (VB2 16–17) moved to INSP6.
