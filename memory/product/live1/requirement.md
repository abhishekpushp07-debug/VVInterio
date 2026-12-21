# LIVE1 — Missing picture tile, Live setup page, Import progress (Phase 31, 12 pockets)

Phase version: phase-31 (live1). Plan: plan_vibe.md → 31. Owner picked these after the 21 Dec deploy. Web only; the phone app comes next (Phase 32, APP5).

## Goal
- A picture that can't open never looks broken. Staff see a clear tile and can re-upload it in one tap.
- After every deploy, the Owner has one screen that ticks off the live checks: login, Supabase, the library import and the live reader.
- The library import shows its progress, so the Owner can see it is working.

## Decisions (CTO)
- **Missing picture tile:**
  - It extends the shared SafeImg, so there is one component everywhere.
  - Customers (meeting, TV, book, share) keep today's calm fallback: a backup image, then a neutral titled tile. They never see "re-upload".
  - Staff, outside meetings (Studio, staff WoA, Image library, Gallery admin, model assets, board admin), see a "Picture missing · Re-upload" tile.
  - Re-upload replaces the file of THAT asset through the storage adapter. It keeps the asset id and key, so every link, heart, board, book and version keeps working. Earlier confirmed version PDFs never change.
  - Each missing picture is logged once to a "Missing pictures" list in Studio (asset id, where it was seen, last seen), with Re-upload and a "Mark as gone" action.
  - The Studio home banner shows the count for the Owner and Designer.
- **Live setup page:**
  - Studio → Setup → "Live setup", Owner only, shown first after each new deploy (the build/version changes) until every step is done or dismissed.
  - Steps are auto-ticked from real state, never ticked by hand, apart from "Looked at the new parts":
    1. Signed in as the Owner (Manishankar).
    2. New uploads go to Supabase ✓, with the last real upload time.
    3. The library import is done (batch, time, counts).
    4. The live reader is ON, with this month's spend.
    5. Fresh start, optional and only shown as status, never run from here.
    6. Looked at the new parts, a manual tick with links to Gallery, Vibe Board, Notes and Upload your dream.
  - Each step has a "Go there" button.
  - In preview it shows the same steps against preview state, labelled "Preview".
- **Import progress bar:**
  - The Import library from preview run becomes a background job with stages: download → read → copy decisions → crops → boards → WoA rebuild → done.
  - It shows a % bar, the counts so far, elapsed time and an estimate.
  - It is resumable and idempotent, and survives a page reload or a backend restart.
  - Undo shows its own progress.
  - It can't be started twice.
  - On failure it says the stage plus a Ref and leaves things as before that stage (stage-level rollback).

## The 12 pockets
0. Resume the paused preview jobs (delete jobs_pause), and confirm the LIB1 worker, HJ2 and trash archiving resume under the disk guard.
1. Missing-picture detection API: client report (asset id, surface) with server-side de-duplication; a `media_missing` collection; Studio list endpoint.
2. SafeImg staff variant: "Picture missing · Re-upload" tile; customer variant unchanged.
3. Re-upload flow: file picker → adapter → same asset id and key, regenerate the variants, clear the missing mark, Undo (restores the previous file reference).
4. Studio "Missing pictures" list + "Mark as gone" + the Studio home banner count.
5. Live setup: state API (each step's status from real data) + deploy/version detection.
6. Live setup page UI (Owner), auto-show after a new deploy, "Go there" links, dismiss.
7. Import as a background job with stages, progress, resume and a single-run lock.
8. Progress UI on the Import card: bar, counts, elapsed, estimate, failure with stage + Ref; Undo progress.
9. Stage-level rollback and idempotent re-run tests on a throwaway DB.
10. Layouts 1280 / 1024 / 390; roles (Owner only for Live setup and Import; Owner + Designer for re-upload).
11. Tests, snapshot diff (assets, versions SHA, hearts), 0 paid calls; tester_facts.md.
12. Independent E2E (CTO-run tester).

## Functional requirements
- REQ-2470 [unwanted] If a picture can't be loaded on a staff surface, then the system shall show a "Picture missing · Re-upload" tile instead of a broken image.
- REQ-2471 [always] Customer surfaces (meeting, TV, book, share) shall keep the existing calm fallback and never show "Re-upload".
- REQ-2472 [event] When staff re-upload a missing picture, the system shall replace the file of the same asset, keeping its id and key, so existing links, hearts and boards keep working.
- REQ-2473 [always] Earlier confirmed version PDFs shall never change.
- REQ-2474 [event] When a picture is found missing, the system shall add it once to Studio → Missing pictures with where it was seen.
- REQ-2475 [event] When a new deploy is first opened by the Owner, the system shall show Live setup until all steps are done or dismissed.
- REQ-2476 [always] Live setup shall tick each step from real state (Owner login, Supabase uploads, library import, live reader), except the manual "Looked at the new parts".
- REQ-2477 [state] While the library import runs, the Import card shall show a progress bar with the stage, counts, elapsed time and estimate.
- REQ-2478 [unwanted] If the import fails, then the system shall show the stage and a Ref and leave the data as it was before that stage.
- REQ-2479 [unwanted] If an import is already running, then the system shall refuse a second start.
- REQ-2480 [event] When the page reloads or the backend restarts during an import, the system shall resume and show its progress.

## Quality
Q-2470 Tag: Live.Broken  Scale: broken-image icons visible on any surface for a missing picture  Meter: browser checks with a removed object  Must: 0  Plan: 0
Q-2471 Tag: Live.Reup  Scale: taps from the missing tile to the fixed picture  Meter: browser script  Must: ≤ 3  Plan: 2
Q-2472 Tag: Live.Kept  Scale: asset keys changed or confirmed version SHAs changed by a re-upload  Meter: DB + SHA diff  Must: 0  Plan: 0
Q-2473 Tag: Live.Prog  Scale: seconds between progress updates while importing  Meter: API poll  Must: ≤ 5  Plan: ≤ 2

## Phase 38 addendum: resume after MEET3, VBL1, INSP6, VVC3 (CTO decisions)
Resume the LIVE1 UI pockets listed in PAUSED.md: P2, P4, P6, P8, P10 and P11. Add these items:
- **Live setup lists every import step, in order.** The steps are: sign in → storage status → Import library → Import Home Jewels → Import Vibe boards → check the Vibe Board shows "504 vibes" → check Home Jewels shows 372.
  - Each step auto-ticks from real state on live. For example, the Vibe boards step ticks when live has Home Vibe boards.
- **Import progress (P8) covers the Library card.** The Home Jewels and Vibe boards cards show at least a "Working… / Done / Stopped · Ref" state, and their Undo stays one tap.
- **The Home Jewels book page is checked.** When a family hearts jewels and confirms, the profile's Create PDF includes a Home Jewels page with each jewel's photo, name, credit and room.
  - The page appears only when the family has hearted jewels. No prices are shown.
- **Test hygiene.**
  - `e1_tests/test_tscheck_vvc2.py`'s fixture must create and delete only exact registered ids. The site-wide drop removed 45 test-site families during VVC3; I verified all 45 were test (vvc1c54 prefix or in test_registry).
  - Every snapshot from now on stores the id, name and site of each record, not only a hash.
  - Fix or explain the pre-existing failures `test_vvc2::test_visit_booking…` (409) and `test_tscheck_fix1_public` (4 failing with "Model not found").
- **Trash archiving** runs in small chunks under the disk guard. It never restarts the container. Report how many rows remain.

- REQ-2580 [always] Live setup shall list the Library, Home Jewels and Vibe boards imports as steps that auto-tick from live state.
- REQ-2581 [event] When the Owner starts any import card, the system shall show its state (working, done, stopped with a Ref) without a page reload.
- REQ-2582 [event] When Create PDF runs for a version with hearted jewels, the system shall include a Home Jewels page with each jewel's photo, name, credit and room.
- REQ-2583 [unwanted] If the version has no hearted jewels, then the system shall leave out the Home Jewels page.
- REQ-2584 [always] Test fixtures shall delete only records whose exact ids they registered.
