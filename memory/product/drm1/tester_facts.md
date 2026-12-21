# DRM1 tester facts — "Upload your dream" (P25)

## Logins (preview)
- Every test login's password: backend env `SEED_STAFF_PASSWORD` (see /app/memory/test_credentials.md).
- Owner owner@vvinterio.test · Designer: see test_credentials.md — add uploads + Studio "From meetings" edits.
- Consultant consultant@vvinterio.test · Front desk: add uploads; no Studio edits (403).
- Estimator estimator@vvinterio.test: sees the panel read-only (no drop zone, no Remove); upload → 403.
- Publisher publisher@vvinterio.test / Finance: no access (403).

## Fixture (exact IDs) — `cd /app/backend/e1_tests && python uitest_drm1_fixture.py`
A plain run restores the clean state with the same IDs and writes the tiny files: no dream uploads, no upload choices, no Meeting-upload boards, no library rows
only these families made (and their WoA cards), no DRM1 PDF jobs.
- VV family (Moonlight): family `83932600f4d6`, unit `aaf80f8556ec`, meeting `2a030eed3feb` → `/present/2a030eed3feb`
  Rooms: Living room `6211eae92d`, Dining `131ce4c06f`, Master bedroom `4e0a0828df`, Bedroom 2, Guest bedroom, + Whole home (`whole`).
- Older family: family `470ed08153df`, unit `d8b0946e3718`, meeting `b3c7cdd5bdc3`.
- Files in `/app/memory/product/drm1/files/`: `sofa-grey.jpg` (→ Sofa, Living room), `bed-ref.jpg` (→ Bed), `calm-bedroom-mood.jpg` (vibe), `lamp.png`,
  `living-catalogue.pdf` (1 page, 2 products), `fix1-complex.pdf` (the FIX1 complex catalogue, 8 pages, ~30 products), `broken.pdf` (damaged),
  `big-5mb-sofa.jpg` (5.1 MB, speed).

## Where
- Heart (`present-chapters-customise`) → bottom: "Upload your dream" `drm1-panel`, then `hub-confirm-bottom`. Also Summary (`present-chapters-review`), above Notes.
- Drop / `drm1-choose` / `drm1-file-input`; per file `drm1-file-<i>`: kind `-kind-product|-kind-vibe`, caption `-caption`, room `-room-<roomId>`,
  category `-cat-<key>` / `-cat-other` (+ `-cat-other-select`), style `-style` (vibe), tags `-tags-input`, Save `-save`, error `-error`.
- Saving tile `drm1-saving` (local preview + "Saving…"); saved tiles `drm1-upload-<id>`, open `drm1-upload-open-<id>`, Remove `drm1-upload-remove-<id>` (toast Undo 10 s),
  PDF status `drm1-upload-status-<id>`, PDF pages `drm1-upload-pages-<id>`.
- PDF review sheet `drm1-review`: items `drm1-review-item-<cid>` (on / title / cat / room / pick / undo / needs), page `drm1-review-page-<n>`,
  `drm1-review-add` ("Add N products"), `drm1-review-ai` (only when the pdf2 switch is ON — never tap it in tests), `drm1-review-back`.
- Studio → Image library (`/studio/image-library`) → "From meetings" `drm1-studio` (`drm1-studio-kind-product|vibe`, `-title-`, `-cat-`, `-room-`, `-hide-`).
- Book: Summary → `book2-preview-btn`; uploads on room pages (label "… · Your upload", caption under the title), "Your vibe · <Room>" page, "From your PDF · <caption>" note.

## Rules to check
- Uploads go straight into WoA (aisle live, or "Library · waiting for 6") / the Vibe Board row "From our meetings" (last row, newest first); test boards
  (caption uitest/tscheck or a local test request) are test-only and never show in rows / search.
- Only the room that received an upload changes ("Your upload", newer wins, "Replaces …"); other rooms read as before.
- Amounts in captions: stored as typed on the upload; everywhere else (library, plan, book, TV) "(amount discussed)".
- A removed board opens to "This vibe was removed" and returns to the Vibe Board.
- Limits: 15 MB picture, 25 MB PDF, 40 per home. Envelope-less failures show "· Ref XXXXXXXX" (logged in `client_errors`).

## Tests
- `cd /app/backend/e1_tests && python -m pytest -q test_tscheck_drm1.py` (18, incl. the 502 Ref browser test and the vibe-cache test). 0 AI calls.
- Screenshots: `python drm1_shots.py a|b|c` → `/app/memory/product/drm1/shots/` (restores the fixture before and after).
- Snapshot diff: `cd /app/backend && set -a && . ./.env && set +a && PYTHONPATH=. python scripts/drm1_audit.py --diff` → drm1/snap_diff.json.
