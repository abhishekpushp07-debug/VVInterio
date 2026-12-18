# REL1 — the ~65 remaining failures are pre-existing

Method: the failing files (34) were run serially (`-n 0`) on HEAD and on a git worktree of 3dccef3 (the commit before 54c69e0). The old backend ran on :8002 against the same DB, with boot trimmed to the read-only steps (no seeds, workers or schedulers). SUPA tests were excluded, so the trial bucket was never touched. REL1/PRE5/COPY1/BOOK1 fixtures were seeded during both runs.

Result: **69 failing nodes fail on both** (identical sets). One HEAD-only failure: `tests/test_cus4.py::test_month_pack_exact` returned 502 because HEAD went through the preview ingress and the 692 MB pack takes about 62 s, over the 60 s ingress limit. Run directly on :8001, `tests/test_cus4.py` passes 12/12. REL1 caused none of these.

| Test | Fails before REL1 too | Reason |
|---|---|---|
| `e1_tests/test_t1_m57h.py::test_25f9_boards` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_t1_m57h.py::test_mb432_present` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_t1_m57h.py::test_paid_ai` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_t1_m57h.py::test_repeats_report` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_t1_m57h.py::test_retitles_api` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_t1_m57h.py::test_retitles_db` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_t1_m57h.py::test_retitles_library` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_t1_m57h.py::test_total_423` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_cat1.py::test_c117_category_coverage_from_item_data` | yes | Board library / category counts moved (MBR6 hold: 282 approved, not 423) |
| `e1_tests/test_tscheck_cat1.py::test_c15_migration_no_loss_guard_and_live_labels` | yes | Leftover test board `tscheck-mb23r-1` (style 'tscheck') shows as 1 unmapped style |
| `e1_tests/test_tscheck_cat1_gallery.py::test_coverage_and_ignore` | yes | Board library / category counts moved (MBR6 hold: 282 approved, not 423) |
| `e1_tests/test_tscheck_cat1_gallery.py::test_jrn941_gallery_category_live_and_filter` | yes | Board library / category counts moved (MBR6 hold: 282 approved, not 423) |
| `e1_tests/test_tscheck_cat1_tags.py::test_jrn947_949_migration_and_order` | yes | Leftover test board `tscheck-mb23r-1` (style 'tscheck') shows as 1 unmapped style |
| `e1_tests/test_tscheck_fm4b_http.py::test_paid_off_and_spend` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_foot1.py::test_meeting_shows_footer_fixed_posters` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1.py::test_no_paid_calls` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_foot1.py::test_reviewed_posters_moved_to_footer_fixed_render` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_footer_once[MB-001]` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_footer_once[MB-002]` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_footer_once[MB-063]` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_footer_once[MB-176]` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_footer_once[MB-529]` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_held` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_meeting_count` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_foot1_sdet.py::test_spend_rights` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_m57_t1.py::test_gallery_approved_present` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_m57_t1.py::test_gallery_total` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_m57_t1.py::test_library` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr2_sdet.py::test_meeting_354_all_approved` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr2_sdet.py::test_originals_and_spend` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_mbr3_sdet.py::test_ai_credits_on_approved_mbr3_boards` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr4_sdet.py::test_eye_boards_approved_with_ai_credits` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr4_sdet.py::test_held_spend` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_mbr4_sdet.py::test_meeting_count` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr4_sdet.py::test_spend_safety` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_mbr5_sdet.py::test_jrn910_held_spend` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_mbr5_sdet.py::test_jrn911_ai_credit_text` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr5_sdet.py::test_jrn912_counts` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `e1_tests/test_tscheck_mbr5_sdet.py::test_jrn913_spend_safety` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `e1_tests/test_tscheck_pre1_sdet.py::test_regression_share_book` | yes | Hardcoded share token has expired (410) |
| `e1_tests/test_tscheck_pre4.py::test_coverage_owner_only` | yes | Synthetic solid-colour fixture images share sha256 with the REL1/COPY1 fixtures now seeded, so 'counts once' credits another project. Passes with those fixtures absent |
| `tests/test_book1_hearts_iter91.py::test_existing_hearts_family_166` | yes | Hardcoded family 166 no longer exists (404) |
| `tests/test_cat1_c116_c117_iter83.py::test_boards_category_facet_and_filter` | yes | Board library / category counts moved (MBR6 hold: 282 approved, not 423) |
| `tests/test_cat1_c116_c117_iter83.py::test_unmapped_lists_leftovers` | yes | Leftover test board `tscheck-mb23r-1` (style 'tscheck') shows as 1 unmapped style |
| `tests/test_cat1_retest_iter64.py::TestCountsIgnored::test_unmapped_empty_ignored_21` | yes | Leftover test board `tscheck-mb23r-1` (style 'tscheck') shows as 1 unmapped style |
| `tests/test_cat1_tags_api.py::test_migration_and_unmapped` | yes | Leftover test board `tscheck-mb23r-1` (style 'tscheck') shows as 1 unmapped style |
| `tests/test_iter40_fixes.py::test_confirm_schema_look` | yes | Old OpenAPI schema name `ConfirmIn` was renamed in a later phase |
| `tests/test_mbr3_iter76.py::test_coverage_approved` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_mbr3_iter76.py::test_held_count` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_mbr3_iter76.py::test_library_boards_status` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_pool1_review.py::test_filter_counts_match` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_pool1_review.py::test_unused_roles_and_add` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_pres2.py::TestColours::test_tv_colours_and_posters` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_pres2.py::TestPosters::test_posters_80` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_pres2.py::TestWoa::test_all_levels` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_pres2.py::test_ai_calls_unchanged` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `tests/test_spec1_specific_pictures.py::test_cat1_c119` | yes | Leftover test board `tscheck-mb23r-1` (style 'tscheck') shows as 1 unmapped style |
| `tests/test_vibe1_public.py::test_best_all` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_vibe1_public.py::test_boards_list` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_vibe1_public.py::test_by_board_codes` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_vibe1_public.py::test_filters` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_vibe1_public.py::test_move_rights_and_undo` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_vibe1_public.py::test_pack_add_only` | yes | Board/poster library snapshot (423 approved, held ≤ 34, 80 posters, fixed MB codes); MBR6 held 141 boards, and posters and library have grown |
| `tests/test_vv_c10_3_step0.py::test_residue_archived_not_deleted` | yes | Demo/residue dataset snapshot (counts of leftover test rows) |
| `tests/test_vv_c10_5a_nav_demo.py::test_jrn400_402_403_demo_dataset` | yes | Demo/residue dataset snapshot (counts of leftover test rows) |
| `tests/test_vv_id2_designs.py::test_id2_14_bedroom_size_classes` | yes | Designs catalogue gained size classes (large); snapshot |
| `tests/test_vv_id2_designs.py::test_q447_no_paid_ai_calls_since_id2` | yes | Fixed AI-ledger snapshot (1727/1810/979/'0 since ID2'); the ledger grew through Owner-approved runs since then. The REL1 suite diff is 0 |
| `tests/test_vv_phase21_visits.py::test_jrn373_no_show_and_utilisation` | yes | Visit slots taken by earlier runs (409) and the next step needs the id; data-dependent |
| `tests/test_vv_phase21_visits.py::test_reminders_24h_and_2h_outbox_once` | yes | Visit slots taken by earlier runs (409) and the next step needs the id; data-dependent |
