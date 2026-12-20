# SEL1 board-item → picture precision check (seed 1, 50 matches)
Rule: all meaningful board words in the title + same head noun (same library category); else fuzzy >= 0.75, same head noun, only shape/size words missing.
Run 1 (all words, or fuzzy >= 0.75 + head noun; Inspiration pictures by tag): ~36/50 right — Inspiration room photos and fuzzy matches lost the material ("Cane lounge chair" → Eames). Rejected.
Run 2 (no Inspiration pictures; fuzzy only if missing words are shape/size): 44/50 — "Platform bed" → Under-Bed Drawer Platform (x3), "Brass dining set" → a dining table (x3). Rejected.
Run 3 (kept): head noun must match for every rule; "set"/"pair" are meaningful. 50/50 right (2 borderline-acceptable: "Whitewashed bed" → Whitewashed Oak Modern Canopy Bed). Match rate 233 / 3,142 board items (7.4%).
Sheet: match_sheet.png · rows: match_sheet.json
