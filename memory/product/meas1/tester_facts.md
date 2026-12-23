# MEAS1 · tester facts (Phase 45)

## What changed (web only; /app/mobile untouched)
- Shared helpers: `frontend/src/lib/ftin.js` (split, join, ftin, asFt, FT_PER_M) and `frontend/src/components/FtIn.jsx` (Num, FtIn, FtInField). `sim/RoomsEditor.jsx` re-exports them, so its behaviour is unchanged. The local `ftIn` copy in `vv/spaces.jsx` is removed.
- FtIn = two numeric boxes (ft, in) with `inputMode="decimal"`. Inches of 12 or more roll into feet on blur (10 ft 14 in → 11 ft 2 in). Decimal inches are allowed. Empty inches = 0. The stored value is decimal ft.
- Inputs that are now ft+in:
  1. VV model → Spaces. The ft/m toggle is gone. Test ids: `vv-space-l-<i>` / `vv-space-l-in-<i>`, `vv-space-w-<i>` / `vv-space-w-in-<i>`. A row saved in metres shows converted. Editing it saves both sizes as ft with `unit:"ft"`.
  2. Your flat rooms. It saves when focus leaves both boxes. Test ids: `edit-room-L-<room>-box-ft` / `-box-in`, and the same for W.
  3. Calculators. The Wardrobe, Living, Ceiling and Extras widths, TV width/height and L/W keep their old test id with `-ft` / `-in` added (e.g. `wardrobe-width-input-ft`).
  4. Kitchen. Walls `wall-a-input-ft` / `-in`, and the island `island-length-input-ft` / `-in`. The Feet/Metres segment (`units`) is removed.
  5. Layouts → measurement. It defaults to ft+in (`measure-value-ft` / `-in`). "Other unit" (`measure-other-unit`) brings back the number box with mm/cm/m/in. A saved ft measurement shows as 10′ 6″.
  6. The sweep found 4 more inputs: CheckFit (`check-fit-length` / `-in`), the flat profile areas (`profile-l-<room>` / `profile-l-in-<room>`), Looks flat-type rooms (`ft-room-l-<id>` / `ft-room-l-in-<id>`) and the FlatTypeLibrary rooms (`room-L-<id>` / `room-L-in-<id>`; read-only users see 10′ 6″).
- Mobile (for the Expo specialist; not touched):
  - `app/(staff)/families/[id]/measure.tsx` already has ft+in, using a local FtIn with `number-pad`. That keypad allows no decimal inches, and the FtIn should move to `src/format.ts`.
  - `src/present/chapters.tsx`, `src/present/Designs.tsx` and `src/profile/Quotation.tsx` only display lengths. There are no metre inputs.

## Proof
- `e1_tests/test_tscheck_meas1.py` (5 tests, 0 AI): shared lib, 10′6″ ⇄ 10.5, the roll-over, metres 4.2 × 3.6 → 13′ 9″ × 11′ 10″, and a source sweep. It also checks that the quotation is identical for ft+in and decimal ft: wardrobe 7′6″ vs 7.5, kitchen 10′0″ + 8′6″ vs 10 + 8.5, and island 6′3″ vs 6.25.
- Snapshot of stored lengths: `meas1/snap_before.json` → `snap_after.json` (`scripts/meas1_snap.py`). 0 changed in models, projects, estimates, layouts, layout_revs, measurements and units.
- Browser:
  - Kitchen at 390: ft/in boxes, 10/14 → 11/2, no Metres, scrollWidth 390.
  - VV Spaces at 1280: 15′6″ × 12′3″ shows "15′ 6″ × 12′ 3″ · 4.72 × 3.73 m", with no overflow.
- Open for the tester: JRN-1990 save → presentation/TV, JRN-1991 (no metre-row fixture exists in preview; create one by API `unit:"m"`), and JRN-1993 Your flat save.
