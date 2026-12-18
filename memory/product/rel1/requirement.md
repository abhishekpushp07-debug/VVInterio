# REL1 — Web polish, audits and release readiness (Phase 12a)

Phase version: phase-12a (rel1). Plan: /app/memory/product/plan_present2.md → "Phase 12 — APP3 + REL1" (the web half; the phone half APP3 follows as Phase 12b with the Expo specialist). Covers everything built in VV1 → COPY1 plus SYNC1/EXP6/SUPA1/SUPA2. Product rules: overview.md.

## Goal
Make Present 2.0 and the Veena Vatika module ready for the Owner to publish: light, fast, consistent and safe, with proof. The Owner gets a clear "what changes when you publish" pack and a sign-off checklist. **No deploy**: the Owner publishes.

## Decisions (CTO)
- **Speed budget per chapter** (warm, 1024 px tablet on preview): ≤ 1.0 s to first meaningful paint per chapter or sub-tab, ≤ 2 s TV mirror.
- **Images:** every grid uses the smallest suitable variant (thumb/card) with lazy loading. The large viewer uses the original. Never upscale.
- **Database:** indexes on every hot query (selections by family/flat, items by model/space/category, only_units, store_files by env/time, copy batches). An explain check shows no collection scans on hot paths.
- **Lightness audit:** a script proves:
  - no stored file is duplicated by copies or links (same sha256 stored once);
  - flats hold references only.
- **Privacy, money and role audit:** a script scans every Present, TV, share, book, PDF and public API response on fixtures for:
  - prices;
  - other families' data;
  - flat codes on shared/TV surfaces;
  - secrets.

  It also checks every role against every write route.
- **Paid-AI gate proof:** with the switches in their current state, no code path can spend AI money without an explicit Owner/Designer Run. Tests never do.
- **Load test:** a fixture project with 528 flats in 6 towers (48/144/144/72/72/48), 6 models, full content. Present, Specific, the hub, Copy preview and Coverage stay within budget.
- **Production pack** (`/app/memory/product/rel1/production_pack.md`, plain words), saying what publishing changes:
  - the new chapters and modules;
  - one-time data changes, if any;
  - settings that stay OFF in production until the Owner turns them on: Experience mode, Supabase trial, Mirror and paid AI;
  - the Veena Vatika project not yet created;
  - the rollback note.
- **Deploy readiness:** run the deployment health check. Report it only, don't deploy.
- **Owner sign-off checklist** (`rel1/signoff.md`): 15–25 tick items the Owner can do in 20 minutes on the preview.
- **Polish:** one calm visual pass across Present 2.0 (spacing, typography, chips, empty states, consistent wording such as "1 flat" / "n flats"). Navigation review: every chapter is reachable in ≤ 2 taps, and Back always returns to the same spot.
- **Test hygiene:**
  - The full backend suite is green, or each failure is listed as pre-existing with a reason.
  - Stale/data-dependent tests are fixed to use live fixtures.
  - Fixtures are dropped at the end.

## Functional requirements
- REQ-1974 [always] Each Present chapter and InDesign/Inspiration sub-tab shall reach first meaningful paint within 1.0 s warm on a 1024 px tablet.
- REQ-1975 [always] Grids shall load thumb or card image variants lazily.
- REQ-1976 [always] The large viewer shall show the original image without upscaling.
- REQ-1977 [always] Hot queries shall use indexes, with no collection scans.
- REQ-1978 [event] When the lightness audit runs, the system shall report 0 duplicated stored files from links or copies.
- REQ-1979 [event] When the privacy audit runs, the system shall report 0 prices, 0 cross-family items, 0 flat codes on TV/share and 0 secrets in scanned responses.
- REQ-1980 [event] When the role audit runs, the system shall report every write route refusing roles outside its allowed list.
- REQ-1981 [always] No automated test or background job shall make a paid AI call.
- REQ-1982 [event] When the 528-flat load fixture is seeded, Present, Specific, the hub, Copy preview and Coverage shall stay within their speed budgets.
- REQ-1983 [always] Labels shall use correct singular/plural ("1 flat", "2 flats").
- REQ-1984 [always] Every chapter shall be reachable in ≤ 2 taps and Back shall return to the same spot.
- REQ-1985 [always] Empty states shall use one calm style with one short line and no technical words.
- REQ-1986 [event] When REL1 finishes, `/app/memory/product/rel1/production_pack.md` shall list what publishing changes and which settings stay OFF in production.
- REQ-1987 [event] When REL1 finishes, `/app/memory/product/rel1/signoff.md` shall hold 15–25 Owner tick items for the preview.
- REQ-1988 [event] When REL1 finishes, the deployment health check result shall be reported without deploying.
- REQ-1989 [always] The full backend suite shall pass, or each failure shall be listed as pre-existing with its reason.
- REQ-1990 [always] REL1 shall not change any family's selections, versions, books, shares, or the running Supabase trial.

## Quality
Q-1875 Tag: Present.Speed  Scale: p75 ms to first meaningful paint per chapter/sub-tab (warm, 1024 px)  Meter: browser timing, 5 trials each  Must: ≤ 1000  Plan: ≤ 500
Q-1876 Tag: Load.Scale  Scale: p75 API ms for pack, inspo, hub, copy preview with 528 flats  Meter: 50 requests each  Must: ≤ 800  Plan: ≤ 250
Q-1877 Tag: Image.Weight  Scale: KB transferred for the first screen of a 60-card grid  Meter: browser network log  Must: ≤ 2500  Plan: ≤ 900
Q-1878 Tag: Exposure  Scale: prices / cross-family / flat codes on TV-share / secrets found by the privacy audit  Meter: audit script  Must: 0  Plan: 0
Q-1879 Tag: Money.AI  Scale: paid AI calls made by tests or background jobs  Meter: ledger diff around the full suite  Must: 0  Plan: 0
Q-1880 Tag: Look.Consistency  Scale: visual inconsistencies found in the polish review (spacing, chips, wording)  Meter: human + screenshot set  Must: ≤ 5 minor  Plan: 0
Q-1881 Tag: Owner.Clarity  Scale: minutes for the Owner to complete signoff.md on preview  Meter: human  Must: ≤ 30  Plan: ≤ 20
