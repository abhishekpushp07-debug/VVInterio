# NOTE1 tester facts (notes per space + numbered Remarks)

## Logins (preview)
- Password for every test login is in backend env `SEED_STAFF_PASSWORD` (see /app/memory/test_credentials.md).
- Owner: owner@vvinterio.test (edits) · Designer: see test_credentials.md (edits)
- Consultant / Front desk: read only · Estimator: read only (sees "Read only", no Save) · Publisher / Finance: no access (403)

## Fixture (exact IDs, checked 21 Dec after the last restore) — `cd /app/backend/e1_tests && python uitest_note1_fixture.py`
A plain run restores the clean state with the same IDs: no NOTE1 notes / remarks, the older family's p7 Remarks text set back, both meetings open on Summary.
- VV family (Moonlight): family `83932600f4d6`, unit `aaf80f8556ec`, meeting `2a030eed3feb` → `/present/2a030eed3feb`
  Rooms: Living room, Dining, Master bedroom, Bedroom 2, Guest bedroom, + Whole home.
- Older family (uitest Veena Vatika audit older family): family `470ed08153df`, unit `d8b0946e3718`, meeting `b3c7cdd5bdc3` → `/present/b3c7cdd5bdc3`
  Rooms include LIV01 Living, KIT01 Kitchen, MBA01 Master washroom (bath icon), BAL01 Balcony. p7 remark: "uitest p7 remark: deliver the kitchen first; parents visit in March." → point 1 of Remarks.

## Where
- Summary chapter (`present-chapters-review`) → "Notes for each space" (`note1-notes`) and "Remarks" (`note1-remarks`).
- Room section `note1-room-<roomId>`, toggle `note1-room-toggle-<roomId>`, status line `note1-room-count-<roomId>` ("3 notes · Unsaved changes"), dirty mark `note1-room-dirty-<roomId>`.
- Points: `note1-list-<roomId>-input-<n>`; Save `note1-save-<roomId>`; Next room `note1-next-<roomId>` (only opens the next room; unsaved text stays, marked).
- Remarks: `note1-remarks-list-input-<n>`, `note1-remarks-save`, status `note1-remarks-status`, legacy hint `note1-remarks-legacy`.
- Keys: Enter = next point, Backspace on an empty point removes it, Alt+↑/↓ moves a point, paste of several lines = several points.
- Chapter switch with unsaved text: toast "Save <Room> notes?" with Save stays until dismissed; the text is kept per room (this tab) and is back on return.
- Amounts are never refused: a point with ₹2L, Rs 500, INR 500, 45,000/-, 3 lakh … saves exactly as typed and shows "Amounts never print in the book or show on TV" under it (`note1-list-<roomId>-amount-<n>` / `note1-remarks-list-amount-<n>`). In the book / PDF the amount reads "(amount discussed)"; "low-cost" stays as is.

## Book
- Preview book `book2-preview-btn` → reader `[data-testid="book2-draft"] [data-testid="book-reader"]`, next `book-next-btn`.
- Room page Notes block `book-room-notes` (points `book-room-note-<n>`, "continued on the next page" `book-room-notes-more`), overflow page "Notes · <Room>" (`data-kind="notes"`, points `book-notes-point-<n>` numbered on), "Notes · Whole home", final "Remarks" (`data-kind="remarks"`, `book-remarks-point-<n>`) before the closing page.
- Book options (`book2-options-btn`): Notes / Remarks toggles, on by default.
- Draft PDF `book2-draft-pdf-btn`; older family book: `/api/book/families/470ed08153df?unit_id=d8b0946e3718` (+ `/pdf`).
- TV never shows notes: on a Notes / Remarks page the TV stays on the page before; room pages show no Notes block on the TV.

## Tests
- `cd /app/backend/e1_tests && python -m pytest -q test_tscheck_note1_api.py` (14: API, roles, undo, book, options, TV, amounts masked, versions, browser draft test). Serial with itself — it restores the fixture..
- Snapshot diff: `cd /app/backend && set -a && . ./.env && set +a && PYTHONPATH=. python scripts/note1_audit.py --diff` → note1/snap_diff.json (0 changed).

## Known test-made data (do not treat as real)
- 2 empty p7 `remarks` fields since the P1 snapshot: `77fca9305ac7` ("tscheck-book1 788ef", 21 Dec 04:29 UTC) and `063e1b451966` ("tscheck-book1ovf 5a79a", 04:33 UTC), made by the BOOK1 regression tests (p7_helpers.p7_family → POST /families as the Owner).
- Older books with a p7 remark gain a Remarks page (accepted as designed).
