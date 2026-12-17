# MBR5 fix handoff (for a fresh builder session), written 18 Dec

## Why a handoff
Root's M5.6 independent check failed on content (`/app/e1_test_reports/iteration_61.json`): 3 of 15 MBR5 boards were flawed when viewed at full resolution. My MBR5 review was **not** at full resolution: pictures were viewed 2×2 at 640 px, boards one at a time at 600–800 px. The fix needs every board viewed at 2160 px (about 6k tokens per image), which my remaining context can't hold. Do this in a fresh session.

## State right now (all committed; last commit `5c835ac`)
- Approved 436 = 415 + 21 MBR5. Held 11. Inspiration gallery shows 436 (`GET /api/inspiration/boards`).
- AI spend: shared cap ₹2,100 (`backend/mbr3_ai.py` `CAP_INR`), spent ₹1,983.52; mbr5 ₹511.28 / 83 images. Switches mbr3, mbr4 and mbr5 are all OFF. **No new spend for this fix.**
- Pack v13 (`backend/prod_pack.py`, `backend/seed_data/production_pack.json.gz`): 385 FOOT1 swaps + MB-002 fix. AI pictures regex `^mbr[345]`.
- MBR5 boards are `mbr5: "rescued"`; review phase MBR5 (round 1 = Master bedroom + Living, round 2 = Dining + Kitchen). Evidence lives in `memory/product/mbr5/`.

## Root's 5 pockets (one commit each, no AI spend)
1. **3 flawed boards.** Recompose from clean, correct pictures and re-review at FULL resolution, or reject with a reason.
   - MB-512: tile r2 has a framed print of a seated woman's silhouette.
   - MB-190: framed "Creation of Adam" hands sketch; its title is clipped to "MINIMAI".
   - MB-506: the hero is a cafe or lobby (a "Paris CAFE" clock, figurative art, a face profile); r5 is a text poster. **Also reject those source pictures** (`pictures.status = "Rejected"` plus a `mbr3_review` reason) so they can't be reused. MB-506 was already recomposed once in M5.3 (`scripts/mbr3_fix.py`), and that recomposition picked these.
2. **Arch title width.** Long titles run into the first swatch. MB-190 is clipped; MB-506, MB-359, MB-123 and MB-407 touch it.
   - Templates: `backend/posters_templates.py`. Title fitting and QA run in `PT.FIT_JS`, used by `posters_render.render_one`. Make the title shrink-to-fit or wrap in arch templates.
   - Find affected approved arch boards **by measurement**: in `render_one`, after `page.set_content`, evaluate the title element's `getBoundingClientRect()` against the first swatch's rect. The `.mark` box capture added in FOOT1 (`mark_box`) shows how.
   - Re-render them the FOOT1 way: `scripts/foot1.py` (suffixed held renders `rid_suffix` + `hold`, then `diff` with a mask, then `apply`). Generalise the mask from the footer box to the title band, the measured title rect padded and snapped to 16 px. "Pixel-identical outside the title band"; any other difference keeps the old render.
   - **Careful:** those boards' credited render is already a `-f1` render. Use a new suffix (e.g. `-t1`) and set `foot1_of`-style lineage, so the pack's swap logic chains correctly (prod may hold the v8 render, the -f1 swap, or the -t1 swap).
3. **Full-resolution re-review** of all 21 MBR5 boards at 2160 px, each on its own (crop tiles, never downscale), plus every MBR5 AI picture in use.
   - Rules: no human or deity figures in framed art in AI pictures, no text, no commercial interiors, and the main photo must be a home room of the right kind.
   - Tools: `/tmp/rend.py` and `/tmp/pics.py` are gone after a restart. Board renders are `poster_renders.asset_id` → `storage.get_object(asset variants.original.path)`; render 2160×2700. Picture assets are `pictures.asset_id`, original 1600 px.
   - Slot → picture mapping: `posters.assign(board, posters.poster_of(board))[1]` gives `{slot: {picture_id}}`.
4. **MB-474** "Goan Coastal Porch" (a Dining board): rename to a dining-fit title, setting `name_was`. Check it fits the arch title box after pocket 2. Re-render it (new suffix), and swap it like pocket 2.
5. **Pack v14.** Add-only. Bump `VERSION`.
   - For the re-rendered boards, add guarded swaps. `apply_swaps` checks `was` = the hash of the board as the pack leaves it, **and** `old` = its current credited render. With chained swaps, either keep a v12 -f1 swap followed by a -t1 swap whose `was` is the post-f1 doc, or extend `apply_swaps` to accept a list of acceptable `old` ids.
   - Proofs: `scripts/foot1_pack_proof.py V8 V13 OUT`, `scripts/mbr3_pack_proof.py V8 OUT`, `scripts/mbr3_fix_proof.py V8`.
   - Guard: `scripts/mbr2_guard.py snap NAME` / `diff A B`. Expect only the intended board and render changes, plus 0 non-library changes.

## Useful scripts / facts
- Recompose without spend: `scripts/mbr3_fix.py CODE EXCLUDE_IDS` (strict room class, overlap ≤1 with approved and MBR4 drafts; add MBR5 drafts to its overlap set if recomposing several).
- Reject a board: set `mb23_status: rejected`, `hidden: True`, and `mb23_review` with phase "mbr5", a numeric round and a reason (never a string round; the review endpoint sorts rounds). Clear the gallery cache with `pres2._cache.clear()`; the mb23 decide route does this.
- Credits after any recompose or approve: `MB_CODES=... python scripts/mb23r_review.py credits`.
- Decide a round: `python scripts/mb23r_review.py decide round.json` (`{"round", "phase": "mbr5", "codes", "rejects": {code: reason}}`).
- Tests: `e1_tests/test_tscheck_mbr5.py` asserts 21 MBR5 approved, rounds 15/1 and 6/1, pack ≥ v13, and the v12→v13 diff. Update or scope these when boards are rejected.
- Rules: QA1 (tests never call paid AI), no new packages, mobile untouched, no deploy, do not edit the backend while the full e1 suite runs (~12 min, `cd backend && python -m pytest -q e1_tests`).
- Also on hold: P21 VIBE1 docs in `/app/memory/product/vibe1/`.

## Session 2 (M5.7) — status
All five pockets are builder-done. Commits: 4cdc71a (a), 368a763 (b), f0116b1 (d), 28b6e8e…ba88066 (c batches), c59ed0f (e).
- **a:** MB-512, MB-190 and MB-506 were rejected (round 3). MB-506's cafe hero `c1dd55cefecc` is `reuse_blocked`, not Rejected, because approved **MB-216 uses the same picture** (open question for root).
- **b:** `scripts/title1.py` covers measure, render, diff and apply. 154 of 167 arch boards overlapped, and after the fix the overlap is 0. 154 `-t1` renders are identical outside the title band. `FIT_JS` now reports any text intersecting an `.arch`, and `render_one` fails QA on it.
- **c:** full-resolution re-review (`review_fullres.json`). 13 of 18 had flaws: 6 were recomposed and re-approved, 7 rejected (round 4). The blocked pictures are tagged `reuse_blocked`. MBR5 AI `e6db9c68b470` and `3797e67d40df` are Rejected.
- **d:** MB-474 is renamed "Goan Coastal Dining", with `name_was` kept.
- **e:** pack v14 builds on what production actually holds (v8 ids in `seed_data/shipped_v8_ids.json`). Proof is in `mbr5/pack_proof_v14.json` (ok) and the guard in `mbr5/guard_m57.json` (0 non-target).
- **Counts:** approved 436 → 426 → **424** after M5.7g (the tester iteration_77 findings led to rejecting MB-474 and MB-123). Held 11 (unchanged). MBR5 now has **9 approved of 21**.

- **M5.7h:** MB-216 rejected; MB-432 recomposed v6 and re-approved; 8 Porch boards retitled (`-n1`); pack **v15** with 10 guarded fixes. Approved **423**, held 11. Open for root: 85 older pictures are on more than 3 approved boards.
