# Phase 2 — Owner design studio + Live Helper

Version: phase-2
Overall product: `/app/memory/product/overview.md`. Builds on Phase 1 (library, imports, auth, ledger) — Phase 1 journeys JRN-1…37 must keep passing.

## Goal
The owner (or a Designer) can, from a phone or desktop and without a developer, create categories under any theme and room, define their fields, add designs with photos (single or batch, camera or files), set hero/views/captions/variants, replace a photo as a new version with compare and undo, and approve each design per theme and audience — with nothing leaking into another theme. A Live Helper AI (Claude Sonnet 5.5) answers staff questions grounded in the real catalogue.

## PDF pockets covered
P04.01–P04.17, P04.19, P04.21–P04.25 · P05.01–P05.25 · P10.11, P10.12, P10.15 · Screen studies p.7, p.8, p.11 · hardening: login throttle.
Deferred to Phase 3 (need layouts/packages): P04.18 (required-by-room default blocks release), P04.20 (model revisions).

## Functional requirements

### Category tree (P04)
- REQ-65 [event] When the owner taps "Add category" while viewing a theme, the system shall prefill that theme as the first placement.
- REQ-66 [always] The system shall show the destination breadcrumb (for example "Modern / Living / False ceiling") while creating a category.
- REQ-67 [event] When the owner types a category name similar to an existing one, the system shall suggest the existing branch before allowing a new one.
- REQ-68 [always] The system shall let a category have name, aliases, stable key, icon, display order and choice type (Single choice, Multiple choice, Kit, Requirement).
- REQ-69 [event] When a category is saved with no designs, the system shall show it in the staff tree as "Draft" with "0 designs" and an "Add first design" action.
- REQ-70 [always] The system shall keep an empty or draft category out of every client-facing list.
- REQ-71 [event] When the owner adds a category to several themes, the system shall keep one canonical category with one placement per theme.
- REQ-72 [always] The system shall let each placement set its own display label and sequence per theme.
- REQ-73 [event] When the owner renames a category's Royal label, the system shall leave the Modern label unchanged.
- REQ-74 [always] The system shall let a category be marked Home, Office or Both.
- REQ-75 [state] While previewing as Home, the system shall hide Office-only categories.
- REQ-76 [always] The system shall let a placement include some room types and exclude others.
- REQ-77 [event] When the owner opens the placement matrix, the system shall show each theme × room cell as visible, hidden or empty.
- REQ-78 [event] When the owner adds a field (text, choice list, number, switch), the system shall show it on that category's design form immediately without a deployment.
- REQ-79 [always] The system shall let number fields have a unit, minimum and maximum.
- REQ-80 [unwanted] If a design's number field is outside its limits, then the system shall show the field's guidance (for example "Width must be at least 1 mm").
- REQ-81 [always] The system shall let a field appear only when another field has a chosen value (for example "Chaise hand" only when Form = Sectional).
- REQ-82 [always] The system shall let a field be marked Internal so it never appears in client views.
- REQ-83 [always] The system shall let a field be marked "Required before firm quote".
- REQ-84 [event] When a field definition changes, the system shall save a new field version and flag existing designs that are missing the new required value.
- REQ-85 [always] The system shall let a category be Configurable or Fixed supply.
- REQ-86 [state] While a category is Fixed supply, the system shall hide the "Replace" action on its designs.
- REQ-87 [always] The system shall let a category declare allowed quantity units (Piece, Pair, Set, Running ft, Sq ft).
- REQ-88 [always] The system shall let a category declare dependent categories (for example a ceiling revealing light slots) and exclusions.
- REQ-89 [event] When the owner drags a category (or uses its Move up / Move down keys), the system shall save the new order.
- REQ-90 [event] When the owner clones a branch, the system shall create a draft copy whose image links keep their rights and audience status.
- REQ-91 [event] When the owner merges two duplicate categories, the system shall keep the old ID resolvable as an alias.
- REQ-92 [event] When the owner retires a category, the system shall first show the impact list (designs, placements, ideas affected).
- REQ-93 [event] When the owner publishes the tree, the system shall save a numbered tree version.
- REQ-94 [event] When the owner restores a previous tree version, the system shall make it current in one action.
- REQ-95 [always] The system shall let legacy imported families be placed into this tree without copying their items. (interpreted)

### Designs & photos (P05)
- REQ-96 [event] When the owner taps "Add design" inside a category, the system shall carry that category's theme and room context into the form.
- REQ-97 [always] The system shall offer "Take photo" (camera) and "Choose files" as upload sources.
- REQ-98 [unwanted] If camera permission is denied, then the system shall keep "Choose files" usable.
- REQ-99 [unwanted] If a design has no title, then the system shall keep it as Draft.
- REQ-100 [always] The system shall show portrait photos upright and untrimmed in preview.
- REQ-101 [event] When a photo is stored, the system shall keep the original privately with its file name, uploader, time and content hash.
- REQ-102 [event] When the owner selects several files, the system shall show each file's own progress and cancel action.
- REQ-103 [always] The system shall show the count of files separately from the count of designs in the upload tray.
- REQ-104 [event] When files share a design code in their names, the system shall group them as views of one design.
- REQ-105 [event] When the owner uploads three angles of the same object with one design code, the system shall create one design with three views.
- REQ-106 [unwanted] If a file is an exact duplicate of a stored image, then the system shall flag "Same file already in library" for review.
- REQ-107 [unwanted] If a file fails, then the system shall offer "Retry this file" without resending successful files.
- REQ-108 [event] When a batch finishes with failures, the system shall offer a failed-row report listing file name, error and remedy.
- REQ-109 [event] When the owner picks a hero and reorders views, the system shall show the chosen hero first everywhere.
- REQ-110 [always] The system shall let each view carry a role (Hero, Opening, Detail, Context, Raw, Sample), caption and alt text.
- REQ-111 [always] The system shall let the owner set a focal point per view so phone and widescreen crops keep the subject.
- REQ-112 [always] The system shall let a design have size and finish variants, each with its own assigned views.
- REQ-113 [event] When a client-side preview switches variant, the system shall show only that variant's views.
- REQ-114 [always] The system shall mark dimensions as "Approximate" or "Measured".
- REQ-115 [always] The system shall let a design record material and sample references, labelling unverified samples "Sample not verified".
- REQ-116 [always] The system shall record each image's rights source (Own photo, CC0, Licensed, Unknown) and audience (Private, Showroom, Public).
- REQ-117 [unwanted] If an image's rights are Unknown, then the system shall block its release beyond Private with "Rights must be confirmed before release".
- REQ-118 [event] When the owner opens an image's "Where used", the system shall list every design, variant and placement using it.
- REQ-119 [event] When the owner uploads a replacement, the system shall save it as a new version while keeping the previous version in history.
- REQ-120 [event] When the owner compares versions, the system shall show old and new side by side.
- REQ-121 [event] When the owner previews a replacement, the system shall show client, phone and PDF crops.
- REQ-122 [event] When the owner approves a replacement for selected placements only, the system shall change only those placements.
- REQ-123 [event] When the owner restores a prior image version, the system shall make it current again.
- REQ-124 [event] When the owner hides a design from public search, the system shall remove it from public results while keeping it in staff views.

### Theme review & release (P10 subset)
- REQ-125 [event] When a Publisher or Owner approves a design for a theme, the system shall show it under that theme's filter.
- REQ-126 [always] The system shall let one design be approved for two themes independently.
- REQ-127 [unwanted] If a design is approved for Modern only, then the system shall keep it out of Royal and Minimal.
- REQ-128 [unwanted] If approval is attempted without a form description, then the system shall show "Add a form description first".
- REQ-129 [unwanted] If a Consultant or Designer attempts approval, then the system shall return 403.
- REQ-130 [event] When staff open a design's readiness panel, the system shall list each missing approval with its reason.
- REQ-131 [always] The system shall apply theme approval and audience to legacy imported items exactly as to new designs.

### Live Helper (AI, Claude Sonnet 5.5 via Emergent Universal Key)
- REQ-132 [event] When staff open Live Helper from any studio screen, the system shall show a chat panel that keeps the current screen visible. (interpreted)
- REQ-133 [event] When staff ask for design suggestions (for example "Modern sofa for a small living room"), the system shall answer with real catalogue items shown as tappable cards.
- REQ-134 [unwanted] If no catalogue item matches, then the system shall say "I couldn't find a matching design in the catalogue" instead of inventing one.
- REQ-135 [always] The system shall only cite item IDs that exist in the database.
- REQ-136 [always] The system shall keep Internal fields and supplier costs out of Live Helper answers.
- REQ-137 [event] When staff reopen Live Helper, the system shall show their previous conversation.
- REQ-138 [unwanted] If the AI service fails or times out, then the system shall show "Live Helper is unavailable right now — try again" while the rest of the studio keeps working.

### Hardening carried from Phase 1
- REQ-139 [unwanted] If an account has 5 wrong passwords within 15 minutes, then the system shall show "Too many attempts — try again in 15 minutes".
- REQ-140 [always] The system shall give every dialog an accessible title.

## Quality requirements
```
Q-10 Tag: Studio.SelfService
     Scale: minutes for the owner to add a category + 1 design with 2 photos from a phone, unaided
     Meter: human
     Must: 10
     Plan: 4 (estimate)
Q-11 Tag: Upload.Reliability
     Scale: % of 12-file batch stored with correct grouping (4 designs × 3 views)
     Meter: browser test with 12 named files, 2 runs
     Must: 100
     Plan: 100
Q-12 Tag: Upload.Speed
     Scale: seconds from file selected to thumbnail visible (2 MB photo)
     Meter: browser test, 5 files
     Must: 8
     Plan: 3
Q-13 Tag: Theme.Leakage
     Scale: designs visible in a theme they are not approved for
     Meter: API + UI check across 3 themes after approvals
     Must: 0
     Plan: 0
Q-14 Tag: Media.History
     Scale: prior image versions lost after replace
     Meter: replace + restore cycle, 3 runs
     Must: 0
     Plan: 0
Q-15 Tag: Media.Fidelity
     Scale: uploaded portrait/landscape photos shown rotated, stretched or trimmed
     Meter: visual check with portrait, landscape, square photos at 390 and 1440 px
     Must: 0
     Plan: 0
Q-16 Tag: Helper.Grounding
     Scale: % of cited items in 10 helper answers that exist and match the request
     Meter: tester asks 10 prompts, checks IDs via API
     Must: 90
     Plan: 100
Q-17 Tag: Helper.Speed
     Scale: seconds to first answer text
     Meter: 5 prompts
     Must: 15
     Plan: 6
Q-18 Tag: Access.Approval
     Scale: approvals accepted from non-Publisher/Owner roles
     Meter: API sweep
     Must: 0
     Plan: 0
```
