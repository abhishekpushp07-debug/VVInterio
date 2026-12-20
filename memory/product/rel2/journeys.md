# REL2 journeys (earlier journeys stay valid unless listed in superseded)

superseded: none. This phase re-proves the journeys of phases 13–23; tests retired in this phase are listed in tst1/retired.md.

- JRN-1729 · steps: run each previously failing test (pres1 films, pres2 colours, pres3 delete, pres4 frozen, insp1 old contracts, hrt1_gaps, VVC1+VVC2 together) · expected: each passes, or is retired with a written reason; the VVC1 and VVC2 suites pass in one command.
- JRN-1730 · steps: run the full backend suite · expected: exact counts reported; 0 failing.
- JRN-1731 · steps: trigger a CAT1 rebuild while repeatedly reading the catalogue · expected: readers never see an empty or partial set; the rows are the same after a second rebuild.
- JRN-1732 · steps: measure the speed-budget screens 3 times each · expected: all within budget; table in rel2/speed.md.
- JRN-1733 · steps: seed the 528-flat project, open each tower page, the flat picker, Customers and a copy preview · expected: within budget; fixture dropped afterwards.
- JRN-1734 · steps: run the role matrix over all routes from phases 13–23 · expected: no route without auth or a token; 403 for wrong roles; no prices, phones or non-approved jewels in public/TV responses.
- JRN-1735 · steps: list Universal Key callers; run the full suite and check the ledger · expected: every caller behind a switch and cap; no startup, scheduled or background caller; 0 AI calls during tests.
- JRN-1736 · steps: build stats and a network log for /present · expected: initial JS within budget; the 3D/PDF viewers load only when opened.
- JRN-1737 · steps: screenshot sweep at 1280/1024/768/390/TV for every chapter and the main Studio/VV pages · expected: no clipping or overlap; contrast ≥ 4.5:1; consistent wording; every empty and error state present.
- JRN-1738 · steps: read the production pack · expected: every one-time step has what, why, when, how to check and how to undo, including the do-not-copy env list, new indexes, the HJ bundle, the Supabase trial and the gallery import.
- JRN-1739 · steps: run the deploy health check · expected: pass, or each remaining finding listed with a reason.
- JRN-1740 · steps: open rel2/ signoff.md, demo_script.md, docs_index.md, rollback.md, fixtures.md · expected: all present; checks have steps and expected results; no tokens.
- JRN-1741 · steps: SHA snapshot of older books, frozen and version PDFs before and after · expected: 0 differences.
