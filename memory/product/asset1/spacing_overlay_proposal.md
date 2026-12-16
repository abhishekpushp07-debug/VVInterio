# Proposal: "Product sizes" and "Spacing" toggles (no build yet)

**Data:** an approved asset card's `room` + `items` (`asset_card.schema.json`), the engine rules (`vv_clearance_rules.json`) and the spacing result computed by `eng0_fit.walkways` (as in `sample_room_master.json`).

## VV Present: Room by room
- There are two toggles above the room's option strip: **Product sizes** and **Spacing**. Both are off by default, are ≥ 44 px, and the choice is remembered for the meeting.
- **Product sizes** shows one plain line under each option, for example "Queen bed 6′9″ × 5′6″ · Wardrobe 6′ × 2′ deep".
  - Size lines only appear for options whose card has geometry (fit-engine sketches and approved cards with items).
  - Pictures without geometry show nothing, so there is no guessing.
- **Spacing** shows one line per checked side, for example "Bed side 2′6″ clear (needs 2′)".
  - Lines are coloured **Comfortable** (meets the engine rule) or **Not workable** (below it).
  - A **Tight** band only appears once the engine has one ("not yet in engine" today).
- Tapping an option still opens the viewer. Its sketch draws the item footprints and shades the use zones and opening zones, using the existing `sketch_png`, which already marks gaps.

## Plan view (Experience plan / SIM1 flat plan)
- The same two toggles appear in the plan toolbar.
- **Product sizes:** item outlines at scale with W × D labels.
- **Spacing:** use and opening zones as light hatches, and gap dimension lines between items and walls. Amber marks a gap below the engine threshold.
- Rooms without card geometry show "Sizes not measured yet".
- Nothing is placed or moved by the toggles. They only draw what the card and engine already hold.

## Rules
- No prices.
- Private measure sheets are never drawn.
- Families only see these in a meeting the consultant runs.
- Live stays Off until the Owner approves a build.

## Open items for the Experience team
- Send openings (doors with swing, windows with sill) in `room.openings` so door clear zones can be drawn.
- Send per-item `openingZones` for hinged doors and drawers. The engine has no drawer or hinged-swing rule yet.
