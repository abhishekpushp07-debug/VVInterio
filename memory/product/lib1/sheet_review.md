# LIB1 free-pass review (seed 1)
## 100 filed images (filed_sheet.png / .json)
Run 1: 93/100. Wrong: 018, 068, 079, 093, 069 — office / arm / cantilever chairs filed as "Dining chair" (the WoA "Chairs" aisle mapped to Dining chair); 036 a colour-block test picture (PDF products) as Wardrobe; 049 a tiny purple test picture as Lounge chair.
Fix: new taxonomy category "Chairs" (generic chair / stool / office / desk chair); "Dining chair" only for dining chairs and bar / counter stools. The two test pictures are < 160 px → filed but hidden from aisles.
## 50 board-item pictures (board_sheet.png / .json)
Run 1 (margin 0.25, CLIP ≥ 0.30): 44/50 — wrong: Charcoal lounge chair, Carved bench, Teak sideboard ×2, Upholstered diwan, Mirrored sideboard. Rejected.
Run 2 (kept: board-picture margin ≥ 0.5 and its own label's category must equal the item's; CLIP ≥ 0.31): 45/50 — wrong: Rope armchair ×2 (an orange metal chair), Onyx coffee table, Marble table lamp, Planter's chair. CLIP ignores materials (rope / onyx / marble) — the misses are all material words.
Coverage: board items 3,142 → board picture 97 · CLIP 1,961 · name tile 1,084.
