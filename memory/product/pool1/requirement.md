# POOL1 — Inspirational pool: every approved VV asset, so nothing is wasted

Version: pool1 (18 Dec 2026). Programme: [../plan_inspiration.md](../plan_inspiration.md). Builds on INSP2 (Inspirational tab), INSP1 gallery, SPEC1, PDF1, CAT1, FM4 library pictures, fit option pictures, asset cards and MB boards.

## Owner's words
- "Any asset which is not in specific should be part of Inspirational in inspiration section so that our data never goes to waste."
- "Build the switch but keep it off."

## Decisions (root, as CTO)
- **What goes into the pool.** For a given flat, the Inspirational pool is the union of every approved, credited asset that is NOT in that flat's resolved Specific list:
  - approved room boards (and Home vibe boards once VIBE1 lands)
  - FM4/FM2 approved library pictures
  - approved fit option pictures
  - approved MBR AI pictures
  - non-draft asset cards
  - Specific items of other places (Private switch OFF)
  - this flat's hidden Specific items
  - PDF pictures already added as Specific elsewhere
- **What stays out.** Drafts (e.g. the 41 Marine cards), rejected or blocked pictures, unreviewed PDF candidates and archived items.
- **One appearance per picture.** Each picture shows once, deduped by picture id, then by perceptual hash.
- **Order.** The family's rooms come first, then their chosen style and level, then everything else. Within each, quality and freshness decide.
- **Filters and paging.** Category, Room, Style, Level and Source chips with counts. Search, plus "Show more" paging.
- **Two views.** The tab has "Boards" (the INSP1 gallery) and "Pictures" (all other assets), and a combined "All" view as the default.
- **Source labels.** Family-facing labels are "Inspiration board", "VV library", "From another VV home" and "AI-made picture · VV Interio". The actual society or project name shows only to staff, in staff-only meta. Another family's home is never named on screen.
- **Private switch.** "Private to this place" items never enter other flats' pools. The switch exists on every Specific item and stays OFF by default.
- **Unused report for the Owner.** Studio → "Unused pictures" lists approved assets not shown in any flat's Specific, any board or any design. Each one shows its category and room and has a quick "Add to a place…" action.

## Functional requirements
- REQ-1420 [always] The system shall build each flat's Inspirational pool from every approved, credited asset not in its resolved Specific list, as listed under Decisions.
- REQ-1421 [always] The system shall exclude drafts, rejected, blocked, archived and unreviewed items from every pool.
- REQ-1422 [always] The system shall show each picture at most once per pool, deduping by id and then by perceptual hash.
- REQ-1423 [always] The system shall rank the family's rooms first, then their chosen style and level, then the rest.
- REQ-1424 [always] The system shall offer Category, Room, Style, Level and Source filters with counts, plus search and paging.
- REQ-1425 [always] The system shall show All (default), Boards and Pictures views on the Inspirational tab.
- REQ-1426 [always] The system shall label sources for families as "Inspiration board", "VV library", "From another VV home" or "AI-made picture · VV Interio", and show place names only to staff.
- REQ-1427 [state] While a Specific item is marked Private to this place, the system shall keep it out of other flats' pools.
- REQ-1428 [always] The system shall keep the Private switch OFF by default on every item.
- REQ-1429 [event] When a Specific item is hidden from a flat, the system shall show it in that flat's Inspirational pool.
- REQ-1430 [event] When a picture is hearted from the pool, the system shall save it to the family's favourites and show it in Summary.
- REQ-1431 [always] The system shall show the Owner a Studio → Unused pictures list with "Add to a place…".
- REQ-1432 [always] The system shall load the first 24 pool cards within 3 s.
- REQ-1433 [always] The system shall show no prices and leave Specific, boards, designs and the mobile app unchanged.

## Quality
```
Q-1420 Tag: Coverage
       Scale: approved, credited assets missing from a test flat's pool that are not in its Specific
       Meter: DB set difference
       Must: 0
       Plan: 0
Q-1421 Tag: Leak
       Scale: drafts / rejected / blocked / private items appearing in any pool
       Meter: API sweep of 5 flats
       Must: 0
       Plan: 0
Q-1422 Tag: Privacy
       Scale: other societies' names visible in family-facing pool cards
       Meter: rendered text scan
       Must: 0
       Plan: 0
Q-1423 Tag: Speed
       Scale: seconds to first 24 cards
       Meter: browser, 3 trials
       Must: 3
       Plan: 1.5
```
