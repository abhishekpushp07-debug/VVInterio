# FM2 — fixes after tester round 1 (13/14)

1. **Bulk drop fast (HIGH)** — `/api/fm2/bulk-drop` now stores each file + places it by kit code and returns at once; picture cards (local OpenCLIP, ~11 s each) are built by a background queue. Progress: `GET /api/fm2/bulk-drop/{job}` → `{total, done}`; page line `Placing 20 · cards 7/20` (`data-testid=fm2-bulk-progress`).
   Measured: **20 files → 2.67 s** (was ≈232 s); cards finished in the background (1 → 12/20 over the polls). Pictures are reviewable / approvable before their card exists.
2. **Choose-from-library race (MEDIUM)** — 300 ms debounce; each new request aborts the previous one (AbortController) and a sequence number drops any late answer.
3. **REQ-918 decision** — a chosen library picture is shared with every room within ±4″ of the same kind — library rooms and plan-derived rooms alike — on that room's option of the same category, level and furniture type (nearest option number). Fit options stay per room. A room's own choice is never overwritten; clearing / switching to a VV picture un-shares; Undo re-shares the old picture. "Also used in N rooms like this" counts the own group + every room that received the share.
4. **False ceiling** — the dialog opens with type = ceiling and room = Any.
5. **Tester residue** — 10 `tscheck-fm2*` flat types archived via Recently deleted (incl. 62e0247b01e1, 0dc8fb8415e6, 78196cb778f4, f17af77a3548); 73 tscheck / bulk-drop pictures archived + `test_only`. Card 0b7666601fca: no tag fixes, ceiling_type back to `peripheral cove` (original).
6. **Curation** (as Designer Kavya Iyer, Choose from library): **OWNER-3BHK 21.5% → 41.5%** (54 / 130 options; 17 VV). 26 new choices, each a card whose room, furniture type, level (CLIP) and size band (≤ room) match **and** that passed a visual review — 31 look-alikes were rejected by eye (ceiling not visible, wrong wardrobe, straight kitchen for U-shaped, …).
   Contact sheet: `curation_sheet.jpg`; list: `curation_choices.json`; script: `backend/scripts/fm2_curate_owner.py` (+ `fm2_contact_sheet.py`).
7. **Pack** — re-exported (v2): fit_cur 30 (notes + history stripped), fit_flat 1, eng0_pictures 22, all 26 chosen pictures are in the production pictures pack; MB23 boards 0. Double boot: `double_boot.json` — boot1 health 1.0 / 1.1 s, 0 tracebacks, 0 duplicates; boot2 1.0 s, 0 tracebacks, changed {}, duplicates {}.

## Tester round 2 (iteration_55 → 56) — minors closed
- Undo on a room that held a shared picture puts it back to following its source, using the source's current picture rather than the old one. Covered by test_twin_own_choice_then_undo_then_null (passes).
- The room warning (REQ-915) now fires, because option_ctx reads `kind` from fit_rooms. No room warning is shown for: ceiling close-ups on False ceiling options, tv_wall / wardrobe_wall pictures on Storage options, dining pictures on a Living and Dining room, and kids-room pictures on a bedroom. All 26 curated choices show 0 warnings, and coverage is still 41.5%.
- Rotated rooms: fit.inches() always stores a_in as the long side and b_in as the short side, so a rotated room already matches.
- The Choose dialog clears its grid as soon as a filter changes.
- Tests: test_fm2_retest + test_fm2_warnings + test_fm2_curation, 28/28 pass. yarn build compiles.
- Leftovers not from FM2, not touched: 10 `tscheck-p4lay-*` variant layouts and 2 `tscheck-fm1b-*` layouts.
