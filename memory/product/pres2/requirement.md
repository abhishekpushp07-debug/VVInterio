# PRES2 — InDesign with Poster Studio · Mood boards = colours per room

Version: pres2 (Dec 15 2026). Overview: [../overview.md](../overview.md) · Owner feedback: [../owner_feedback_meeting.md](../owner_feedback_meeting.md) · Builds on FIT1 toggles ([../fit1/requirement.md](../fit1/requirement.md)) and PRES1.

## Goal
InDesign shows everything good we have — the 72 designs, the Poster Studio boards and room inspiration — and the Mood boards chapter becomes a simple, magnificent colour step: for each room the family picks its colours from our mood boards, while the design itself comes from InDesign.

## Functional requirements
### InDesign
- REQ-818 [always] The system shall show the Poster Studio's finished boards inside the meeting's InDesign as "Mood posters", grouped by level (Minimal, Modern, Luxe) and room.
- REQ-819 [event] When staff open a poster, the system shall show it full screen with the design it belongs to (if any) and a "See the look for my flat" action when linked to a design.
- REQ-820 [state] While "World of Aesthetics" is on, the system shall show room scenes only (no single product cut-outs), grouped by room, from approved pictures, Poster Studio boards, Interior Library room scenes and free starter library scenes.
- REQ-821 [always] The system shall let staff filter World of Aesthetics by room and level in one tap each.
- REQ-822 [event] When the family loves a poster or inspiration picture, the system shall save it to the family's hearts like design pictures.
### Mood boards (colours only)
- REQ-823 [always] The system shall show the Mood boards chapter in every meeting with a linked flat or a guest with rooms. (Owner reported it not showing — find and fix the cause.)
- REQ-824 [always] The system shall list each room in scope (Living, Kitchen, Master bedroom, …) with a row of mood boards from the Poster Studio whose colours suit the chosen design's level.
- REQ-825 [event] When staff tap a mood board for a room, the system shall pick its palette (4–6 colours with names) for that room and show the swatches large.
- REQ-826 [always] The system shall let staff fine-tune a room's palette by removing a colour or adding one from the board.
- REQ-827 [always] The system shall label the chapter "Colours for your home — the design comes from InDesign, the colours from these boards".
- REQ-828 [unwanted] If no design is chosen yet, then the system shall still let the family pick colours by room and say "Choose a design to match colours to it" to staff only.
- REQ-829 [always] The system shall carry each room's chosen palette into Review and into the Selection PDF (a colours line per room).
- REQ-830 [always] The system shall mirror the chosen board and swatches on the paired TV.
### All
- REQ-831 [always] The system shall build in the LG kit (light, no green), make no paid AI call, and leave Choose → Customise → Review → PDF, frozen PDFs, chosen designs and active looks unchanged.

## Quality
```
Q-757  Tag: Show.Posters     Scale: finished Poster Studio boards reachable in InDesign   Meter: DB count vs UI count   Must: 100%   Plan: 100%
Q-758  Tag: WoA.ScenesOnly   Scale: single product cut-outs shown in World of Aesthetics   Meter: audit of 100 cards   Must: 0   Plan: 0
Q-759  Tag: Mood.Visible     Scale: meetings (linked flat or guest with rooms) where Mood boards chapter is missing   Meter: 10 meetings   Must: 0   Plan: 0
Q-760  Tag: Mood.Ease        Scale: taps to give one room a palette   Meter: e2e   Must: ≤2   Plan: 1
Q-761  Tag: Mood.Carry       Scale: rooms whose palette is missing in Review or the new PDF   Meter: e2e, 4 rooms   Must: 0   Plan: 0
Q-762  Tag: Speed            Scale: s from chapter / toggle tap to first 12 cards   Meter: 5 runs   Must: ≤1.5   Plan: ≤0.8
Q-763  Tag: Safety           Scale: changed frozen PDFs / chosen designs / active looks / paid AI calls   Meter: diff + AI log   Must: 0   Plan: 0
```
