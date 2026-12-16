# Retired browser checks (register-wide)
| Check | Retired | Why | Replaced by |
|---|---|---|---|
| exp-graceful-no-media | 16 Dec 2026 (root, iteration_45 notes) | Asserted the full-page `experience-prepared` screen with no media; since EXP2 the overview stays usable and each view shows its own pending notice (REQ-1077). The script file is already gone from `.emergent/scripts/checks/`; only old timing rows remain. | exp2-empty-media-focus-pending |
| pres2-mood-posters-p101 | 16 Dec 2026 (root, iteration_48 notes) | Asserted the older PRES2 mood-poster view of Inspiration; MB23R/SIM2 now show only approved boards with hearts and colours there | sim2-inspiration-hearts-colours |

Earlier EXP1 retirements: `memory/product/exp2/retired_checks.md`.
