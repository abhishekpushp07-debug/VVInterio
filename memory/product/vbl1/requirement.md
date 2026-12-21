# VBL1: Vibe boards reach live + Vibe Board finish (Phase 35)

Phase version: phase-35 (vbl1). Plan: plan_vibe.md → 35. Product: overview.md F-90. Builds on VB2 (vb2/requirement.md). The VB2 rules all still hold.

## Why
- On b2bpe.com the Owner sees about 100 vibes. Production has no Home Vibe `vibe_boards`, because no import path ever carried them. It probably also has no Design boards, posters or renders.
- So live shows only 41 Inspirational + 60 palettes. In preview, the same code shows 504 looks.

## Goal
- After the Owner taps one import on live, the Vibe Board there shows every presentable Home Vibe and Design board, exactly as in preview.
- The VB2 leftovers are finished.

## Owner intent (CTO decisions)
- **Vibe boards bundle.**
  - Contents:
    - preview `vibe_boards` (all 423 with their statuses);
    - Design boards (`boards` type design, 57);
    - their `poster_renders`;
    - the `assets` docs for their covers, renders and room pictures, by reference. Files are not copied when live can read the same stored keys. Copy them only if live cannot read them, and Supabase-first.
  - Published like the HJ bundle, at `preview/bundles/vibe-<date>.json.gz` with a fresh "latest" pointer.
- **Import card "Vibe boards"** in Studio setup → Import library from preview:
  - Flow: Dry run (counts to add or skip) → type IMPORT → Import → Undo this import.
  - Insert-only: it never changes a board or asset that live already has, matched by id/code/SHA.
  - After import, the VB2 quality gate re-checks on live automatically, and Studio → Vibe Board sources shows the result.
- **Show All lists every look as its own card** (504 in preview), with filters and search. The style rows keep the grouped "N looks" cards.
  - The Vibe Board header shows the total, e.g. "504 vibes". This way the Owner sees the full count. (interpreted)
- **Finish VB2 pockets:**
  - 13: planner for the new kinds, in every edge case.
  - 14: Heart, Summary, book (from the profile's Create PDF) and TV show Home Vibe and Design vibes correctly.
  - 15: Studio Vibe search covers the new kinds.
  - 18: Show All page turn ≤150 ms (every page turn, including the 165 ms outlier).
  - 19: tests + snapshot diff + tester_facts.
- WoA category search (VB2 16–17) moves to INSP6.

## Golden rules
- No stored board, version, heart or vibe-choice record changes in preview.
- On live, the import only adds records.
- Tests use throwaway DBs. 0 paid AI calls. Light pages.

## Functional requirements
- REQ-2520 [event] When the Owner taps Dry run on the "Vibe boards" card, the system shall show the counts of Home Vibe boards, Design boards, posters and pictures to add and to skip.
- REQ-2521 [event] When the Owner types IMPORT and taps Import, the system shall add the bundle's records that live lacks.
- REQ-2522 [unwanted] If a record already exists on live, then the system shall skip it without changing it.
- REQ-2523 [event] When the Owner taps "Undo this import", the system shall remove exactly the records that import added.
- REQ-2524 [unwanted] If the bundle cannot be read or a picture cannot be reached, then the system shall show the reason with a Ref and leave live unchanged.
- REQ-2525 [event] When an import finishes, the system shall re-run the Vibe Board quality gate on the new boards.
- REQ-2526 [always] Show All shall list every presentable look as its own card.
- REQ-2527 [always] The Vibe Board shall show the total number of vibes. (interpreted)
- REQ-2528 [always] Heart, Summary, the profile PDF and TV shall show a chosen Home Vibe or Design vibe with its name, picture and room products.
- REQ-2529 [always] Studio Vibe search shall find Home Vibe and Design boards.

## Quality
```
Q-2520  Tag: VBL1.Parity
        Scale: boards shown on a throwaway "live" DB after import ÷ boards shown in preview
        Meter: API, import round trip on a throwaway DB
        Must: 100%
        Plan: 100%
Q-2521  Tag: VBL1.InsertOnly
        Scale: pre-existing live records changed by the import
        Meter: before/after diff on a throwaway DB
        Must: 0
        Plan: 0
Q-2522  Tag: VBL1.Speed
        Scale: Show All page turn at 504 cards
        Meter: browser timing, every page, 1280 and 390
        Must: ≤150 ms
        Plan: ≤80 ms
Q-2523  Tag: VBL1.Clean
        Scale: Show All cards without a loaded picture
        Meter: browser scan of every page
        Must: 0
        Plan: 0
Q-2524  Tag: VBL1.Kept
        Scale: changed boards / hearts / vibe choices / versions in preview
        Meter: snapshot diff
        Must: 0
        Plan: 0
```
