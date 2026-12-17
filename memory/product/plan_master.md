# VV Interio — Master plan: phases → pockets (register)

Version: 17 Dec 2026. Owner rule: every piece of work is a pocket, and every pocket belongs to a phase. This file is the single register; the builder follows it in order.

## Pocket rules (apply to every pocket)
1. **One pocket = one small, self-contained change.** It has its own acceptance check and its own commit, tagged `[PHASE.N]`, and can be reverted on its own.
2. **No cross-pocket edits.** A pocket touches only the files in its scope. Shared files (App.js, auth, Present, payments) are touched only by a pocket that names them.
3. **Blocked pocket:** record the reason in this register and move to the next pocket. If a whole phase is blocked, move to the next phase.
4. **Closing a phase:** the builder's own tests pass, then the independent e2e test passes, then the register is marked done. No phase is "done" on builder evidence alone.
5. **Always true:**
   - no paid AI; FM2b off
   - add-only data changes, double-boot safe
   - frozen PDFs, chosen designs, assignments and production untouched unless the owner acts
   - live Experience switch Off, mediaBase empty until an approved host exists
   - LG kit, plain words, ≥44 px targets
6. **External input** (Experience-team packets): staged under `/tmp/marine/…` and SHA-checked. It is assigned to a named pocket and never patched in ad hoc.

## Done (independently tested)
- SIM1, SIM2: simple add, simple present
- CUS1–CUS5: families, payments, collections, WhatsApp
- EXP1–EXP3: Marine viewer integrated in preview
- DEDUP1
- FM2b-R, FM4-A, FM4-B: free pictures, +537 reviewed

## Remaining phases, in order

### P1 · QA1 — test health and zero spend (builder pockets done — ready for QA1.7, root)
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| QA1.1 | Paid-AI gate: fake AI responses, no provider credentials in the test env, outbound AI blocked, fake-call proof (a blocked call fails even if the test catches it) | Full suites run; ai_calls count and spend unchanged | Done (builder) | 669fd6b | memory/product/qa1/report.md §1; backend/e1_tests/test_qa1_zero_spend.py |
| QA1.2 | Classify all 21 failing older tests: real regression / stale expectation / isolation | Table with a reason for each | Done (builder) | 669fd6b | memory/product/qa1/report.md §2 |
| QA1.3 | Fix real regressions narrowly in app code | Proof per fix | Done (builder) | 669fd6b | memory/product/qa1/report.md §2 class (a) |
| QA1.4 | Update stale expectations, citing the phase that changed them | No test deleted | Done (builder) | 669fd6b | memory/product/qa1/report.md §2 class (b) |
| QA1.5 | Isolation: fixtures, locks, snapshots; make count checks relative | Parallel-safe | Done (builder) | 669fd6b | memory/product/qa1/report.md §2 class (c) |
| QA1.6 | Two clean default parallel runs; list every skip with its reason | Green twice | Done (builder) | 064b695 | memory/product/qa1/report.md §3–4; memory/product/qa1/skips.txt |
| QA1.7 | Independent e2e (regression sample) | Pass | Done (root, independent) | — | test_reports/iteration_45.json (12/12) |

### P2 · ASSET1 — asset library and cards (asset-first)
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| A1.1 | Write asset1/requirement.md + journeys.md | Docs | Done (builder) | f68560e | memory/product/asset1/requirement.md, journeys.md |
| A1.2 | Export optionType vocabulary → `vv_option_types.json` | Every engine type with category and size classes | Done (builder) | cf8cc97 | memory/product/asset1/vv_option_types.json |
| A1.3 | Export clearance rules the engine actually uses → `vv_clearance_rules.json` | Real thresholds; "not yet in engine" where absent; differences from the indicative values listed | Done (builder) | 467456c | memory/product/asset1/vv_clearance_rules.json |
| A1.4 | Asset-card JSON Schema + private measure-sheet schema; align with Experience `draft.schema.json` (A1.04) | Schema plus a diff note | Done (builder) | cecf916 | memory/product/asset1/asset_card.schema.json, measure_sheet.schema.json, schema_diff.md |
| A1.5 | Asset library screen (read-only over existing pictures, films, tours, plans, posters) with filters and search | Owner/Designer only | Done (builder) | 4e9afaf | /studio/assets; memory/product/asset1/a112_library.jpeg |
| A1.6 | Draft importer: Marine v2 (41), idempotent; retire/replace keeps history; in-place byte change refused; unknown values blank; poster exactly once | Fixture tests, including the A1.007 rules | Done (builder) | 4e9afaf | e1_tests/test_tscheck_asset1.py (5 pass). Created the 41 Marine drafts in asset_cards: Owner import 16 Dec 08:05 UTC from /tmp/marine/v2/manifest.json (ab15c839…6e8); re-keyed to stable variant IDs 12:14, logged in each card history, no file bytes changed |
| A1.7 | Owner review of drafts: approve/reject, licence checked separately | Approved assets join the library | Done (builder) | 4e9afaf | e1_tests/test_tscheck_asset1.py |
| A1.8 | "Suggested assets" per flat/room, ranked by the fit engine (exact → ±4″ → ±12% → clearance) | Ranking matches the fit API | Done (builder) | 4e9afaf | e1_tests/test_tscheck_asset1.py::test_suggest_ranked_and_assign_undo |
| A1.9 | One-tap assign via EXISTING links (project / tower / flat type / flat, per level) + Undo | No new precedence; Present unchanged until assigned | Done (builder) | 4e9afaf | e1_tests/test_tscheck_asset1.py::test_suggest_ranked_and_assign_undo |
| A1.10 | Worked sample room (Marine master) + spacing-overlay proposal | Docs | Done (builder) | 7a34a0b | memory/product/asset1/sample_room_master.json, spacing_overlay_proposal.md |
| A1.12 | Card completeness for the 20-tag picture cards (fit_cards 2,479). Gaps found 17 Dec: quality score empty on all 2,479; materials missing 318; colours missing 91; 44 cards missing level/style/camera angle/India fit. Fill truthfully with preview-only local models + visual spot-review. Anything unknown stays blank and is flagged "needs review", never guessed. Add a completeness column to the library. | 0 silent blanks; every gap either filled or flagged | Done (builder) | 823c7b9 | memory/product/asset1/a112_report.md (0 silent blanks; 155 cards flagged; 0 placements changed) |
| A1.11 | Independent e2e (covers A1.12) | Pass | Done (root, independent) | — | test_reports/iteration_45.json (12/12) |

ASSET1 notes: A1.5–A1.9 share one backend module (`backend/asset1.py`), so they are one commit with all five tags (rule 1 exception, recorded). EXP4 work in progress (Marine 004/005/007 edits + reply_005) is parked in `git stash` "EXP4-wip" until P3.

### P3 · EXP4 — Marine viewer fixes + Reply 005
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| E4.1 | Checkpoint | Tag | Done (builder) | tag exp4-checkpoint | git tag |
| E4.2 | 004: camera.diff + readability.css, merged by inspection | No overwrite | Done (builder) | d0574ed | reply_005 §1 |
| E4.3 | 005: short.css appended once | Zoom buttons clear of Plan/Enter; labels wrap | Done (builder) | c188dc2 | reply_005 §2; matrix/results.json |
| E4.4 | Check empty href/src; fix only if still present | 0 warnings | Done (builder) | 643b3ff | reply_005 §3; 0 viewer warnings in matrix console |
| E4.5 | 007: Auto Walk keeps its place (controls.js + spatial/index.jsx); 006 dependency marked blocked if needed | Never resumes by itself | Done (builder) — 006 dependency check pending; loaded-view tests deferred (mediaBase empty) | 6c93b8b | reply_005 §4 |
| E4.6 | Emulated matrix: 568×285 / 568×320 × insets 0/20/34; 390↔844 rotation; text 100/150/200% | Labelled as emulation | Done (builder) | d237faf | exp4/matrix/results.json + 8 screenshots |
| E4.7 | Reply 005: draft counts, importer differences, unknowns blank, vocabulary + clearance files | File ready for the owner | Done (builder) | 75adca8 | exp4/reply_005.md (§7 answers 008, §8 ASSET1 data) |
| E4.8 | Independent e2e | Pass | Done (root, independent) | — | test_reports/iteration_44.json (9/9) |

### P4 · SPACE1 — product sizes and spacing in Present (uses VV's own fit geometry now; Experience geometry when v3 cards arrive)
Before S1.1, two small pockets:
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| A1.13 | "Use for this room" label tells the truth. It applies to every room of that size (FM2 sharing), so the label says "Use for all rooms this size (N flats)" with the count. Undo is unchanged. No behaviour change. | The label and count match the affected rooms | Done (builder) | 23e2f43 | asset1/a113_label.jpeg ("Use for all rooms this size (258 flats)", GM C-1102 master bedroom); test_a113_use_label_counts_flats_reached; retired_checks.md + residue archived (a43b934) |
| H1 | Owner-only "Handoff downloads" in Studio. One ZIP of the current Experience-team handoff bundle: reply_005.md, vv_option_types.json, vv_clearance_rules.json, asset_card.schema.json, measure_sheet.schema.json, schema_diff.md, sample_room_master.json, plus SHA256SUMS. Auth-protected, not public, not in the sitemap. | Owner downloads it; other roles 403; signed-out 401 | Done (builder) | 79184e2 | asset1/h1_handoff.jpeg; e1_tests/test_tscheck_asset1.py::test_h1_handoff_zip_owner_only (7 files + SHA256SUMS verified; designer/consultant 403; signed-out 401) |
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| S1.1 | "Product sizes" toggle on Room by room sketches: footprint, W×D×H in ft-in and mm | Sizes match the fit engine | Done (builder) | be977a7 | space1/space1_present.jpeg, space1/sketch_sizes_spacing.png; sizes are the engine boxes (test_status_and_summary_agree_with_engine) |
| S1.2 | "Spacing" toggle: opening/use zones shaded, narrowest gap labelled | Zones match the clearance rules | Done (builder) | be977a7 | sketch ?spacing=1 shades walkway/opening zones, narrowest gap in bold ft-in + mm (test_layers_and_meeting_payload) |
| S1.3 | Status words Comfortable / Tight / Not workable (blue / amber / red, no green) | Agrees with the engine | Done (builder) | be977a7 | Comfortable / Tight / Not workable = engine pass / relaxed rule / walkway violation; blue / amber / red (test_status_and_summary_agree_with_engine) |
| S1.4 | Room summary: built area, free floor (sq ft, %), narrowest gap | Exact | Done (builder) | be977a7 | floor = L×W − voids, free = floor − furniture footprints (sq ft, %), narrowest gap (test checks free = floor − footprints) |
| S1.5 | Private quantity basis per item (rft / sqft / nos), staff-only, never on meeting / TV / PDF | Owner/Consultant only | Done (builder) | be977a7 | GET /api/fit/options/{oid}/quantities Owner + Consultant (designer 403, signed-out 401); shown only on Studio → Fit options; meeting / TV payload has no basis or quantity (test_quantities_owner_consultant_only) |
| S1.6 | Independent e2e | Pass | Done (root, independent) | — | e1_test_reports/iteration_46.json (7/7) |

### P5 · MB23R — mood boards: review and publish (no paid AI)
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| M1.1 | Review existing drafts in rounds of 60; contact sheets with reasons | ≤2 flawed per 60 approved | Done (builder) | 45c8130 | mb23r/rounds/ (10 contact sheets + decisions), rejects.json (73 with reasons), auto_qa.json, spot_check.md (2/60), mb23r_review.jpeg |
| M1.2 | Credits and colour palettes per board | Every board credited | Done (builder) | c4bfe3b | mb23r/credits_run.json (210/210 credited + palette, 0 short) |
| M1.3 | Publish approved boards to meetings / Inspiration | Only approved boards | Done (builder) | 5472034 | e1_tests/test_tscheck_mb23r_builder.py (2, restored next to the tester's test_tscheck_mb23r.py — 11 pass together, default and -n 4); originals_unchanged.json |
| M1.4 | Production pack add-only, with the approved posters only | Fresh-db, upgrade and double-boot proofs | Done (builder) | 72fd0b1 | mb23r/pack_proof.json (fresh / upgrade v5→v6 / double-boot; 0 existing changed; 210 approved, 0 drafts) |
| M1.5 | Independent e2e | Pass | Done (root, independent) | — | e1_test_reports/iteration_47.json (9/9) |

### P6 · FM5 — meeting polish
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| F5.1 | "Designs are ready" gentle note when preparation finishes mid-meeting | No reload | Done (builder) | a358c06 | InDesignChapter: quiet 5 s check while preparing; note "Your designs are ready · Show them" (designs-ready-note / designs-ready-show), never swaps cards mid-swipe |
| F5.2 | Share the family's Summary (loved designs, hearts) by private expiring link + WhatsApp tap | No prices; revocable | Done (builder) | a0c47b4 | share.py; /s/:token page; e1_tests/test_tscheck_fm5.py; fm5_share.jpeg, fm5_share_dialog.jpeg |
| F5.3 | Quick notes from "⋯" without leaving the meeting | Saved to Timeline | Done (builder) | b69d6d2 | POST /families/{fid}/notes; e1_tests/test_tscheck_fm5.py; fm5_note.jpeg |
| F5.4 | Independent e2e | Pass | Done (root, independent) | — | e1_test_reports/iteration_48.json (8/8). Note: a blank meeting note returns 422 (validation), not 400 — accepted, no code change |

Production: the Owner deployed after P6 (17 Dec), so P1–P6 are live at b2bpe.com.

### P7 · TOUR1 — Marine hosted tour + Atelier film into the library (Owner upload, 17 Dec) → [tour1/requirement.md](tour1/requirement.md)
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| T1.1 | Record the host check of `https://vv-interio-marine.quick-hare-6379.chatgpt.site/` (served at the file root with views/, gallery/, film.mp4; Range returns 200, so no 206; no CORS headers; OPTIONS preflight 405). mediaBase stays empty. | Re-runnable script output saved | Done (builder) | 5a4b3fd | scripts/tour1_host_check.py → tour1/host_check.md + host_check.json: embeddable yes; contract FAIL (Range 200, no CORS, OPTIONS 405, media.json path 404); 9 views 200; Atelier 206 + CORS *; mediaBase empty |
| T1.2 | Marine walkthrough in the Films & walkthroughs library, with 9 view links. Linked to no flat (the Owner links it). Add-only, plus a prod pack. | Plays inside VV; per-view links open the right view | Done (builder) | 9dcccf4 | tour1.py + scripts/tour1_seed.py (id tour1-marine, 9 views, cover = screenshot of ?view=pano, no_copies); hub 'Open walkthrough' player (tour1_marine_hub.jpeg: Guided walk → ?view=walk&auto=1 plays); placement_diff_before_after_t12.json (4273 flats, 0 changed, 0 with TOUR1); prod pack v7 tour1/pack_proof_t12.json (v6→v7 adds only +1 tour +1 cover asset; fresh 1st/2nd/concurrent; Owner rename + link kept); e1_tests/test_tscheck_tour1.py (3 pass) |
| T1.3 | Atelier film (public CDN URL, Range 206 + CORS *) as a Video in the library. Linked to no flat. Add-only, plus a prod pack. | Plays and seeks inside VV | Done (builder) | 48adb58 | id tour1-atelier (Video, direct_video: light Range check, never downloads the film; cover = frame 0:06); VV `<video>` player in hub + meeting (TourFrame); tour1/film_seek.md (seek 0.03–0.11 s, 3 trials); placement_diff_before_after_t13.json (0 changed); prod pack v7 tour1/pack_proof.json (v6→v7: +2 tours +2 cover assets only; fresh 1st +2 / 2nd +0 / concurrent; Owner rename + link kept); test_tscheck_tour1.py (4 pass) |
| T1.4 | Experience Centre "Hosted tour link" setting. While mediaBase is empty, /experience/marine embeds the hosted tour with view chips. Preview set to the Marine link; production default empty. | Off still 404; empty link keeps the pending state | Done (builder) | 05ff8a3 | PATCH /site/settings experience_tour_url (Owner; https, no credentials → "Use a full https link"); public experience.tour_url (preview scope only; live/Off → ""); site/HostedTour.jsx (9 chips ≥44 px, Open full screen); preview set to Marine root, mediaBase ""; tour1_exp_desktop/360/390.jpeg (0 small / off-screen / overlapping, 0 mediaBase requests); Q-1100 view load 0.21–0.39 s (3 trials); tour1/reply_006.md; test_tscheck_tour1.py (5 pass); tests/test_exp1_experience.py pub() ignores the new tour_url key (46 pass) |
| T1.5 | Independent e2e | Pass | Done (root, independent) | — | e1_test_reports/iteration_49.json (9/9) |
| T1.6 | Studio library player: the FM1 view-chip strip never runs past the card edge (scrolls with a visible fade) | Last chip (Downloads) reachable on desktop | Done (builder) | f61816c | Walkthrough.jsx ChipStrip only (walkthrough-rooms-strip, -fade-left / -fade-right); strip inside the card at 1440 / 1280 / 1024, Downloads → download.html; t16_chip_strip.jpeg |

### P8 · MBR2 — held mood boards rescue (243 held)
Shows each held board with the photos it still needs, then fills the gaps from free-licence sources only (Pixabay, Unsplash, Openverse, Wikimedia) with review by eye. Never Pinterest or Google Images, because they give no reuse licence. → [mbr2/requirement.md](mbr2/requirement.md). Pack version is **v8** (v7 = TOUR1). Edge-cut rejects counted in the DB at kickoff: 38 (37 "overflow: right-column photos cut at the poster edge" + 1 "spot-check: right-column photo cut"), not 40.

| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| R2.1 | Studio → Board library → **Held** tab: every held board (243) with code, style, room focus and "Still needs" as count + kind; per-style summary on top | No row says only "held"; Designer 403 on review, signed-out 401 | Done (builder) | 3bc14cc | scripts/mbr2_needs.py → db.mbr2_held (composer rules: hero ≤3 boards + bright, fresh others, kits); GET /api/mb23/held (studio; 401 signed out); 243 rows: 479 more photos + 9 hero photos, 0 tile / cut-out gaps; r21_held.jpeg |
| R2.2 | The 3 failed renders listed with the render error in plain words | 3 rows, plain words | Done (builder) | 1c22711 | /api/mb23/held → failed (latest job failed, not held): MB-093, MB-287, MB-386 — "The title “Maroon & Gold Heritage” / “Pondicherry French Quarter” is too long for the arch grid layout and runs past the poster edge"; Held tab section mb23-failed |
| R2.3 | Fix the template that cut right-column photos at the poster edge; re-render the edge-cut rejects as fresh drafts | Photos fully inside the frame; drafts await review | Done (builder) | c257dec | posters_templates.py scrapbook: fabric 290→270 px, r3 318→300 px, accent block 70→36 px; EDGE = 56 px rule + edge_ok() (0 boxes past it in all 8 templates); scripts/mbr2_rerender.py: 38 rejects (37 scrapbook + 1 washi) → draft, hidden, review kept in mb23_review_history, re-rendered v5 (38/38 done); e1_tests/test_tscheck_mbr2.py (5 pass) |
| R2.4 | Free-licence sourcing for open needs (Pixabay, Unsplash, Openverse, Wikimedia, VV own); contact-sheet review by eye, reason per reject; no author/source/licence → discarded; hero ≤ 3 boards | Every kept picture credited; unreachable / empty sources recorded here | Done (builder) | 7fdf72b | mbr2/sourcing.md: 148 approved (Pixabay 113, Wikimedia 24, Openverse 11); 1,687 auto-gate + 337 eye rejects with reasons + 2 no-rights discards; 11 sheets + dec_NN.json. **Recorded:** Openverse 2 searches HTTP error, low yield (49); Unsplash not usable (hotlink-only, posters need a stored copy); VV own: nothing new (all 197 Superseded); Wikimedia mostly museum / archive. Study, kids, kitchen, Pooja got very few new pictures. |
| R2.5 | Render the rescued drafts; review in rounds of 60 (M1.1 process) + own spot check | ≤ 2 flawed per 60 approved; never pad | Done (builder) | 34245cf | scripts/mbr2_rescue.py (composer rules; hero ≤3, others not shaping another board, share ≤1 photo): 134 of 243 held rescued, 109 stay held (Held tab recomputed: 248 more photos + 5 hero photos). Renders: 131 done, 3 failed QA (title overflow → failed list). Review mbr2/rounds/round_01..03 (+decisions): 169 reviewed → 146 approved, 23 rejected with reasons (wrong room in hero, too dark, empty room). Spot check 60 at large size: 2/60 flawed (MB-046, MB-419) → rejected (mbr2/spot_check.md). Final: **144 new approved** (108 rescued + 36 edge-fixed), 25 rejected. Credits + palette on all 144 (short: none). Guard: 210 approved / 210 renders / 163 non-library unchanged; ai_calls 1488 / ₹1,446.05 |
| R2.6 | Publish via MB_VISIBLE; pack v8 add-only (fresh, double run, upgrade over v7) | 210 approved + 163 non-library unchanged; spend unchanged | Done (builder) | e7f9280 | 144 new approvals visible (meetings 354 MB posters; drafts, held and rejected never shown). prod_pack v8: an id already shipped keeps its shipped copy → mbr2/pack_proof.json: v7→v8 +144 boards +144 renders +144 render assets, 0 removed / 0 changed; fresh 1st/2nd/concurrent, upgrade over v7 with Owner edits: 0 existing changed, 2 edits kept, 0 dup ids. MB23R and MBR2 review rounds kept apart (`/mb23/review?phase=MBR2`, Review tab toggle). Guard mbr2/guard_diff_before_final.json: 0 / 0 / 0 changed, ai_calls 1488 / ₹1,446.05. Suite: e1 255 pass; stale checks updated for the new library size (pres2 80 editorial, mb23r 210 → approved-in-DB, fm4b pack version); 2 pre-existing env failures: /opt/vv_source files missing (migration, p8 editorial refs) |
| R2.7 | Independent e2e | Pass | Done (root, independent) | — | e1_test_reports/iteration_50.json (10/10) |

### P9 · COST1 — quotation from measured quantities (design first, owner-visible plan)
Uses the S1.5 quantities and the rate book; pricing stays private. → [cost1/requirement.md](cost1/requirement.md), [cost1/journeys.md](cost1/journeys.md)
| Pocket | Scope | Accept | Status | Commit | Evidence |
|---|---|---|---|---|---|
| C1.0 | QA: restore /opt/vv_source from the Owner's uploads if still available; otherwise make the 3 dependent tests skip with a recorded reason (never silent pass) | Suite has 0 environment failures | Done (builder) | 938e266 | Restored to /opt/vv_source from the Owner's uploads: VV-Interio_Interactive-Whole-Flat-Catalogue.html (artifact 5f172564…, matches the manifest), VV-Interio_False-Ceiling-Catalogue.html (32c8b424…), VV_Interior_V3_Build_Data.json (61a5eba8…) → test_tscheck_migration 4 pass, tests/test_vv_phase1 + phase9a 24 pass. Not in the uploads: design_refs/moodboard_refs (9 boards) → p8_editorial ref check skips with an ENV reason (qa1/skips.txt), never passes |
| C1.1 | Quotation engine (backend): lines from chosen design × applied measurements × rate book mid at level; retained ₹0; off/out-of-scope excluded; GST on top after discount | Hand recompute = total to the paisa | Done (builder) | 556de71 | quotes.py: lines = selprice.engine (retained ₹0, switched-off / out-of-scope left out) × SPACE1 BASIS (wardrobe sqft = shorter wall × measured H or 7 ft; kitchen rft = L+W; TV rft = TV wall ≤10 ft; crockery/display/shoe rft ≤6 ft; ceiling sqft = L×W; rest nos) × rate book mid at the look's level (₹10); measured = rooms in an applied CUS1 measurement, else plan size + "Not measured yet"; GST on top after discount via cus2.deal_calc; Q-YYYY-NNNN (db.counters); test_tscheck_cost1.py 5 pass (3 levels hand recompute = 0 paise) |
| C1.2 | Quotation tab on the family profile (money roles), Make quotation, lines by room, "Not measured yet" | JRN-770–774 | Done (builder) | d1a0f7a | Family profile → Quotation section (Owner / Consultant / Estimator only; hidden for Designer / Front desk): lines by room with spec, "Not measured yet", "Keeping their own"; quantity edit (old → new + who/when in edits[]); rate change Owner / Estimator only with a reason (Consultant 403, no reason 400); discount ≤ subtotal; totals recomputed; c12_quote.jpeg; test 6 pass |
| C1.3 | Line edits (rate needs a reason; qty old→new), discount guard, Send freezes, next version | JRN-775–778 | Done (builder) | a77970a | POST /quotations/{id}/send freezes (status sent, sent_at/by; UI "Sent … · frozen"); any line / discount edit on a sent version opens the next draft (v2 based_on 1; later edits land on that same draft; v3 after v2 is sent); sent docs byte-identical after edits; Timeline "Quotation Q-… v1 sent · total ₹…" / "v2 started from sent v1" (money roles only: "Quotation " in MONEY_EVENTS); test 7 pass |
| C1.4 | Quotation PDF (sales only), no internal fields | JRN-779, rendered pages reviewed by eye | Done (builder) | 42fec58 | pdf_quote.py (reportlab, the estimate PDF's fonts; no new package): header (number · version · family · flat · design · level · status · rate book), lines by room with spec + "Not measured yet", totals block kept together at the end, terms, footer "Page n of N" (two-pass); GET /quotations/{id}/pdf (sales roles; 401 signed out); Download PDF button; pages rendered to images and checked by eye — no clipping (cost1/c14_pdf_pages.jpg, 4 pages); test 8 pass (page n of N on every page, no word past the page edge, totals = API) |
| C1.5 | Use as deal value (+ payments confirm), Timeline entries | JRN-780–781 | Done (builder) | b5564f9 | POST /quotations/{id}/use-as-deal: Owner / Consultant (Estimator 403) → cus2.put_deal with value = subtotal, discount, GST % (existing deal rules; % milestones follow the new total, ₹ milestones kept); receipts exist → 409 "This family already has N receipt(s)… Confirm to go ahead", nothing changes until confirm; receipts byte-identical after; Timeline "Quotation … used as the deal value" hidden from non-money roles; UI button + confirm dialog, Payments section refreshes (c15_use_deal.jpeg); test 10 pass |
| C1.6 | Privacy sweep: Designer / Front desk / signed-out; Present / TV / share clean | JRN-782–784 | Done (builder) | 592e59a | Designer / Front desk 403 on list, make, open, edit, PDF; signed-out 401; Estimator + Consultant 200; the profile hides the Quotation section for other roles; share page, customise, posters, InDesign payloads carry no quotation number or the word; only quotes.py (+ archive_residue) read db.quotations — Present / TV / share / selection PDFs never do; Timeline quotation lines are money-only (MONEY_EVENTS); tscheck families' quotations archived by archive_residue; test 11 pass |
| C1.7 | Independent e2e | Pass (root) | Done (root, independent) | — | e1_test_reports/iteration_51.json (11/11). Housekeeping: tester families 2fd161634fec, f6b3f6d4f890 archived (+ their 2 quotations) via archive_residue; fm2_reuse parallel-safe (dc2eb8d: shared fm2 lock + re-sign-in) → full e1 281 pass, 9 skip, 0 fail |

### P11 · POL1 — quotation compare + WhatsApp link, picture-card review queue → [pol1/requirement.md](pol1/requirement.md)
| Pocket | Scope | Status | Commit | Evidence |
|---|---|---|---|---|
| P1.1 | Quotation version compare | Done (builder) | 5fa0bd6 | GET /quotations/{id}/compare/{other} (money roles; same number only, order-free): lines matched by line id → added / removed / changed (qty and/or rate, old → new, ₹ diff, rate reason) + subtotal / discount / taxable / GST / total old → new (diff). Additive: POST /quotations/{id}/lines (add by hand) and DELETE /quotations/{id}/lines/{lid}?reason= (Owner / Estimator, reason required, Consultant 403; a sent version saves as the next version; removed lines kept on the version; Timeline). PDF escapes hand-typed text. UI: Quotation → Add a line, Remove, Compare versions (screenshot p11_compare.jpeg: 1 added · 1 quantity, total +₹73,868). e1_tests/test_tscheck_pol1.py 5 pass; COST1 suites 12 pass |
| P1.2 | Quotation private link + WhatsApp (receipt-link pattern) | Done (builder) | e39ff97 | quote_links.py (CUS4 receipt-link pattern + FM5 hashing): POST /quotations/{id}/links (money roles; draft → 400 "Send the quotation first"; no mobile → "Add a mobile number first") stores only sha256(token) in quote_links, 7-day expiry, returns the token once + wa.me URL (EN + HI, studio sign-off, nothing sent by VV); GET …/links (Active / Expired / Revoked, opens); POST …/links/{lid}/revoke. Timeline: "… link opened in WhatsApp" / "… link revoked". Public (no sign-in): GET /api/public/q/{token} (client fields only: no staff names, edits, rate reasons, internal ids) + /pdf (inline), both no-store + X-Robots-Tag noindex; revoked / expired / unknown / archived → 410 "This link is no longer active". Page /q/:token (meta robots noindex; stacked lines, no sideways scroll at 390 px); robots.txt Disallow /q/; not in sitemap. Staff: Quotation → Send on WhatsApp, Links (active until … · opened n×, Revoke). archive_residue also revokes + archives tscheck quote_links. Screenshots q_top / q_totals / q_mobile2 / staff_links; e1_tests/test_tscheck_pol1.py 11 pass |
| P1.3 | Needs-review queue for the flagged picture cards | Done (builder) | 006091b | review_queue.py (Owner only; Consultant / Designer / Front desk 403, signed-out 401): GET /asset1/review lists every live fit_card with a blank or flagged tag (155 today: 154 materials + 1 camera angle) with its picture (library picture, or the VV original) and each such field + its vocabulary; POST /asset1/review/{card} fills (validated against the vocabulary; numbers 0–1) or confirms a field, sets field_reviews.{field} = who + when, pulls the flag, logs to card_reviews; the card leaves the queue when nothing is left; POST …/undo restores the old value and its flag. Writes touch fit_cards fields only. Proof: scripts/pol1_review_proof.py → memory/product/pol1/p13_placements_diff.json: 23 placement / meeting / Present collections (fit_rooms, indesign_styles, boards, poster_renders, pictures, packages, present_sessions, tv_links, share_links …) hashed before and after fill + confirm on a tscheck card and confirm + undo on a real card → 0 changed; the real card's tags identical after undo. UI: Studio → Assets → Needs review (screenshot review.jpeg: 155 cards, pictures, chips, Save / Confirm as is, Recently reviewed + Undo). archive_residue archives tscheck fit_cards + their card_reviews. e1_tests/test_tscheck_pol1.py 19 pass. Follow-up from test_reports/iteration_70.json (52/52 API, all JRN pass, 2 minor issues): undo takes ?field= (each Recently-reviewed row undoes its own field; only the latest row per card + field shows Undo; the earlier review record comes back); an older sent version's link page says "The studio has since sent version N" (additive newer_version); footer contrast raised. Pocket suite 21 pass; full e1 305 pass / 9 skip before the follow-up |
| P1.4 | Independent e2e | Done (root, independent) | — | e1_test_reports/iteration_53.json (7/7, no bugs). Full e1 suite on HEAD 1150b73 before P12: 311 passed, 9 skipped, 0 failed (572 s) |

### P12 · POL2 — Estimator quotations page + link-opened notice → [pol2/requirement.md](pol2/requirement.md)
| Pocket | Scope | Status |
|---|---|---|
| P2.1 | Studio → Quotations list + Estimator quotation page (additive API) | Open | | |
| P2.2 | Link first-open record, "Opened / Not opened yet", Timeline line | Open | | |
| P2.3 | Independent e2e | Root | | |

### P10 · APP1 — VV Studio staff mobile app (Expo, mirrors web; e1_expo_frontend_dev) → [app1/requirement.md](app1/requirement.md)
Built in /app/mobile/ against the existing /api, with no backend changes. Client app comes later. Independent e2e runs on the Expo web preview; the physical phone check is human.
**Status: Done (root, independent)** — e1_test_reports/iteration_52.json 11/12; the 12th was a one-off sign-in timeout that passed on rerun.

### Blocked (external)
- **HOST1 / Report B:** 85 media checks, 9 blocked pockets, Furnished pins, both films, downloads. Waits on the approved HTTPS media root from the Experience team.
  - 008 (16 Dec): their public V1 tour host is NOT usable as mediaBase. Its manifest returns 404, CORS fails from the VV preview, range reads return the whole file, and GLBs come back as a generic type. mediaBase stays empty.
  - Their local HTTPS rehearsal passed (61 files, 122 preflights, 16 seeks), but it does not close Report B.
  - E4.7 Reply 005 must answer 008: the preview origin `https://vv-interiors--7a7aqah4.preview.emergentagent.com`, QA1 sign-off status, and the vocabulary + clearance files with their revision. Unknowns are preserved.
- **Physical Android checks:** wait on an owner device or tester.
- **Pooja pictures:** wait on the studio's own photos (free sources are exhausted).
