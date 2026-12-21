# INSP6: Inspiration polish (Phase 36)

Phase version: phase-36 (insp6). Plan: plan_vibe.md → 36. Product: overview.md F-91. Takes over VB2 pockets 16–17 (WoA category search, main items first).
Source: Owner live feedback after the 21 Dec deploy. CTO decisions are made on Owner authority.

## Goal
In the meeting's Inspiration chapter, every section looks like World of Aesthetics:
- categories run in a pretty horizontal bar;
- the best false-ceiling pictures come first;
- staff can find any category fast, with the main items first.

## Owner intent (CTO decisions)
- **P0 carry-overs from VBL1 (small fixes):**
  - Summary at 390: the "Products from the vibe" rows overflow the screen. The "Keep" label is cut off on the right. They must fit at 390 / 1024 / 1280.
  - Summary and Heart show raw category labels such as "BOOKSHELVES MAHOGANY" for Design-board items. Show the friendly category name from the LIB1 taxonomy, e.g. "Bookshelf"; if none matches, use the item type in Title Case. Display only; stored data stays as it is.
- **Specific section:** categories are listed vertically today. They shall use the same horizontal category bar (sticky chips) and the same row style as the World of Aesthetics section, reusing WoA's component. Content and order inside each category are unchanged.
- **False ceiling swap (Inspiration chapter only):**
  - The Inspirational section's "False ceiling" shows the cards that World of Aesthetics "False ceiling" shows today (the good set).
  - The WoA section's "False ceiling" shows the pictures the Inspirational section showed before.
  - This is a display rule only: no record moves.
  - It is behind the Owner switch "False ceiling swap", default ON. OFF restores today's display exactly.
  - Hearts on those cards keep working and stay linked to the same items.
  - The staff World of Aesthetics page (outside the meeting) is unchanged. (interpreted)
- **WoA category search + main items first** (Inspiration WoA section and the staff WoA page):
  - A search box filters categories by name and synonyms: TV unit/TV cabinet/TV panel, bed/beds, false ceiling/ceiling, wardrobe/almirah, kitchen/modular kitchen, sofa/couch, headboard, dining, study/desk, pooja/mandir, shoe rack, crockery, vanity, etc.
  - Matching categories appear first, ordered by the main-items order.
  - Main-items order for the rows and the chip bar: Sofa, TV unit, Bed, Headboard, False ceiling, Kitchen, Wardrobe, Dining, Pooja, Study, Crockery, Shoe rack, then the rest in today's order.
  - Search inside a category keeps working as today.

## Golden rules
- No change to items, aisles, library cards, hearts or Inspirational pool records.
- Switch OFF = byte-identical to today's display.
- Snapshot before and diff after.
- Tests use throwaway DBs or exact-ID fixtures. 0 paid AI calls. MEET3 and VBL1 stay intact.

## Functional requirements
- REQ-2540 [always] The Summary vibe-products rows shall fit within the screen at 390, 1024 and 1280 px.
- REQ-2541 [always] Heart and Summary shall show a friendly category name instead of a raw uppercase label.
- REQ-2542 [always] The Specific section shall show its categories in the same horizontal category bar and row style as World of Aesthetics.
- REQ-2543 [state] While "False ceiling swap" is ON, the Inspirational section's False ceiling shall show the WoA False ceiling cards, and the WoA section's False ceiling shall show the former Inspirational pictures.
- REQ-2544 [optional] Where "False ceiling swap" is OFF, the system shall show today's False ceiling content in both sections.
- REQ-2545 [event] When staff type in the WoA category search, the system shall show the matching categories, including synonym matches, ordered main items first.
- REQ-2546 [always] WoA rows and chips shall be ordered main items first (Sofa, TV unit, Bed, Headboard, False ceiling, Kitchen, Wardrobe, Dining, Pooja, Study, Crockery, Shoe rack), then the rest.
- REQ-2547 [unwanted] If the search matches nothing, then the system shall show "No category matches '<text>'" with a Clear button.

## Quality
```
Q-2540  Tag: INSP6.Fit
        Scale: horizontal overflow pixels in Summary/Heart/Specific at 390/1024/1280
        Meter: browser (scrollWidth − clientWidth) + screenshots
        Must: 0
        Plan: 0
Q-2541  Tag: INSP6.SearchSpeed
        Scale: ms from keystroke to filtered categories
        Meter: browser timing, 10 queries
        Must: ≤200 ms
        Plan: ≤80 ms
Q-2542  Tag: INSP6.Kept
        Scale: changed items / aisles / library cards / hearts / pool records
        Meter: snapshot diff
        Must: 0
        Plan: 0
Q-2543  Tag: INSP6.Look
        Scale: the Owner says Specific looks like WoA and the FC swap looks right
        Meter: human
        Must: yes
        Plan: yes
```
