# A1.12 — picture-card completeness (fit_cards, 2,479 cards) — preview only

Tools: `backend/curation_env/a112_fill.py` (local OpenCLIP + pixel metrics, no paid AI), `backend/scripts/a112_placements.py` (placement proof). Per-card log: `a112_fill_log.json`.

## Rules used
- Only blank tags are filled; nothing already on a card is overwritten. `carded_at` is untouched.
- **quality** (new, 0–1) = mean of sharpness (Laplacian variance / 300, capped), resolution (short side / 1000 px, capped) and free-of-overlay-text; parts stored in `quality_parts`.
- **materials**: same local-model rule as the existing cards (top 3 above 8 %); none above → blank + "needs review".
- **colours**: top 3 named colours from the picture's own pixels.
- **level**: only from the curator's own design tag (`design_only`, e.g. minimal-1 → minimal); otherwise blank + flagged.
- **style** only if model ≥ 25 %, **camera angle** only if model ≥ 50 %, else blank + flagged; **India fit** = local model score.
- Hotlinked free pictures (Unsplash, 824 cards) were read from their own card URL.

## Result (17 Dec)
| Tag | Gap before | Filled | Blank + flagged "needs review" | Silent blanks |
|---|---|---|---|---|
| quality | 2,479 | 2,479 | 0 | 0 |
| materials | 318 | 216 | 102 (89 model unsure, 4 spot-review wrong, 9 left empty after removing white marble) — plus 61 cards where "white marble" was removed and the card flagged | 0 |
| colours | 91 | 91 | 0 | 0 |
| level / style / India fit | 44 | 44 | 0 | 0 |
| camera angle | 44 | 43 | 1 | 0 |

Cards carrying a "needs review" flag: 155. Quality range 0.494–1.0, median 0.809.

## Visual spot-review
24 random filled cards on one sheet (`a112_spot_review.jpg`, verdicts in `a112_spot_review.json`). Colours, level, style, angle, quality: all looked right. Materials: 20/24 right; 4 wrong (3 × "white marble" where there is none, 1 × "leather"). Those 4 were blanked and flagged, and because "white marble" was the repeated error, it was removed from every model-filled list (61 cards) and those cards flagged.

## Placements
None of the filled tags decides a placement (the matcher uses room, levels, level model, size band, dated, furniture type, kitchen shape, presence, reviewed). Proof: every room group's picture placements recomputed before and after from the live cards (`a112_placements_before.json` → `a112_placements_diff.json`): 164 groups, 3,694 placements, **0 changed**. One new group (`fr-living-228x147`, 27 placements) was built by the app between the two snapshots; it did not exist before, so it is not a change.

## Production
Preview database only. The production pack is unchanged (add-only); these fills reach production only in a later pack version the owner approves.

## Library
The asset library (A1.5) shows "N picture cards complete, M need review" and a "Needs review: …" line on each incomplete card.
