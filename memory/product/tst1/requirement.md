# TST1 — Test closeout after Phase 12b (Phase 12c)

Phase version: phase-12c (tst1). Owner (Dec 2026): "Jo test kar rahe ho complete kara ke, 12b ke baad". Closes every item still open from REL1 (iteration_110/111) and APP3 (iteration_112/113). No new features.

## Goal
Every open test item is either proven or fixed, the backend suite is green, and test data is cleaned up. The Owner gets one clean "all green" statement with evidence.

## Decisions (CTO)
- **Snapshot tests:** the 69 older tests that check fixed data counts (423 boards, fixed AI-ledger numbers, expired share tokens, deleted families, renamed schemas) are rewritten to check rules against live data or their own fixtures. Tests that no longer describe any product behaviour are retired, with a one-line reason each.
- **Leftover test board:** the board `tscheck-mb23r-1` is archived (test residue). No real board or picture changes.
- **Errors without CORS headers:** backend error responses (including unhandled 500s) must carry the CORS headers, so the Expo web preview and browsers see the real error instead of a CORS failure. Mobile image loading is limited to a sensible number at a time, so a screen never fires 150 requests in one burst.
- **Fixtures:** all uitest/tscheck fixtures are dropped at the end, except none (interpreted: drop all). The tester re-seeds what it needs during this phase, and the builder drops everything when the tester's final pass is green.
- **Unchanged:** real families, the Supabase trial, AI switches and production are not touched.

## Functional requirements
- REQ-2013 [always] The full backend suite shall pass, run in chunks within the 8 GB pod limit.
- REQ-2014 [always] Each retired test shall be listed in `/app/memory/product/tst1/retired.md` with its reason.
- REQ-2015 [unwanted] If the backend raises an unhandled error, then the response shall still include the CORS headers for allowed origins.
- REQ-2016 [always] Image grids in the mobile app shall limit concurrent image requests (e.g. 6–8 at a time) and load the rest as they come into view.
- REQ-2017 [always] The large viewer shall show the original image without upscaling (proven by comparing displayed vs natural size).
- REQ-2018 [always] A 60-card grid's first screen shall transfer ≤ 2.5 MB (proven by the network log).
- REQ-2019 [event] When the APP3 category-required check runs with a quiet network, it shall pass including its cleanup.
- REQ-2020 [event] When TST1 finishes, the system shall have no uitest/tscheck sites, families or boards left (the BOOK1 and PRE5 hard-coded fixtures included).
- REQ-2021 [always] TST1 shall not change real families, the Supabase trial, AI switches or production.

## Quality
Q-1889 Tag: Suite.Green  Scale: failing backend tests  Meter: chunked full run  Must: 0  Plan: 0
Q-1890 Tag: Burst.Errors  Scale: CORS-failed requests while opening Inspiration on Expo web, 3 runs  Meter: browser console/network  Must: ≤ 5  Plan: 0
Q-1891 Tag: Image.Weight  Scale: KB for the first screen of a 60-card grid  Meter: network log  Must: ≤ 2500  Plan: ≤ 900
Q-1892 Tag: Residue  Scale: test sites/families/boards left after closeout  Meter: DB query  Must: 0  Plan: 0
