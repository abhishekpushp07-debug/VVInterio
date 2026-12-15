# PRES3 — Customise with every library · on/off toggles · + Add · 30–40+ items in Review

Version: pres3 (Dec 15 2026). Overview: [../overview.md](../overview.md) · Owner feedback: [../owner_feedback_meeting.md](../owner_feedback_meeting.md) · Builds on FIT1 (room sizes / fit), PRES1, PRES2.

## Goal
Customise offers real choice — 30–40 options per category where our libraries have them, all fitting the room — every item can be switched off when the family refuses it, anything can be added (from the library or by name with remarks), and Review sells the whole home including small decoratives.

## Facts (explore, Dec 14)
Customise today uses only `items` filtered by slot families + the design's level: 2,422 items / 611 categories (~4 per category average). Not connected: free starter library (`free_refs`, 138), `concepts` (201), `room_styles` (1,440). Builder must confirm what each holds and connect every source that is a real product or product design.

## Functional requirements
### Customise — more choice
- REQ-832 [always] The system shall offer, for each slot, options from every product source: Interior Library / World of Aesthetics items, the free starter library and any other module holding product designs.
- REQ-833 [always] The system shall show "Matches this design" first (same level and style), then "More from our library" (other levels and sources) in the same slot.
- REQ-834 [always] The system shall offer only options whose size fits the room per the FIT1 fit rules; options without a size are shown with "Size to be confirmed". (interpreted)
- REQ-835 [always] The system shall let staff filter a slot's options by level, colour and material, and search by name.
- REQ-836 [always] The system shall show a staff-only catalogue gap list: categories with fewer than 30 options, sorted by how often they appear in meetings.
### Customise — toggles and add
- REQ-837 [always] The system shall show an on/off toggle on every item in every room.
- REQ-838 [event] When staff switch an item off, the system shall keep it greyed as "Not taking" and leave it out of Review totals and the new Selection PDF.
- REQ-839 [event] When staff press "+ Add" in a room and pick a category (e.g. Fridge), the system shall show every library item of that category, and add the chosen one to the room.
- REQ-840 [event] When the item is not in any library, the system shall let staff add it by name with remarks and an optional photo (Object Storage), marked "Custom item".
- REQ-841 [always] The system shall let staff edit or remove added and custom items.
### Review — sell the whole home
- REQ-842 [always] The system shall add "Finishing touches" per room to the chosen design: decor, lighting, soft furnishings, accessories and small storage that suit its level, from the libraries.
- REQ-843 [always] The system shall reach at least 30 items in Review for a 2BHK and 40 for a 3BHK when libraries hold them, each with its on/off toggle. (interpreted)
- REQ-844 [always] The system shall group Review by room, then Furniture, Storage, Finishing touches, Custom items, with each room's colours from PRES2.
- REQ-845 [always] The system shall carry on/off states, added and custom items into the new Selection PDF.
### All
- REQ-846 [always] The system shall build in the LG kit (light, no green), make no paid AI call, keep price display exactly as today (PRES4 removes it), and leave frozen PDFs, chosen designs, active looks and FIT1 / PRES1 / PRES2 behaviour unchanged.

## Quality
```
Q-764  Tag: Choice.Depth    Scale: median options per slot for Bed, Sofa, Wardrobe, Dining table, TV unit in Customise   Meter: API over P-101 + C-1102   Must: ≥ all fitting library items (no source left out)   Plan: ≥30 where libraries hold them
Q-765  Tag: Fit.Respect     Scale: offered options that break FIT1 fit for the room   Meter: script over 3 flats   Must: 0   Plan: 0
Q-766  Tag: Ease.Toggle     Scale: taps to switch an item off   Meter: e2e   Must: 1   Plan: 1
Q-767  Tag: Ease.Add        Scale: taps to add a library Fridge / a custom item   Meter: e2e   Must: ≤4 / ≤5   Plan: 3 / 4
Q-768  Tag: Review.Depth    Scale: items in Review for P-101 (3BHK) with a chosen design   Meter: count   Must: ≥40 when libraries hold them   Plan: ≥45
Q-769  Tag: Carry           Scale: off / added / custom items wrong in Review or new PDF   Meter: e2e, 10 changes   Must: 0   Plan: 0
Q-770  Tag: Speed           Scale: s to open a slot's options   Meter: 5 runs   Must: ≤1.0   Plan: ≤0.5
Q-771  Tag: Safety          Scale: changed frozen PDFs / chosen designs / active looks / paid AI calls   Meter: diff + AI log   Must: 0   Plan: 0
```
