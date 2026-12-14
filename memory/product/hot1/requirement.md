# HOT1 — Meeting never stuck: every flat gets its designs ready · family status sticks

Version: hot1 (Dec 14 2026). Overview: [../overview.md](../overview.md). Highest priority — the Owner will not deploy until this is fixed.

## Problem (Owner, production b2bpe.com, Dec 14)
Owner added a customer "Suman Uncle" with his flats. In the meeting, every InDesign design shows "Being prepared" and "Choose this style" is disabled, so the meeting cannot move on. Also the family shows "In meeting" and changing it to "New" does not stick.

## Root cause (CTO, from code + preview data)
- `looks.py:style_columns` marks a design prepared only when a look (package with an active revision) exists for that flat type × level × design. Looks are created only by a manual "Create looks" action per flat type or project, plus a boot step (`designs.py:ensure_looks`) that only covers flat types which ALREADY have looks.
- A flat type the Owner creates (or any flat type never prepared) has no looks → every design "Being prepared". In preview, 60 of 140 flat types have no looks: 999 of 2,762 flats would block a meeting the same way.
- Status: starting Present sets "In meeting"; the reason a manual change back to "New" does not stick must be found (open session re-applying it, the edit not saving, or the badge reading the session).

## Functional requirements
- REQ-765 [event] When a flat type is created or its rooms change, the system shall prepare its looks for every Live design in the background, without slowing the screen.
- REQ-766 [event] When the system boots, the system shall prepare looks for every flat type that has none, add-only, safe to run on 2 servers at once (no duplicate looks).
- REQ-767 [event] When a family is linked to a flat, or a meeting opens, whose flat type lacks looks, the system shall prepare them at once for that flat type only.
- REQ-768 [always] The system shall make a prepared look choosable when every room that has a room recipe is filled; a room type with no recipe never blocks the design. (interpreted)
- REQ-769 [state] While a room has no recipe, the system shall show it in the design as "Designed with you" instead of an empty room. (interpreted)
- REQ-770 [unwanted] If a design still cannot be prepared for a flat, then the system shall hide it from the meeting and the TV, and show staff only a quiet note "N designs are being prepared for this flat type" with the reason in the flat-type readiness screen.
- REQ-771 [always] The system shall never change an existing active look, a chosen design, or a frozen PDF while preparing looks.
- REQ-772 [event] When staff change a family's status, the system shall keep the chosen status until staff change it again or a new meeting starts. (interpreted)
- REQ-773 [event] When staff press "End meeting" in the meeting, the system shall end the open session and keep the family's status as it is.
- REQ-774 [event] When staff set a family with an open meeting to "New", the system shall end that open meeting. (interpreted)
- REQ-775 [always] The system shall make no paid AI call for any of this.

## Quality
```
Q-736  Tag: Meeting.Stuck     Scale: flats (preview, all 2,762) whose meeting shows no choosable design   Meter: script over every unit   Must: 0   Plan: 0
Q-737  Tag: Prep.Speed        Scale: s from creating a flat type to all its looks choosable   Meter: 3 runs, 4-room and 8-room flat types   Must: ≤60   Plan: ≤15
Q-738  Tag: Prep.Duplicate    Scale: duplicate looks (same flat type × level × design) after 2 concurrent boots   Meter: DB check   Must: 0   Plan: 0
Q-739  Tag: Safety.Existing   Scale: changed active looks / chosen designs / frozen PDF bytes   Meter: before/after diff   Must: 0   Plan: 0
Q-740  Tag: Speed.Meeting     Scale: s from InDesign tap to first 12 cards for a newly prepared flat   Meter: 5 runs   Must: ≤1.5   Plan: ≤0.8
Q-741  Tag: Status.Sticks     Scale: manual status changes reverted without a new meeting   Meter: e2e, 10 changes incl. during an open meeting   Must: 0   Plan: 0
```
