# PRES2 — InDesign with Poster Studio · Mood boards = colours per room (Dec 15 2026)

Status: built, self-checked, independent check iteration_47 run and every issue it raised fixed. Waiting for the Owner's tester.

## Why "Mood boards" was not showing
The old chapter (p7/MoodboardsChapter.jsx, line ~66) showed only the heading "Choose an InDesign style first" until a design was chosen. Its gallery also came from /moodboards, which hides 57 of the 80 finished design boards. The new ColoursChapter shows boards straight away. When no design is chosen it shows all levels plus a hint for staff only.

## What was built
- **Mood posters (InDesign, 4th toggle option; "Fits my rooms" is still the default):** All 80 finished Poster Studio boards. Each uses its newest render that is not outdated: Minimal 27, Modern 29, Luxe 24. The level tabs filter them. Posters are grouped as Whole home plus each room. A poster opens full screen with its own colour names and its linked design. "See the look for my flat" opens that design's tour. Every poster has a heart. The TV mirrors the poster list and the open poster.
- **World of Aesthetics:** Shows room scenes only: Poster Studio boards, Approved pictures (not detail close-ups) and Free starter library scenes. Interior Library product cut-outs were removed. There are room chips and level chips (including All levels), and every card has a heart. The TV mirrors both the room and the level filter.
- **Mood boards = colours:** Each room in scope shows 12 boards for the chosen level, or all levels when there is no design. One tap sets that room's 4–6 named colours. You can remove a colour or add one back from the same board; the board's order is kept and at least one colour must remain. The TV mirrors the boards and room palettes, with no staff hint and no mobile number. Review shows a colours line for each room. **Only new** Selection PDFs print "Colours · <room>: …".

## Evidence (this folder)
- Screens at 1440 / 1024 / 390: posters_*, poster_open_*, poster_see_look_*, woa_bedroom_luxe_*, colours_*, colours_picked_*. TV: tv_poster.jpg, tv_colours.jpg.
- woa_audit_100.jpg: 100 random WoA cards with 0 product cut-outs. Two are bed close-ups but still room scenes.
- pdf_colours_check.pdf: dry-run PDF with the colours line, not saved to any family. t1_confirm_check.pdf comes from the tester's confirm.
- frozen_pdf_check.py: all 38 frozen PDFs in storage still match their recorded sha256.
- Master hash is unchanged (pres1/master_hash.py). ai_calls is unchanged at 1222, so no paid AI was used.
- Timings (7 runs): posters max 0.23 s, WoA max 0.65 s, Mood boards max 0.59 s.
- Tests: tests/test_pres2.py + test_fit1 + test_pres1 = 61/61 pass.

## Notes for the Owner
- 20 editorial posters (E01–E23) have no linked design, so they show "Studio mood poster" and have no "See the look" button.
- Some boards' own palettes contain greens (for example E02 Sage, LUX-22 Forest). These are board content; the UI kit has no green.
- Design boards have no room tag, so they appear under "Whole home" and match every room filter.
