# SIM1 — Simple Add: Society → Tower → Flat (Dec 15)
Screens (staff nav "Societies & flats → Societies"): `/add/societies` → `/add/societies/:sid` (towers, "T1–T6" range, society uploads) → `/add/towers/:tid` (flats, tower uploads) → `/add/towers/:tid/flats/new` · `/add/flats/:fid`.
- Flat number → floor auto (303→3, 1704→17, G01→0; editable). 15 room tabs; each tap adds a section, auto-named (Master bedroom, Bedroom 2, Bedroom 3 · Bath 2), L × W in ft + in, rename / remove.
- "Same as flat …" copies rooms + sizes; "Copy to flats" takes codes or ranges with step (`403, 503–1503 step 100`); existing numbers are skipped.
- Uploads (YouTube / walkthrough link, 2D plan, 3D view) on society / tower / flat. Each flat shows what it inherits ("from Tower T1" / society name), with a per-flat hide switch, plus its own uploads. Meetings resolve flat → tower → society (films and walkthroughs use PRES1 most-specific-wins; plans add tower and society scopes after flat type). Hidden items are skipped.
- Save → "Ready to present" when the fitted options are built in the background (seconds).
- Editing rooms on a shared flat asks "Change only 303, or all N flats with the same details?".
- Delete = existing Recently deleted (archive + Undo), with the existing refusal reasons.
- Behind the scenes, identical rooms + sizes in one society share one hidden flat type (`layouts.sim_sig`); different ones get a new one (`S01`, `S02` …). The data goes into the existing sites / towers / floors / units / layouts / film_links / tour_links / plan_files. Existing data is untouched.
- Nav: Masters, Towers & flats (classic), Flat types, Flat search, Fitted options and the ENG0 proof are under "Advanced" (Owner / Designer only).
- Evidence: societies_1440.jpg, flat_edit_1440.jpg, add_flat_390.jpg. The DOM scan of the add-flat screen found none of the banned words.

## Fix round after Owner tester iteration_27 (Dec 15)
1. Edits on a flat are sent. The background "getting ready" poll now refreshes the status only and never resets the form. A late load after typing is ignored. Shared-edit question proven in the browser: "Change only 303, or all 3 flats…?" (only → 303 changes; all → every flat with those details changes).
2. SIM flats add their uploads up: the flat's own first, then the tower's, then the society's (minus hidden). This covers videos, walkthroughs and plans (extra 2D plans and 3D views carry captions). Old flats keep PRES1 most-specific-wins.
3. Walkthroughs are never hidden by a stored check: the iframe always renders, with the 12 s fallback card; the TV always renders too. A check now retries 3× with backoff before calling a link broken. Opening a meeting re-checks a bad link in the background (at most every 10 min). The Pearl tour was re-checked: "Plays inside VV", 200.
4. FM2b is hard-off. With Auto-fill OFF the workers claim nothing, every paid call is refused, and Regenerate / Generate missing return 423. The last FM2b call was at 13:27:23Z, in flight when the park request came; none since.
- Tests: test_sim1_retest_iter27 + simple_add + fixes + fm1_media pass 55/55. Build OK. Frozen PDFs 69/69 identical. Test residue archived.

## Fix round after Owner tester iteration_28 (Dec 15)
1. "Made for your flat" was empty for a new SIM flat. The fitted options and ranking were built before the designs were committed (my early `build_soon` in sim1). Fixes:
   - sim1 no longer builds early.
   - looks' prepare step rebuilds after `ensure_ready`.
   - `fit.stale()` also detects a ranking whose count differs from the active designs.
   - `fit_of` serves the stored doc and re-ranks in the background, so a meeting never blocks.
   - Repair: the only remaining stale fit docs belong to 2 deleted layouts. Tester layout 4736bfc90bd8 is now 24/24/24.
   - Proof: iteration_60. A new flat is ranked in about 12 s (72 = 72). The meeting shows 3 "Choose this style" cards per level.
2. e1_tests triage: before 20 failed / 149 passed, now 15 failed / 153 passed + 1 flaky error (p10 manifest passes alone).
   - Real regressions, fixed:
     - fm2_choose, fm2_vv_review and fm2_reuse: my FM2b regenerate experiment left 3 VV choices on OWNER options, and FM2b's extra options were visible in the studio and kit. Fixed: FM2b fully hidden while parked (studio too), 3 choices undone.
     - p4_sites: SIM floors left behind in Aranya tower A after test flats were deleted. Fixed: SIM floors tagged `sim`, empty ones hidden in the classic views.
     - p5_films: tester residue, 2 live films. Archived.
   - Stale test, updated: fm2_tag_cov expected 21.5%; the Owner-reviewed curation made it 40.8%.
   - Stale tests or environment, not touched (code unchanged since the deployed commit 6d069bc):
     - p4b_masters: styles 72 vs 15, 24 vs 5.
     - p6_selection (×3): catalogue, compare and check_fit data.
     - p7_confirm_pdf: review "price" key.
     - p8_editorial ×2, p8_selection_v2: editorial / PDF copy.
     - p10 find-flat: Aranya is now shown on the website.
     - p102_leads: missing tscheck-lock fixture.
     - migration ×2: /opt source file absent.
3. Tester minors fixed:
   - Archived families no longer block flat delete.
   - FM2 coverage skips archived layouts.
   - looks `activate_rev` None guard.
   - FM2b pictures hidden from the studio review row while parked.
- Checks: double boot clean (0 tracebacks, boot2 changed {}). 92/92 frozen PDFs identical. FM2b auto-fill off, 0 jobs. No live tscheck societies.
