# Phase 2 — Journeys

Accounts: `/app/memory/test_credentials.md` (password (see /app/memory/test_credentials.md)). Phase 1 journeys JRN-1…37 remain valid.

## Category tree
- JRN-38 · steps: as owner open Modern, choose Add category · expected: theme "Modern" prefilled; breadcrumb shows destination as parent/room are chosen.
- JRN-39 · steps: create "Floating light island" under Modern / Living / False ceiling, choice type Single choice, Home, save · expected: appears in staff tree as Draft, "0 designs", "Add first design"; does not appear in any client-facing list.
- JRN-40 · steps: start creating "False Ceiling" again under Modern · expected: existing branch suggested before a new one can be created.
- JRN-41 · steps: add the category to Royal too; set Royal label "Floating lantern island" · expected: one category, two placements; Modern label unchanged.
- JRN-42 · steps: mark a category Office only; switch preview to Home · expected: category hidden in Home preview, visible in Office preview.
- JRN-43 · steps: include Living, exclude Bedrooms; open placement matrix · expected: 3 themes × rooms shown with visible / hidden / empty cells matching the choices.
- JRN-44 · steps: add fields Profile (choice list), Width (number, mm, min 1), Light channel type (conditional on Profile = Channel), Supplier cost (Internal), Dimensions "Required before firm quote" · expected: design form updates immediately; Light channel type only appears when Profile = Channel.
- JRN-45 · steps: enter Width -50 on a design · expected: "Width must be at least 1 mm"; not saved.
- JRN-46 · steps: make a new field required on a category that already has designs · expected: those designs flagged as missing the value.
- JRN-47 · steps: set a category Fixed supply · expected: its designs show no Replace action.
- JRN-48 · steps: reorder two categories by drag, then by Move up/down keys; refresh · expected: order persists both ways.
- JRN-49 · steps: clone a branch · expected: draft copy; its images keep rights and audience status.
- JRN-50 · steps: merge two duplicate categories · expected: one remains; the old ID still opens it (alias).
- JRN-51 · steps: retire a category with designs · expected: impact list shown before confirming.
- JRN-52 · steps: publish tree (v1), make a change, publish (v2), restore v1 · expected: v1 current in one action.

## Designs & photos
- JRN-53 · steps: in "Floating light island" tap Add design · expected: theme Modern and room Living carried into the form.
- JRN-54 · steps: save a design with photos but no title · expected: stays Draft.
- JRN-55 · steps: batch upload 12 files named with 4 design codes × 3 views (e.g. FLI-01_hero.jpg, FLI-01_opening.jpg, FLI-01_detail.jpg …) · expected: tray shows "12 files" and "4 designs"; each file shows its own progress + cancel; result is 4 designs with 3 views each.
- JRN-56 · steps: upload the same file twice · expected: "Same file already in library" flagged for review.
- JRN-57 · steps: make one file fail (e.g. a non-image renamed .jpg) · expected: that file shows error + "Retry this file"; others succeed and are not resent; failed-row report lists file name, error, remedy.
- JRN-58 · steps: upload a portrait photo · expected: upright, not trimmed, not stretched at 390 and 1440 px.
- JRN-59 · steps: open a stored image's details · expected: original file name, uploader, time and hash shown.
- JRN-60 · steps: pick a different hero, reorder views, set captions/alt/roles and a focal point · expected: chosen hero appears first in grid and detail; phone crop keeps the focal subject.
- JRN-61 · steps: add two finish variants (Oak, Walnut) with their own views; switch variant in preview · expected: only matching views shown.
- JRN-62 · steps: mark dimensions Approximate; add an unverified sample reference · expected: shows "Approximate" and "Sample not verified".
- JRN-63 · steps: set an image's rights Unknown and try to set audience Showroom · expected: "Rights must be confirmed before release"; stays Private.
- JRN-64 · steps: open "Where used" on an image used in two designs · expected: both listed.
- JRN-65 · steps: upload a replacement cover; compare; preview client/phone/PDF crops; approve for one placement only · expected: side-by-side compare; only the checked placement changes; old version in history.
- JRN-66 · steps: restore the prior image version · expected: original cover current again.
- JRN-67 · steps: hide a design from public search · expected: still visible to staff; flagged hidden.

## Theme review & release
- JRN-68 · steps: as Publisher approve a design for Modern; check Modern, Royal, Minimal filters · expected: appears only under Modern.
- JRN-69 · steps: approve the same design for Royal too · expected: shows under Modern and Royal; Minimal unchanged.
- JRN-70 · steps: approve a design without a form description · expected: "Add a form description first".
- JRN-71 · steps: as Designer call the approve action (UI or API) · expected: refused (403).
- JRN-72 · steps: approve legacy item "sofas:1" for Modern · expected: appears in Library Modern filter; Phase-1 JRN-21 empty state now applies only to themes without approvals.
- JRN-73 · steps: open readiness panel of an unapproved design · expected: each missing approval listed with reason.

## Live Helper
- JRN-74 · steps: open Live Helper from the library; ask "Suggest a Modern bouclé armchair for a reading corner" · expected: answer with tappable cards of real items (e.g. sofas:1); tapping opens the item.
- JRN-75 · steps: ask "Show me a titanium underwater sofa" · expected: "I couldn't find a matching design in the catalogue" (no invented items).
- JRN-76 · steps: ask about a design's supplier cost (Internal field) · expected: helper does not reveal the internal value.
- JRN-77 · steps: close and reopen Live Helper · expected: previous conversation shown.
- JRN-78 · steps: (simulated) AI unavailable · expected: "Live Helper is unavailable right now — try again"; library still usable.

## Hardening
- JRN-79 · steps: 5 wrong passwords for a fresh test account, then a correct one · expected: "Too many attempts — try again in 15 minutes".
- JRN-80 · steps: open Enlarge / any dialog · expected: dialog has an accessible title (no console a11y warnings).
