# HJ4 · Phase 40: Home Jewels upload (tester facts)

Credentials: see `/app/memory/test_credentials.md` (Owner, Designer, Front desk). 0 paid AI calls. Not deployed.

## Owner switch
- The switch is "Home Jewels upload" (`settings.hj4.upload`, default OFF).
  - Owner card: Studio → Home Jewels → `hj4-switch` / `hj4-switch-toggle`.
  - OFF: there is no Upload tab, and every HJ4 write returns 403 `hj4_off`.
- It is ON on preview now, set after the tests passed.

## Fixture files (`hj4/files/`, built by `e1_tests/hj4_files.py`)

| File | What it tests |
|---|---|
| `brass-table-lamp.jpg` (1200×900) | guesses Lamps |
| `near-brass-table-lamp.jpg` | near duplicate: "Keep anyway" |
| `ceramic-vase.png` (900×900) | normal upload |
| `wall-mirror-small.jpg` (720×650) | accepted with the "Small picture" note |
| `tiny-tray.jpg` (520×400) | refused (short side under 600) |
| `IMG_2041.jpg` | camera name: no guess, no title, category required |
| `wall-sconce.heic` | HEIC; guesses Sconces |
| `not-a-picture.jpg` | refused |
| `decor-catalogue.pdf` | page 1 has typed photos with captions beside them; page 2 is a scanned raster, read by OCR |
| `broken.pdf` | "Couldn't read this PDF … · Ref" |

## UI: Studio → Home Jewels → Upload (`hj-tab-upload`)
- Add files with `hj4-choose` / `hj4-file`; pictures and PDFs can be chosen together.
- Picture cards `hj4-pic-N`. Each card has:
  - category: required and pre-guessed (`-category`)
  - title, and source/brand (`-title`, `-brand`)
  - tag chips (`-tags-<group>-<value>`): room up to 3, material up to 3, style one; "Placement and size" holds the other two
  - auto palette (`-palette`)
  - "Small picture" note (`-small`)
  - near duplicate: `-near`, with "Keep anyway" (`-keep`)
  - exact duplicate: `-dupe`, "Already in Home Jewels · Open", not added again
- `hj4-set-all-category` sets the category on every card.
- `hj4-save` ("Save N to Home Jewels") stays disabled while any card lacks a category.
- After saving, a toast appears: "Added N to Home Jewels" with "Undo this upload".
- PDF card `hj4-pdf-N` runs in four steps:
  1. A progress bar reads "Reading page x of y".
  2. The review grid `-grid` shows each found picture with its tick, title and category. Confident guesses are pre-ticked; pictures under 600 px are flagged "too small".
  3. `-add` saves the ticked ones ("Add N to Home Jewels"). `-result` shows "Added N · M skipped (reason)".
  4. If the PDF can't be read, `-failed` and `-retry` appear. "Read with AI" (`-ai`) runs only when tapped; tests never call it.
- My uploads `hj4-my-uploads`:
  - search `hj4-search`
  - one row per upload, with "Undo this upload" / Restore (`hj4-batch-<id>-undo` / `-restore`)
  - tiles `hj4-upload-<id>` with Edit (category and tags)
- Roles:
  - Owner uploads are approved straight away; Designer uploads are "ready for the Owner".
  - A Designer can't undo the Owner's upload (403).
  - Front desk gets "No access", no tab, and 403 from the API.

## API (`/api/hj4/*`, in openapi)
- Settings: GET / PUT `settings`.
- Pictures:
  - `POST check` is a free pre-check: quality, sha / phash duplicates, guess, title, palette.
  - `POST pictures` saves one picture.
  - `PATCH items/{id}` edits an uploaded jewel.
- PDFs:
  - `POST pdfs` uses the shared PDF reader with place_kind "hj".
  - `GET pdfs/{id}` returns progress, then the review grid.
  - `POST pdfs/{id}/retry`, `/add` and `/ai`. AI follows the pdf2 switch and the $0.50 cap.
  - `GET candidates/{id}/thumb` returns a found picture.
- My uploads:
  - `GET uploads` lists them.
  - `POST batches/{id}/undo` hides a batch as rejected "undone"; files are kept.
  - `POST batches/{id}/restore` restores it.
- Uploaded items are ordinary `hj_items`:
  - `source: "upload"`, credit "VV Interio", licence "Own", batch, uploaded_by / at, palette, small flag
  - pictures are stored like the other jewels (Supabase-first, derived 1600, behind the disk guard)
  - the meeting chapter cache is cleared on add, edit, undo and restore
- The Live setup "Home Jewels shows 372" check leaves out uploads.
- Free PDF guess fix: when the shared reader finds no caption above or below an embedded photo, HJ4 takes the nearest typed line beside it (`hj4.side_captions`). That gives the title, the category and a confident tick.

## Tests and evidence
- `e1_tests/test_tscheck_hj4.py`: 5 tests (switch and roles; check, guess, palette, quality; Owner save → meeting chapter with duplicates and Designer ready; My uploads edit / undo / restore; PDF → review → add, plus the broken PDF).
  - Local test requests use the fake store and uitest rows, deleted by exact id afterwards.
  - The PDF reaches the review grid in under 120 s.
- `e1_tests/hj4_shots.py` → `hj4/shots/` and `results.json`, at 1280, 1024 and 390, as Owner, Designer and Front desk, plus a switch-OFF check. All passed with 0 sideways scroll.
  - The page's `/api/hj4` calls carry a one-run preview test key (`settings.uitest_key:<run>`, valid 1 h), so they use the fake store and uitest rows.
  - The run stops if any real upload row appears, then deletes what it made.
- Snapshot (`hj4/snap_before.json` → `snap_diff.json`):
  - `hj_items` (47,025), audit, undo, categories and palettes are unchanged, along with the 372 jewels, reviews and hearts.
  - Only settings rows changed: hj3 got a new updated_at from the HJ3 regression test, with the same values; hj4 is new (the switch).
- Incident, fixed:
  - Two overlapping browser runs: one deleted the shared test key while the other was saving, so one Designer upload went to real storage.
  - That row (`e13ab4aa…`), its audit row and its asset row were deleted. Its 3 stored picture files remain in Supabase as orphans.
  - Each run now has its own key, plus a guard that stops on any real row.
