# REL2 — Perfect pass + sign-off (Phase 24)

Phase version: phase-24 (rel2). Plan: /app/memory/product/plan_perfect.md → 24. Follows phases 13–23 (FIX1, VVC1, VVC2, GAL1, IND2, INSP5, HRT1, BOOK2, HJ2, HJ3, APP4a/b). Builds on REL1 (rel1/production_pack.md, signoff.md, audits.md, audit_roles.md, preexisting.md) and TST1. HJ2's final approval happens in parallel and is not part of this phase. Product rules: overview.md.

## Goal
Everything built in phases 13–23 is proven together, quick and safe. Every known test failure is resolved: the app is fixed or the test is rewritten, never just skipped. The older health findings are fixed. The production pack lists exactly what the Owner must do after publishing, and every step can be undone. The Owner gets a short sign-off checklist and a 15-minute demo script.

## Decisions (CTO)
- **Known failing tests:**
  - The tests: `pres1::test_films…`, `pres2::test_colours…`, `pres3` delete, `pres4::test_frozen_pdf_identical`, `insp1::test_old_contracts_kept`, `test_tscheck_hrt1_gaps` (2), and the VVC1/VVC2 shared-phone clash.
  - For each: reproduce it and find the cause. If the app is wrong, fix the app in a small pocket. If the test is stale (deleted fixture or old contract), rewrite it against its own fixture and the live rule.
  - Retire a test only with a written reason in `tst1/retired.md`.
  - Then run the whole backend suite in one uninterrupted command, if the pod allows; otherwise in documented chunks with every failure rerun serially. Report the exact counts.
- **Older health findings:**
  - CAT1's derived-row delete/rebuild becomes idempotent upserts with no gap where readers see an empty set.
  - `fit.all_cards` and `looks.py` get Mongo projections, and their N+1 queries are batched.
  - The `mas1.drop_orphans` warning is resolved.
  - Unused ML packages are removed only when grep proves nothing imports them. `rapidocr` and the OCR stack stay.
  - `.env` stays git-ignored, as intended.
- **Speed budget (warm, preview):**
  - Present chapter switch ≤ 700 ms.
  - Studio model page ≤ 1.5 s.
  - VV Customers list of 604 ≤ 1.5 s.
  - Tower page of 144 flats ≤ 1.5 s.
  - Heart ≤ 700 ms.
  - Draft book PDF ≤ 20 s.
  - Every image viewer step ≤ 200 ms.
  - Measured in a table; fix anything over budget.
- **528-flat load:** a uitest full-size Veena Vatika fixture (Aqua 48, Marine 144, Olive 144, Pearl 72, Aries 72, Orion 48 = 528, multiple models per tower). Measure tower pages, the flat picker, Customers, copy preview and pack readers against the budget. Drop it afterwards, keeping the script.
- **Privacy and roles:**
  - Re-run the REL1 role matrix for every route added in phases 13–23 (gal1, ind2, insp5 media, hrt1, book2, hj2, hj3, vvc1/vvc2, app endpoints). Every route needs auth or a TV/share token.
  - Public and TV responses never carry prices, phones, family names (TV/share) or non-approved jewels.
  - Write the results to `rel2/audit_roles.md`.
- **Paid AI audit:** list every caller of the Universal Key. Each one must be behind its switch with a cap, with no startup, scheduled or background caller (HJ runs only when started by hand). The test gate blocks every call. Write `rel2/ai_audit.md`.
- **Lightness:**
  - Bundle size per route; lazy-load the heavy viewers (three, model-viewer, PDF).
  - API payload sizes on the main screens.
  - No unused dependencies added in phases 13–23.
  - Write `rel2/lightness.md`.
- **Visual polish, wording, empty/error states:**
  - Screenshot sweep at 1280, 1024, 768, 390 and TV 1920 for every chapter and the main Studio and VV pages.
  - Fix clipping, overlap, contrast below 4.5:1, mixed wording ("Choose items" leftovers, "Couldn't …" messages consistent) and missing empty or error states.
  - Write `rel2/polish.md` with before/after shots.
- **Production pack (`rel1/production_pack.md` → updated):** for each step, state what, why, when, how to check it and how to undo it.
  - Environment do-not-copy list, including GAL1_ALLOW_LOOPBACK.
  - New indexes (`open_key` partial unique, and others), safe on existing data.
  - The one-time HJ library export/import bundle.
  - The Supabase trial status in production (off until started).
  - Gallery import on the real models (Owner runs "Import from link" for each model).
  - Fixture cleanup does nothing in production.
- **Deploy health check:** run it (no deploy). Fix new findings and list the remaining ones with reasons.
- **Owner material:**
  - `rel2/signoff.md`: about 25 human checks across web, TV and phone, each with steps and the expected result.
  - The real-phone checklist merged into one list.
  - `rel2/demo_script.md`: a 15-minute meeting demo, customer → profile → Present → gallery → InDesign → Inspiration → Jewels → Heart → book → Confirm.
  - `rel2/docs_index.md`: one page linking every product doc.
  - `rel2/rollback.md`: how to roll back to before phase 13 (git commits) and which data is additive.
- **Fixtures:** keep one uitest set per area for the Owner's sign-off, listed in `rel2/fixtures.md` without tokens, and drop the rest with their own drop helpers. Never touch real data.
- **Isolation:** small pockets. Every app change gets its own commit and test. Take before/after SHA snapshots of the older books, frozen and version PDFs (0 diff). No deploy, no paid AI in tests.

## Functional requirements
- REQ-2321 [always] Each previously failing test shall pass, or be retired with a written reason in `tst1/retired.md`.
- REQ-2322 [always] The full backend suite shall be reported with exact pass/fail counts.
- REQ-2323 [always] CAT1 derived rows shall be updated by idempotent upserts.
- REQ-2324 [unwanted] If a CAT1 rebuild runs while a reader queries, then the reader shall still see the previous rows.
- REQ-2325 [always] `fit.all_cards` and `looks.py` shall read with projections and without per-item queries.
- REQ-2326 [always] Every screen in the speed budget shall meet its budget, measured warm on preview.
- REQ-2327 [always] With 528 flats, tower pages, the flat picker, Customers and copy preview shall meet the speed budget.
- REQ-2328 [always] Every route added in phases 13–23 shall require staff auth or a valid TV/share token.
- REQ-2329 [unwanted] If a role lacks access to a route, then the system shall answer 403.
- REQ-2330 [always] Public and TV responses shall carry no prices, phone numbers or non-approved jewels.
- REQ-2331 [always] Every Universal Key caller shall be behind its feature switch and cap.
- REQ-2332 [always] No Universal Key call shall start at startup, on a schedule or in the background without a manual start.
- REQ-2333 [always] Heavy viewers (3D, PDF) shall load only when opened.
- REQ-2334 [always] Every chapter and main page shall show readable text with contrast ≥ 4.5:1 and no clipping at 1280, 1024, 768, 390 and TV.
- REQ-2335 [always] User-facing wording shall be consistent: "Heart", "Couldn't … — try again", and no "Choose items".
- REQ-2336 [always] Every list and chapter shall have an empty state and an error state.
- REQ-2337 [always] The production pack shall list what, why, when, how to check and how to undo for every one-time step.
- REQ-2338 [always] The deploy health check shall pass, or each remaining finding shall be listed with a reason.
- REQ-2339 [always] The Owner sign-off, demo script, docs index, rollback note and fixture list shall exist under `rel2/`.
- REQ-2340 [always] Older books, frozen PDFs and stored version PDFs shall be byte-identical before and after this phase.

## Quality
Q-1973 Tag: Rel.Suite  Scale: failing backend tests at the end  Meter: full run  Must: 0 (retired ones listed)  Plan: 0
Q-1974 Tag: Rel.Speed  Scale: screens over budget  Meter: timing table, 3 runs each  Must: 0  Plan: 0
Q-1975 Tag: Rel.Load  Scale: s tower page with 144 flats (528-flat project)  Meter: timing  Must: ≤ 2  Plan: ≤ 1.5
Q-1976 Tag: Rel.Roles  Scale: routes without auth or with a role leak  Meter: role matrix script  Must: 0  Plan: 0
Q-1977 Tag: Rel.AI  Scale: AI calls during the full test run  Meter: ledger + gate counter  Must: 0  Plan: 0
Q-1978 Tag: Rel.Bundle  Scale: KB gzipped initial JS for /present  Meter: build stats  Must: ≤ 900  Plan: ≤ 600 (estimate; report the real number)
Q-1979 Tag: Rel.Polish  Scale: visual defects open after the sweep  Meter: screenshot review  Must: 0 high/medium  Plan: 0
Q-1980 Tag: Rel.Kept  Scale: byte differences in older books / frozen / version PDFs  Meter: SHA snapshot  Must: 0  Plan: 0
