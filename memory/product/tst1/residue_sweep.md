# REQ-2020 residue sweep (Dec 2026)
Script: `backend/scripts/tst1_sweep.py` (dry run by default, `--apply` deletes).
Scope: every site/project/family/tombstone/board/visit/session/selection/version/share/spec item/vv item named or linked to `uitest*`/`tscheck*`, plus orphaned assets and store_files rows of those items; Supabase test keys (`tscheck/`) swept via `/api/storage/supabase/sweep-tests`.
Result: 0 test sites, families (incl. 6,224 tombstones), towers, units, models, sessions, boards, visits, spec items left; 998 assets and 2,820 store rows removed; Supabase test keys 0.
Real data before/after: families 543 = 543, sites 12 = 12, boards 670 = 670, selections 0 = 0, versions 0 = 0, real visits 49 = 49.
Shares: 297 → 171 — the 126 removed belonged to tscheck tombstone projects (second pass widened the test set to tombstones); real families' shares unchanged.
REL1/PRE5/COPY1/BOOK1 fixtures are gone; future phases re-seed their own.
