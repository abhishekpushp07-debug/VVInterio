# MOVE2 — Tidy-up tools

Version: move2 (20 Dec 2026). Phase 9 of [../plan_inspiration.md](../plan_inspiration.md). Builds on SPEC1 (Specific pictures + hierarchy), POOL1 (pool + Unused), INSP2 (Present Inspiration viewer with Move to / Hide), CAT1 (tags), MB board Move to / Report / Recently moved, VIBE1/2 (vibe boards Move/Report). Context: [../overview.md](../overview.md).

## Goal
The Owner and Designers can correct where any picture lives — its room, category, level and place in the project → tower → flat hierarchy — in bulk, see where it is used before changing it, and clear staff reports from one tidy dashboard, with Undo.

## Owner's words
- Plan row (approved 18 Dec): "Move to… and Report on Specific and pool cards. Move an item up or down the hierarchy (tower → flat and so on). Bulk select for move, hide, restore and re-categorise. 'Where is this used' on every asset. Owner tidy dashboard (wrong-room reports, unused, duplicates)."
- Earlier: "button on cards to address wrong room/section" and "transfer/move option on cards".
- 19–20 Dec: "Mobile app catch-up; Tidy-up tools; Copy a home's setup; Fix the material swatches" — full CTO authority.

## Decisions (root, as CTO)
- Additive only. Existing Move to / Report on MB boards and vibe boards keep working unchanged; MOVE2 reuses the same report store and "Recently moved" history pattern.
- Roles: Owner and Designer move, bulk-edit and open the Tidy dashboard. Consultant, Front desk and Estimator can Report only. Money roles unaffected; no prices anywhere.
- Every move/bulk action is one history entry with Undo for 30 days (as CAT1). Undo refuses, with a plain reason, if the item changed again since.
- Before a used picture changes room or place, its "Where is this used" list shows first.
- Duplicates are never merged. The dashboard groups them and lets staff archive a duplicate only when it is used nowhere; used duplicates show their where-used list instead.
- No picture files are rewritten or deleted (Object Storage has no delete). Archive = hidden, restorable.
- Pockets: M1 Where-used panel · M2 Move to / Report on Specific + pool cards · M3 hierarchy move up/down · M4 bulk select (move, hide, restore, re-categorise) · M5 Tidy dashboard (reports, unused, duplicates) · M6 polish + guard.

## Functional requirements
- REQ-1560 [event] When staff open any picture, board or Specific item and tap "Where is this used", the system shall list every use: room boards, vibe boards, designs, Specific places (with flats it shows in), meeting hearts count and books it appears in.
- REQ-1561 [always] Specific and pool cards (Studio Specific panels, Present Inspiration viewer, Unused pictures) shall offer "Move to…" to Owner/Designer and "Report" to every staff role.
- REQ-1562 [event] When an Owner or Designer uses "Move to…" on a picture, the system shall let them change its room, category and level, showing where-used first if it is used.
- REQ-1563 [event] When staff tap "Report", the system shall record the reason (Wrong room, Wrong category, Poor picture, Duplicate, Other + note) against the item; cancelling records nothing.
- REQ-1564 [event] When an Owner or Designer moves a Specific item in the hierarchy, the system shall let them move it up (flat → tower → project) or down (project → tower(s) → flat(s)) and show how many flats will see it before and after.
- REQ-1565 [always] A hierarchy move shall keep the item's existing flat hides that still apply and the same file; flats that lose the item are listed before confirming.
- REQ-1566 [event] When an Owner or Designer selects several items in a Specific panel, the system shall offer bulk Move to place, Hide from flats, Restore, Archive and Re-categorise (category, room, level).
- REQ-1567 [always] Every move, report resolution and bulk action shall appear in "Recently changed" with who, when, what and Undo for 30 days.
- REQ-1568 [unwanted] If an item changed again after an action, then Undo shall refuse with "This was changed again since — undo the later change first".
- REQ-1569 [event] When the Owner or a Designer opens Studio → Tidy, the system shall show three tabs: "Reports", "Unused", "Duplicates", each with a count.
- REQ-1570 [always] The Reports tab shall list open reports from pictures, Specific items, room boards and vibe boards with Fix (opens Move to…) and Dismiss, newest first.
- REQ-1571 [always] The Unused tab shall list approved pictures used nowhere, with "Add to a place" (existing POOL1 action) and Archive.
- REQ-1572 [always] The Duplicates tab shall group near-identical pictures (perceptual hash) across the library and Specific items, showing each copy's where-used.
- REQ-1573 [event] When the Owner archives a duplicate used nowhere, the system shall archive it; when a copy is used, archive shall be disabled with "Used in N places".
- REQ-1574 [state] While the user is Consultant, Front desk or Estimator, the system shall hide Move to…, bulk actions and Studio → Tidy, and keep Report.
- REQ-1575 [always] The system shall leave existing placements, designs, families' choices, selection PDFs, books and vibe-board checks unchanged except by an explicit action, and keep every existing API contract.

## Quality
```
Q-1560 Tag: Safety.Undo
       Scale: actions (move, hierarchy move, bulk) whose Undo does not restore the exact prior state
       Meter: API tests on 6 action types
       Must: 0
       Plan: 0
Q-1561 Tag: Safety.Guard
       Scale: unintended changes to placements, designs, choices, selection PDFs, books, vibe checks after the phase
       Meter: guard diff before/after
       Must: 0
       Plan: 0
Q-1562 Tag: Speed.WhereUsed
       Scale: seconds to show "Where is this used" for a picture used in 10+ places
       Meter: browser timing, 3 trials
       Must: 2
       Plan: 0.8 (estimate)
Q-1563 Tag: Speed.Bulk
       Scale: seconds to re-categorise 50 selected items
       Meter: browser timing
       Must: 5
       Plan: 2 (estimate)
Q-1564 Tag: Duplicates.Precision
       Scale: % of shown duplicate groups that are truly the same picture, sample of 20 groups
       Meter: root/tester by eye
       Must: 90
       Plan: 98
```
