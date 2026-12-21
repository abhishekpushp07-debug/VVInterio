# VB2 — Vibe Board with every board + WoA category search (Phase 31, 20 pockets)

Phase version: phase-31 (vb2). Plan: plan_vibe.md → 31. Owner feedback on live b2bpe.com after the 21 Dec deploy: "Only ~25 vibes; Burgundy is missing; we had 500+ vibe boards." VB1 wrongly left out the boards behind the old tabs it hid. Home Vibe boards were never read, and Designs were skipped because their records carry `hidden`. This phase fixes that. It builds on VB1 and keeps its planner, whole-home and room rules unchanged.

## Goal
- The Vibe Board shows **every presentable board** from every source, properly categorised and beautiful, so a customer can browse 500+ boards easily.
- In the Inspiration section's World of Aesthetics, staff can search by category, and the main items come first.

## Owner decisions (21 Dec)
- Sources, every one included when presentable:
  - **Home Vibe** composed boards (`vibe_boards`): all 163 approved, and also the not-ready ones (source_held / needs_more_rooms, 260), but only if they pass the quality gate.
  - **Designs** (type design, MIN-/LUX-/… incl. LUX-22 Burgundy Club): all approved ones that pass the gate, even though their records say `hidden` (VB2 reads them through its own rule; the stored flag is not changed).
  - **Inspirational**: unchanged, the 41 vibe cards with room-wise boards inside.
  - **Colour palettes**: the 60, unchanged.
- **No nonsense boards:** a board shows ONLY if it has a real picture that loads (render or poster image; short side ≥ 800 px; not test-only; not MB23-rejected; not a duplicate by SHA/pHash of a board already shown). Boards without a picture are never shown. Every excluded board is listed with its reason in Studio.
- **Browsing:**
  - Style rows: For your whole home · Indian & heritage · Minimal & calm · Modern · Luxe · Designs · Colour palettes · From our meetings.
  - Filter chips: **colour family** (burgundy/wine, red, terracotta, rust/orange, mustard/yellow, beige/sand, cream/ivory, white, grey, charcoal/black, sage/olive, green, teal, blue, navy, pink/blush, purple, brown/wood), **room**, **style/level**.
  - **Search** by name, style, colour word or code (e.g. "burgundy" finds LUX-22 Burgundy Club).
  - **Show All** in 5×5 pages across everything, respecting the filters and search.
- The **planner rules from VB1 apply to every board kind**: Use this vibe → Whole home or a room. Products come from the board's own item lists or rooms, with SEL1 heart priority per room. A Home Vibe board's rooms provide room-wise products. Designs use their furniture/lighting/decor lists and LIB1 crops/look-alikes.
- **WoA category search (Inspiration section and staff WoA):** a search box with category suggestions from the LIB1 taxonomy and aisle names. The **main items come first** in suggestions and the aisle list, in this order: Sofa · TV unit · Bed · Wardrobe · False ceiling · Headboard · Kitchen cabinets · Dining table · Coffee table · Puja unit · Shoe rack · Study table · Bookshelf · Crockery unit · Side table · Lounge chair · Lights · Curtains · Rug. Then the rest A–Z. If "Headboard" isn't a taxonomy category, map it to bed headboards and panelling (staff-visible mapping).

## Golden rules
- Never change stored board records (`hidden`, `status`, items) or board files. VB2 is a read rule plus new display.
- Existing hearts, vibe choices, room plans, drafts and confirmed versions are unchanged. Legacy families are read with legacy rules (VB1 stamp).
- No prices. No new tabs. Light, with the shared image engine. First paint ≤1 s warm; Show All page turn ≤150 ms, also at 500+ boards.
- 0 paid AI calls (palette colour families computed for free from the stored hexes).

## The 20 pockets
1. Audit + snapshot: counts per source and status, picture availability, sizes, duplicates; hearts/selections/versions/board SHAs.
2. Source reader for Home Vibe `vibe_boards` (title, style/level, palette, rooms, render image, story) into the VB1 merge.
3. Source reader for Designs (approved type design), ignoring the stored `hidden` flag through the VB2 rule only.
4. Quality gate (picture exists and loads, ≥800 px, not test, not rejected), SHA/pHash dedupe across sources, plus the excluded list with reasons.
5. Colour-family classifier from the palette hexes (free), with the burgundy check.
6. Room tags per board (hero room, Home Vibe rooms, item room-fit) for the room filter.
7. Category rows: assignment + order, with Designs and Home Vibe placed sensibly.
8. Filters UI: colour, room and style chips; counts; clear all.
9. Search (name, style, colour words, code), instant.
10. Show All across everything with filters and search, 5×5 paging.
11. Board detail for Home Vibe boards: rooms inside, products per room, "Use this vibe".
12. Board detail for Designs: items, crops/look-alikes, "Use this vibe".
13. Planner integration for the new kinds (VB1 stamp, whole-home spread, room overrides, heart priority).
14. Heart, Summary, book and TV show the new kinds correctly.
15. Studio: Vibe Board sources page (included and excluded counts with reasons, per board) and Vibe search covering the new kinds.
16. WoA category search box + suggestions (taxonomy + aisles).
17. Main-items-first order for WoA aisles and suggestions (Inspiration section + staff WoA), with Headboard mapping.
18. Speed at 500+ boards (paged queries, caching, no N+1); layouts 1280/1024/390.
19. Tests + snapshot diff; tester_facts.md.
20. Independent E2E (CTO-run tester).

## Functional requirements
- REQ-2490 [always] The Vibe Board shall include approved and presentable boards from Home Vibe, Designs, Inspirational (as 41 vibe cards) and palettes.
- REQ-2491 [unwanted] If a board has no picture that loads or is smaller than 800 px, then the system shall not show it, and Studio shall list it with the reason.
- REQ-2492 [always] Each board shall appear once; duplicates by picture are collapsed.
- REQ-2493 [event] When staff choose a colour, room or style filter, or type a search, the system shall show only the matching boards, in rows and Show All.
- REQ-2494 [event] When staff search "burgundy", the results shall include LUX-22 Burgundy Club.
- REQ-2495 [always] "Use this vibe" shall work for every board kind with the VB1 room rules.
- REQ-2496 [always] Stored board records and files shall not be changed by VB2.
- REQ-2497 [event] When staff type in the WoA category search, the system shall suggest matching categories with the main items first.
- REQ-2498 [always] WoA aisles shall be ordered main items first (Sofa, TV unit, Bed, Wardrobe, False ceiling, Headboard, Kitchen cabinets, …), then A–Z.

## Quality
Q-2490 Tag: VB2.Count  Scale: presentable boards shown out of those that pass the gate  Meter: API audit  Must: 100%  Plan: 100%
Q-2491 Tag: VB2.Clean  Scale: cards without a loading picture, or duplicates  Meter: browser + API scan  Must: 0  Plan: 0
Q-2492 Tag: VB2.Speed  Scale: Vibe Board first paint warm / Show All page turn at 500+ boards  Meter: browser timing  Must: ≤1 s / ≤150 ms  Plan: ≤0.6 s / ≤80 ms
Q-2493 Tag: VB2.Kept  Scale: changed hearts/selections/versions/board files  Meter: snapshot diff  Must: 0  Plan: 0
