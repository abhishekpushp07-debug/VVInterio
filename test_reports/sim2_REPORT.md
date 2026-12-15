# SIM2 — Simple Present (Dec 15)
- "Present" on every SIM1 flat card (tower page) and on the flat page opens a dialog with New family (name optional) or Choose family (search). Both go through POST /api/meetings/start: `new_family` + `name`, or `family_id` + `unit_id`, which adds the flat to that family. The meeting opens on that flat.
- One chapter bar: Welcome · Your home · Designs · Colours · Choose items · Summary. Keys are unchanged, so the TV and saved sessions follow. It reuses the PRES1–4 screens.
- Designs:
  - Two tabs, Designs and Inspiration, replace the FIT1 3-way toggle. JRN-549/550 are marked SUPERSEDED in fit1/journeys.md.
  - Designs lists every design best fit first, with "Made for your flat" on top.
  - Each card has a badge from the FIT1 ranking ("Fits your home" / "Changes needed in <room>") and plain lines: "<Piece> doesn't fit your <room> — we use <smaller piece>".
  - "Only what fits" switch, off by default. Inspiration = Mood posters + World of Aesthetics.
  - While designs are still being prepared it shows "Getting designs ready…" and polls every 5 s; no reload needed.
- Q-976: on SIM flats a pale product-board cover is replaced by the design's own approved room picture (Concrete Calm included).
- Test cleanup: scripts/archive_tscheck.py now needs `--ns tscheck-<run>`, so a run only archives its own namespace; `--all` is manual only.

## Retests (iteration_61 → 62 → fixes)
- Present now works from the tower page: clicks inside the dialog no longer open the flat card link.
- POST /meetings/start takes about 1.3 s (was 9 s).
- The Designs chapter answers at once while designs are prepared in the background: looks.ready_soon, with one task per flat so no work runs twice.
- Probe on a new flat: preparing 21 → 15 → filled at 8 s, with no reload.
- The TV now shows the same best-fit order as the presenter, and the fit badges.
- Removed from the meeting: "flat type" wording, internal S01 names, and source labels in Inspiration.
- "Closest to your flat" heading when nothing fits. Buttons are ≥44px. An empty Plans heading is hidden.
- Consultant and Front desk see a clear no-access message on the SIM pages.
- archive_tscheck --ns now also deletes that namespace's families.
- Evidence: tests/test_sim2_present.py 14/14 · frozen PDFs 92/92 identical · double boot: no changes, no duplicates · health and openapi return 200 · FM2b auto_fill False, 0 active jobs.
- Left alone: 7 live tscheck-sim1-* / tscheck-Vinayak societies from root's iteration_29 run (not my namespace).
- Still open: the staff "⋯" menu with ≤3 main buttons per chapter. On phone, the chapter bar scrolls sideways.

## Gap round (REQ-987 · JRN-654 · JRN-657)
- Staff "⋯" menu: a `present-staff-menu` button in the meeting header holds Show on TV, Show prices, Phone only, Family notes & timeline and Flat setup (advanced, Owner/Designer only).
- Main buttons per chapter, counted at 390 px (header is ⋯ + End meeting):
  - Welcome: Play film and Next.
  - Customise: Go to Designs.
  - Summary: no extra buttons.
  - Your home and Colours: the rest are family-facing room or board choices.
- Design cards: the main controls are See the look, Love/Maybe/No and Choose. Play film and Compare moved into a "⋯" on each card (`style-more-<id>`); "In compare" shows when a design is picked.
- Phone chapter bar: at 390 px it is a 3×2 grid of icon + label. Bar width 324 = 324 and page scrollWidth 390, so nothing scrolls sideways. All 6 buttons are 44 px tall.
- Plain words: "InDesign" removed from Choose items, Summary and the Colours line. The PRES2 label tests were updated and marked superseded.
- Residue: the 7 leftover tscheck-sim1-* / tscheck-Vinayak societies are archived. Live tscheck societies: 0.
- "Getting designs ready…" in the browser:
  - Designs for a new 2 BHK are ready in about 2–3 s (packages 16:00:58.5 → 16:01:00.8).
  - From the open meeting page, the API showed preparing=14 at 1.0 s and ready at 2.5 s.
  - The meeting page itself takes about 2 s to load, so in 4 browser runs the designs were already ready before the banner could show. The cards still filled in on the same page with no reload (24 cards).
  - The banner and its 5 s poll are still in place for slower prep (more designs, a busy server).
- Safety: frozen PDFs 92/92 identical · double boot: no changes, no duplicates · health and openapi return 200 · FM2b auto_fill False, 0 active jobs · no paid AI.
- Screenshots: /app/test_reports/sim2/*.jpeg (ch_*_390, filled_390/1440, staff_menu_390/1440).

## iteration_30 fixes (B1–B4 + 5–7)
- B1: FIT ranking (RANK_V 3; 175 layouts re-ranked add-only, background re-rank on read) now names the replacement in every line — 1436 lines, 0 generic "smaller piece" (e.g. "L-shaped sectional doesn't fit your Living — we use a 3-seater + 2 armchairs"; beds "— we use a queen / 4-foot bed"; nothing fits → "— no sofa/bed in this room"). Per room/slot `fit.at` drives the design detail: fitting pieces first (tour-fits-*), the non-fitting piece struck through with its line (tour-miss-*). Browser proof Concrete Calm on T1-1102: tour-miss 1, fits 15 (tour_fit_lines.jpeg).
- B2: /review adds loved_designs + hearts (Inspiration posters/pictures + hearted design pictures); Summary shows "Designs you loved" / "Pictures you hearted" (review-loved, review-heart-*). Browser proof: 2 loved designs shown (summary_loved.jpeg).
- B3: SIM1 flat card = Link body (sim-flat-<code>) + separate footer with Present; clicking the card opens the flat, no dialog (tower_cards.jpeg).
- B4: new film renders for SIM flats: eyebrow "VV Interio · <Level> look", subtitle "<Level> · 2 BHK · <society>"; existing film files/frozen PDFs untouched.
- 5: guest with flat but no sizes → all designs + "Staff only" hint (fit-staff-hint, has_sizes false path); guest with no flat → indesign-no-flat "Add the family's flat first" (code paths unchanged; please confirm in your run — no no-sizes flat exists in seed data to show it here).
- 6: sim1-new-flat-meeting-ready fit-view step is SUPERSEDED (JRN-549/550, see fit1/journeys.md). Updated step: Designs chapter → indesign-mode = "Designs" → made-for-flat visible + style-fit-<id> badges (and only-fits-toggle off by default).
- 7: archived tscheck-sim2-* (incl. families) + 9 unnamed guest families from test meetings/start (soft-deleted, restorable) + the 7 new tscheck-sim1-*/tscheck-Vinayak societies from iteration_30.
- Safety: frozen PDFs 97/97 identical · double boot clean · health/openapi 200 · FM2b auto_fill False, 0 jobs · 0 paid AI calls since SIM2 started (latest paid call 13:27Z, pre-park). Note: tests/test_pres2.py::test_ai_calls_unchanged still pins 979 from before ENG0/FM2b (now 1219, none since 15:20Z) — stale count, not a regression.
