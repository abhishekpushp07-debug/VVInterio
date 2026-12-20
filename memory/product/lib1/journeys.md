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
- JRN-1800 · steps: check requirements.txt, the production boot and the test ledger · expected: no torch/open_clip in requirements; tests make 0 CLIP/AI calls; `lib1` spend ≤ ₹300 with the switch off at the end.
