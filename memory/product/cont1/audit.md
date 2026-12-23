# CONT1 · step 1 audit (free, no AI) — 23 Dec

Script: `backend/scripts/cont1_audit.py` (read-only). Context: REL3 fixture meeting (sees every pool / WoA / other-homes card); the INSP6 False ceiling swap is ON, so the two False ceiling sets are **as shown** (Inspirational now shows the former WoA cards and vice versa). Bedside and Beds are deduped across both tabs by sha256 (`tabs` says where each shows).

Free quality score q (0–100, weakest first on the sheets) = sharpness (Laplacian, 45) + original short side up to 1200 px (30) + no overlay text (15) + the AI score where one exists (Home Jewels: fit+beauty, 10; else 5). Duplicate groups = pHash ≤ 6 bits (tile label `D<n>`). Test fixtures (tscheck/uitest titles) are counted, not shown.

| Set | Shown | Sources | q min / median | q<50 | blurry | short<800 px | text | dup groups (items) | sheets |
|---|---|---|---|---|---|---|---|---|---|
| false_ceiling_inspirational | 448 (+0 test) | World of Aesthetics 448 | 45.3 / 77.0 | 2 | 1 | 349 | 5 | 0 (0) | 10 |
| false_ceiling_woa | 137 (+0 test) | Pool 137 | 45.3 / 85.7 | 1 | 1 | 42 | 5 | 0 (0) | 3 |
| bedside_tables | 50 (+0 test) | World of Aesthetics 32, Pool 18 | 54.4 / 75.5 | 0 | 0 | 50 | 2 | 1 (2) | 2 |
| beds | 647 (+1 test) | Pool 395, World of Aesthetics 252 | 34.0 / 79.5 | 31 | 3 | 352 | 11 | 20 (65) | 14 |
| home_jewels_free | 372 (+13 test) | unsplash 259, pixabay 102, wikimedia 11 | 51.2 / 95.4 | 0 | 8 | 0 | 6 | 0 (0) | 8 |

Groups:
- false_ceiling_inspirational: False ceiling 448
- false_ceiling_woa: False ceiling 137
- bedside_tables: Bedside Tables 32, Bedside table 18
- beds: Bed 395, Bed Frames 174, Headboards 55, Beds 23
- home_jewels_free: lamps 24, vases 23, diyas 22, wall_shelves 22, planters 22, wall_hangings 22, pendant 21, trays 20, clocks 20, boxes 20, sconces 19, baskets 19, wall_art 18, mirrors 17, frames 17, wall_plates 16, jhoomar 15, rugs 15, bookends 14, brass_urli 6

Notes:
- Bedside tables are thin: 50 visible in all (32 WoA-only + 18 in both tabs) — below the Q-2751 Must of 30 per tab only if many are hidden; new AI designs are the main lever here.
- Most WoA / pool renders are 640–1000 px originals (short<800 count) — resolution alone is not a reason to hide; judge by eye.
- Beds hold 20 near-duplicate groups (65 items): the same render saved more than once (pool + WoA). Hiding the weaker copy of each is a quick win.
- Sheets: `sheet_<set>_<n>.png` + `.json` (tile → key, kind, asset_id, sha, title, source, group, tabs, q, blur, text, short, score, dup). Hides will be display-only, audit-first, one batch + Undo per sheet; hearted items stay visible to that family.
