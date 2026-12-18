# BC2 / MBR6 — Room boards truth sweep, held boards, variety

Version: mbr6 (20 Dec 2026). Board-content programme step BC2 (see [../overview.md](../overview.md)). Builds on MBR2–MBR5 (room inspiration boards, 423 approved, 11 held), VIBE1/2 (vibe boards copy each room board's own pictures; `../vibe2/source_flawed.json` lists 44+ room boards whose own lead pictures failed the stricter vibe checklist).

## Goal
Every approved room inspiration board passes the same strict truth checklist the vibe posters now pass, the 11 held boards are finished, and no picture is over-used across room boards.

## Owner's words
- 20 Dec: "Pehle vibe board aur kisi tarah ka board image sorting, tagging ya generation complete karo" (first finish vibe boards and every kind of board image sorting, tagging or generation).
- 19 Dec: "AI-made photos with a bigger limit"; full CTO authority.

## Decisions (root, as CTO)
- Checklist = vibe2/handoff.md full checklist (Indian upper-floor apartment truth incl. window views, no radiators/heaters/stoves/European sockets, no lofts/exposed brick/Nordic attics/European casements, no loft beds, no people/faces/figures/deities/plush faces/reflections, no readable text/logos/labels/book titles, no hotel/showroom/office, no warped/white-void CGI, right room, no same scene twice). Ornate mouldings alone are fine.
- Replacements: first already-approved AI photos (VIBE2/3/MBR) that fit the board's room, palette and level; then new AI under a new switch `mbr6` / ledger `mbr6_image`, hard cap ₹800 (CTO). Free pictures are never added as replacements.
- A changed room board is re-rendered with a new render id; the old render stays in storage. Frozen selection PDFs keep their frozen images. Books and Present show the new render. Each change is logged with reason and is restorable.
- A board that cannot be made truthful moves to Held with its needs, not left live with a flaw.
- Independent tester reviews boards whole at native resolution; the builder never self-marks.
- Variety: a picture may appear on at most 3 approved room boards (85 older pictures exceed this); extra uses are replaced.
- Vibe boards whose source row changes lose their check and go back to the tester queue (REQ-1543).
- Pockets: R1 automatic pre-flag of all pictures on approved room boards · R2 independent whole-board review in batches (pre-flagged + source_flawed first, then the rest) · R3 replace/re-render · R4 variety cap · R5 finish the 11 held · R6 re-check and close-out.

## Two-tier checklist (root CTO decision after iteration_85: 26 of 30 room boards failed, mostly on "foreign home" cues)
Room boards are *inspiration* (a look, a sofa, a palette); vibe posters are "your home" and must read as an Indian apartment.
- **Tier A — hard flaws, reject on room boards AND vibe posters:** wrong room for the board (e.g. foyers on a Pooja board); people, faces, figure art/sketches of people, busts, figurines, statues, deities, plush toys/dolls with faces, mirror reflections of people; readable text, brand logos (BOSCH, SIEMENS, Candy, Apple…), labels, book titles, brochures, text prints; hotel/showroom/office/café, product cards or cut-outs; exteriors, villas, chalets, house porches, decks, lawns or gardens *as the room itself*; warped/white-void CGI; same scene twice; two WCs/TVs in one room; duplex staircases dominating the frame.
- **Tier B — "foreign home" cues, reject on VIBE posters only; on room boards allowed unless the cue dominates the picture:** radiators/heaters, Schuko sockets, European casements/tilt-turn/bay windows, window views of low-rise/tiled-roof houses, palms or hills seen through a window, exposed brick, Nordic styling. Dominant = the cue is the focal element or takes a large part of the frame (an exposed-brick feature wall, an attic with sloped ceiling, a big radiator in front).
- Rejections carry a scope: `all` (Tier A) or `vibe_only` (Tier B). Earlier rejections made for Tier B reasons become `vibe_only`.
- REQ-1589 [always] The system shall store each rejection with scope `all` or `vibe_only`, and room boards shall exclude only `all`-scoped pictures and dominant Tier B cues.
- REQ-1590 [always] MBR6b portrait/square AI images shall run only on switch `mbr6b` (default OFF, auto-OFF) with a hard cap of ₹800 (CTO, after needs could not be filled by landscape AI photos).

## Functional requirements
- REQ-1580 [always] The system shall pre-flag every picture on approved room boards that matches the checklist word filter, tags or known-rejected ids.
- REQ-1581 [always] Every approved room board shall be reviewed whole at native resolution by the independent tester against the checklist.
- REQ-1582 [event] When a board fails, the system shall replace each flawed picture with a reviewed AI photo of the same room, palette and level, re-render it, and queue it for re-review.
- REQ-1583 [unwanted] If no truthful replacement exists within the cap, then the system shall move the board to Held with its needs listed.
- REQ-1584 [always] MBR6 AI images shall run only on switch `mbr6` (default OFF, auto-OFF after each batch) with a hard cap of ₹800, never from tests.
- REQ-1585 [always] No picture shall appear on more than 3 approved room boards.
- REQ-1586 [event] When the 11 held boards get their needed pictures, the system shall compose, render and queue them for review; approved only after the tester passes them.
- REQ-1587 [always] Every board change shall be logged (old/new picture, reason, render ids) and be restorable.
- REQ-1588 [always] The system shall leave designs, families' choices, frozen selection PDFs and the BOOK1 fixture's frozen data unchanged.

## Quality
```
Q-1580 Tag: Content.Truth
       Scale: approved room boards with any checklist flaw on independent whole-board review
       Meter: e2e tester, native resolution
       Must: 0 known
       Plan: 0
Q-1581 Tag: Money.Cap
       Scale: ₹ on mbr6_image
       Meter: ledger
       Must: ≤ 800
       Plan: ≤ 600
Q-1582 Tag: Variety
       Scale: max approved room boards per picture
       Meter: API scan
       Must: 3
       Plan: 3
```
