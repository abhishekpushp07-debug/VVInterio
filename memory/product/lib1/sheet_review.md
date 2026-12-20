# LIB1 free-pass review (seed 1)
## 100 filed images (filed_sheet.png / .json)
Run 1: 93/100. Wrong: 018, 068, 079, 093, 069 — office / arm / cantilever chairs filed as "Dining chair" (the WoA "Chairs" aisle mapped to Dining chair); 036 a colour-block test picture (PDF products) as Wardrobe; 049 a tiny purple test picture as Lounge chair.
Fix: new taxonomy category "Chairs" (generic chair / stool / office / desk chair); "Dining chair" only for dining chairs and bar / counter stools. The two test pictures are < 160 px → filed but hidden from aisles.
## 50 board-item pictures (board_sheet.png / .json)
Run 1 (margin 0.25, CLIP ≥ 0.30): 44/50 — wrong: Charcoal lounge chair, Carved bench, Teak sideboard ×2, Upholstered diwan, Mirrored sideboard. Rejected.
Run 2 (kept: board-picture margin ≥ 0.5 and its own label's category must equal the item's; CLIP ≥ 0.31): 45/50 — wrong: Rope armchair ×2 (an orange metal chair), Onyx coffee table, Marble table lamp, Planter's chair. CLIP ignores materials (rope / onyx / marble) — the misses are all material words.
Coverage: board items 3,142 → board picture 97 · CLIP 1,961 · name tile 1,084.

## LIB1 follow-up (seed 2 tags sheet · seed 3 board sheet · AI board pilot)

### Tags sheet — lib1/tags_sheet.png + .json (seed 2, 100 filed library pictures, board crops excluded)
First pass: category 91/100, rooms 94/100, material 91/100 (empty counted ok). Misses: #007 bathroom sink filed False ceiling, #016 keys as Wall hangings,
#031 product shot as room scene, #038 slab-bed drawing (technical) as Bed, #044 stairs as False ceiling, #046 cushion close-up, #055 lockers as Kitchen scene,
#066 blank swatch, #082 kitchen as False ceiling.
Fixes (free): ceiling only when CLIP is ≥ 0.95 sure and the scene isn't clearly something else; a metadata/CLIP kind clash (both ≥ 0.95) → Need a look;
unreadable/blank pictures → Need a look. Re-scored on the SAME 100 (tags_sheet.png re-rendered, "NEED A LOOK" marked): category 96/100 ✓
(still wrong: #016, #038, #046, #055; #031 and #066 now honestly in Need a look). Rooms 94/100 ✓.
Material 91/100 (advisory). Style: advisory only — mostly sensible, the "modern-4 / royal-1" level codes come from the old aisles.
Not fixed by the free passes: #016 (keys), #038 (drawing without dimensions), #055 (lockers) — the AI pass is what catches these.

### Board pictures — lib1/board_sheet3.png + .json (seed 3, 50)
Material rule added (rope, cane/planter's, rattan, jute, onyx, marble, travertine, terrazzo, brass, velvet, leather, linen, teak, walnut, oak, charpai→rope,
terracotta/clay, mohair, burl…): a library look-alike is allowed only when its own name (or, if its name has no material, its material tag) agrees.
Board crops become an item's picture only at assignment score ≥ 0.9 and when the box is not a strip of several pictures (29 + 14 removed).
Result 48/50 ✓ (misses: "Slipcovered white sofa" board crop is a 6-photo collage; "Low oak platform sofa" board picture is a leather sectional).

### AI board pilot — lib1/board_pilot_sheet.png + .json (20 boards: 6 newer subtabs LUX/MIN/E, 6 Inspiration → Boards posters, 8 random incl. 4 Home vibe boards)
v2 prompt passes the board's own item names and asks for them inside the room photos. ₹0.17 / board average (₹3.45 for 20 incl. one re-run of 6).
Reviewed B01–B10: 47/61 product crops right (77 %). Strong on single-hero photos (E14 8/8, E20 5/5, MIN-13 3/3); weak where one tile holds several
products (MB-062 sofa box landed on a bed; dining set = coffee-table box; MB-368 desk box = chair). B11–B20 not eyeballed (Root reviews the sheet).

## Board pilots v3 / v4 and the FULL board run
- v3 (set-of-marks tiles + numbered items, ₹0.136/board): your gates → listed recall 4.7 %; small-item variant (≥96 px, ≥0.2 %) → 10.7 %, precision ~94 %.
- v4 (per-tile reading at full tile resolution, ₹0.448/board): precision ~93 % (54/58 on 6 boards), visible-product coverage ~63 % (≈50 of ≈79 hand-counted
  distinct visible products on W01, W02, W03, W09, W16, W19), matching-list recall 21/98 = 21 % (< 35 % plan) → GO rule not met → full run with (a).
- FULL run (a) v3 small-item: 787 board pictures → 764 unique (23 pHash ≤ 6 duplicates). ≈ ₹108 for the run; LIB1 total ₹137.10 of ₹1,000; switch OFF.
  Gates: 764 boards · 422 flagged "item list doesn't match picture" · matching-list recall 456/2,858 = 16 % · 1,501 seen products (kept apart from item lists)
  · 854 low_res crops (thumbnails / cards only).
- crop_sheet.png + .json (seed 60): my review 56/60 = 93 % — misses #03 glass decor as "Kitchen cabinets", #18 chair as dining table,
  #50 "Sapphire velvet sofa" got a pale-blue sofa (sapphire added to the colour map now), #53 "Dried grass" got a fiddle-leaf fig.
