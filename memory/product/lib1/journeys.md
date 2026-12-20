# LIB1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: the SEL1 picture-matching rule (exact → normalised → fuzzy ≥ 0.85) is replaced by the LIB1 order (override → precise title → CLIP → board box thumbnail → name tile). Board pictures are never cut or changed.

- JRN-1791 · steps: Studio → Library → coverage · expected: "N images · M filed · K need a look"; filed ≥ 85% after the free passes; a per-source breakdown (catalogue, WoA, pool, posters, boards, Home Jewels, PDF).
- JRN-1792 · steps: open WoA in a meeting · expected: new aisles Lights (Pendant, Chandelier/Jhoomar, Floor lamp…), Rugs, Wall art, Mirrors, Planters & plants, Curtains, each ≥ 6 items; room-friendly order; no duplicates; opens ≤ 800 ms warm.
- JRN-1793 · steps: open a board's product list (and a vibe in the SEL1 Heart plan) · expected: each item shows a picture (override → its own board crop → precise library match → CLIP match) or a name tile; the board file itself is unchanged (same sha); ≥ 90% of items have a picture.
- JRN-1793a · steps: WoA → Sofas / Lights / Rugs aisles · expected: crops from the vibe boards appear in their category with title, tags, credit and "From the <board> vibe"; no duplicates.
- JRN-1793b · steps: add a new board in Studio · expected: it is read automatically; its products are filed in WoA within minutes.
- JRN-1793c · steps: browse Present (every chapter), TV, Heart, Summary, book and share for an older family with fit options · expected: no "To-scale sketch" card anywhere; Studio still shows them as "Staff only".
- JRN-1794 · steps: render the 50-sample sheet (board item name | picture) · expected: ≥ 45 correct (CTO review).
- JRN-1795 · steps: render 100 random filed images with their category (seed 1) · expected: ≥ 90 correct.
- JRN-1796 · steps: Studio → Library search "brass pendant, living room" · expected: results across sources filtered by category Pendant, room Living, material Brass; each with source and credit.
- JRN-1797 · steps: Studio → "Need a look" → set 3 images' category with one tap, and bulk-set 5 · expected: saved (method staff), audit + Undo; they leave the queue.
- JRN-1798 · steps: Heart → a vibe item with no picture → "Pick a picture" → choose from WoA (same category) · expected: an override stored; the picture shows for every family using that board; Undo removes it.
- JRN-1799 · steps: snapshot hearts, selections, aisle memberships and versions before and after · expected: no hearts/selections/versions changed; aisles only grew.
- JRN-1800 · steps: check requirements.txt, the production boot and the test ledger · expected: no torch/open_clip in requirements; tests make 0 CLIP/AI calls; `lib1` spend ≤ ₹1,000 (warning ₹800) with the switch off at the end.

## LIB1-LIVE (the live reader) and the REL3 results bundle
- JRN-1801 · steps: on live, staff add a new vibe board / image · expected: free metadata at once (pass 1 for just that picture, plus palette); it appears in Studio → Image library and joins the live queue (a board picture is read once, as a board); nothing paid has run yet.
- JRN-1802 · steps: the Owner switch `lib1_live` · expected: ON by default only on live (HOME_ENV live), OFF in preview; while OFF items stay queued ("switch off"), nothing is read, nothing is dropped.
- JRN-1803 · steps: the queue reads a board · expected: AI boxes → the same free gates as preview (size/shape, deep/pale colour words, board-list sanity <30% → flag, taxonomy rooms) → a ~₹0.01 AI verify per crop for category + material (no CLIP in production) → WebP crops through the adapter → board results (flag, items, seen_products) → WoA filed incrementally (no full rebuild).
- JRN-1804 · steps: spend this calendar month (IST) · expected: ₹200 cap, warning at ₹160 (Image library line turns amber; Studio → AI shows lib1_live with cap ₹200); past the cap items stay queued with "monthly cap — next month or Read now"; on 1st of the month (00:00 IST) reading resumes by itself.
- JRN-1805 · steps: the Owner taps "Read now" on a queued item · expected: it is read at once, past the cap or with the switch off; the spend is shown.
- JRN-1806 · steps: export the LIB1 bundle in preview, import on live (dry run first) · expected: the dry run writes nothing and lists matches / decisions to copy / staged; apply copies staff · AI · rule decisions onto matching rows (staff rows never overwritten) and stages boards + crops (sb:// references); an item already read in preview (same SHA-256, or pHash ≤ 6 for images) is "transferred", never re-read; undo restores exactly and clears the staging.
- JRN-1807 · steps: tests and production boot · expected: 0 paid calls (the AI is a test double; the reader refuses any test request); bundle round trip on throwaway databases only; the server boots with torch/open_clip absent.
