# REL3: Error-free release (Phase 43)

Phase version: phase-43 (rel3). Plan: plan_vibe.md → 43. It covers every phase so far, web and phone (see overview.md and each phase folder). It runs alongside HJ5's background collector; the final sign-off comes after the HJ5 approvals.
Source: the Owner. "Plan all the phases first, then make it properly error-free." The Owner gave full CEO authority.

## Goal
The whole product is error-free on preview and ready for the Owner's next deploy to vvinterio.com.
- Every page loads with no console errors, no failing calls and no broken pictures.
- Every phase's key journeys still pass.
- The stale tests are fixed.
- The production checklist is short and clear.

## CEO decisions
- **Page sweep (web):**
  - A scripted crawl of every route, as Owner, Consultant, Designer, Estimator and Front desk, at 1280 and 390.
  - Public pages include: site, sign-in, share, microsite, favourites, estimate, walkthrough and TV pairing.
  - It records console errors, 4xx/5xx API calls (excluding expected 401/403 role refusals), broken images, horizontal overflow and pages slower than 3 s.
  - Every finding is fixed or listed as accepted, with a reason.
- **Backend log sweep:**
  - Count every 5xx and traceback in the backend logs during the sweep. Each one is fixed or explained.
  - Startup must be clean.
- **Journey regression:** one smoke check per phase, run from the existing suites:
  - GAL2, SEL1, LIB1, VB1, NOTE1, DRM1, VB2, VBL1, MEET3, INSP6, VVC3, LIVE1, LIVE2, HJ3, HJ4;
  - CUS1/2, quotations, payments, agreements, the TV, and the shares.
- **Mobile:** the APP5 and APP6 smoke on the Expo preview at 390 and 820.
- **Test hygiene:**
  - Fix `test_tscheck_fix1_public`: it needs an exact-ID fixture model instead of the stale id.
  - Every suite cleans up by exact id.
  - Snapshots record the id, name and site.
  - No test writes to real storage. A per-run guard counts real upload rows before and after.
- **Data hygiene:**
  - Archive the remaining test trash in safe chunks.
  - Delete the 3 HJ4 orphan files if they still exist.
  - Report the disk headroom.
- **Production checklist** (`rel2/after_deploy.md`):
  - One page, Owner-friendly, in the live order.
  - Steps: sign in → Live setup:
    - "This address reaches the app"
    - Brand logo
    - Library import
    - Home Jewels import (new count)
    - Vibe boards import
  - Then the checks "504 vibes" and "N jewels", and a meeting walk.
- **Deploy pause** is set at the end, as in the previous releases. The accepted check items stay: OCR packages, and .env in .gitignore.

## Golden rules
- Fixes come in small isolated pockets. Each fix gets its own test.
- No real data changes, beyond the HJ5 batches and the test cleanup.
- 0 paid AI calls in tests. Do not deploy.

## Functional requirements
- REQ-2700 [always] Every route shall load without console errors or unexpected 4xx/5xx calls, for every role, at 1280 and 390.
- REQ-2701 [always] Every visible picture on swept pages shall load or show the calm fallback.
- REQ-2702 [always] Every phase's smoke check shall pass.
- REQ-2703 [always] Every test suite shall pass or be listed with an accepted reason.
- REQ-2704 [unwanted] If a test would write to real storage or a real record, then the guard shall stop it.

## Quality
```
Q-2700  Tag: REL3.Console
        Scale: console errors across the sweep
        Meter: scripted crawl
        Must: 0
        Plan: 0
Q-2701  Tag: REL3.Calls
        Scale: unexpected 4xx/5xx across the sweep
        Meter: scripted crawl + backend log
        Must: 0
        Plan: 0
Q-2702  Tag: REL3.Suites
        Scale: failing suites without an accepted reason
        Meter: full pytest run
        Must: 0
        Plan: 0
Q-2703  Tag: REL3.Speed
        Scale: pages over 3 s to first content
        Meter: crawl timings
        Must: 0
        Plan: 0
```
