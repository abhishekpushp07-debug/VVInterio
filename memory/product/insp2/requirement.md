# INSP2 — Inspiration chapter in Present (Specific · Inspirational · World of Aesthetics)

Version: insp2 (18 Dec 2026). Programme: [../plan_inspiration.md](../plan_inspiration.md). Builds on SIM2 Present chapters, INSP1 (gallery, top-bar Inspiration, TV focus), SPEC1 (`/api/spec/flats/{fid}/resolved`), PDF1 (page provenance), CAT1 (live categories and rooms) and WoA (Woa.jsx, shop by room or category, boards, films).

## Owner's words
- "Inspiration section is also there na in presentation module just after indesign. Inspiration section should have 3 tabs 1. Specific 2. Inspirational 3. World of aesthetics"
- "In detail and with proper picture."

## Decisions (root, as CTO)
- **Chapter order:** Welcome · Your home · Designs · **Inspiration** · Colours · Choose items · Summary.
  - The phone chapter grid becomes 4 + 3.
  - The INSP1 top-bar Inspiration button now jumps to this chapter, and a "Back to <chapter>" chip returns to where staff were.
- **Specific tab:**
  - Shows this flat's resolved Specific pictures as big picture cards (a masonry grid; the first picture of each room is shown large).
  - Grouped by the family's rooms in flat order, then by category.
  - Room and category chips show counts.
  - Each card carries a small provenance line ("Made for this tower", "From Hettich catalogue p. 12").
  - Empty state: "Pictures made for this home will appear here", with a button to Inspirational.
- **Inspirational tab:** shows the INSP1 room-board gallery pre-filtered to the family's rooms and style, for now. POOL1 extends it to every unused asset.
- **World of Aesthetics tab:** opens WoA (Shop by room, Shop by category, Inspiration boards, Inspiration & films) inside the meeting, with this family as the open family. Hearts save to this family.
- **Viewer:** full screen with swipe, pinch or zoom, caption, category, room, level and provenance or credits, and a heart.
  - Staff-only controls: "Show on TV", "Move to…", and "Hide from this flat" (Owner and Designer, with a confirm).
  - The TV shows only the picture and its caption.
- **Hearts:** go to the family's favourites, appear in Summary now, and feed the BOOK1 book later.
- **No prices** anywhere. The TV never shows staff controls or filters.

## Functional requirements
- REQ-1400 [always] The system shall show an Inspiration chapter between Designs and Colours in Present, on desktop, tablet and phone.
- REQ-1401 [event] When staff tap the top-bar Inspiration button, the system shall open the Inspiration chapter and offer "Back to <previous chapter>".
- REQ-1402 [always] The system shall show three tabs in the chapter: Specific, Inspirational, World of Aesthetics, opening on Specific when the flat has any Specific pictures and on Inspirational otherwise.
- REQ-1403 [always] The system shall show the flat's resolved Specific pictures grouped by the family's rooms in flat order, then by category, as large picture cards.
- REQ-1404 [always] The system shall show room and category chips with counts that filter the Specific tab.
- REQ-1405 [always] The system shall show each Specific card's provenance ("Made for this flat / tower / project", "From <PDF> p. N").
- REQ-1406 [state] While a flat has no Specific pictures, the system shall show "Pictures made for this home will appear here" with a button to Inspirational.
- REQ-1407 [always] The system shall show the room-board gallery on Inspirational, pre-filtered to the family's rooms and style, with "Show all".
- REQ-1408 [always] The system shall open World of Aesthetics inside the meeting with this family as the open family.
- REQ-1409 [event] When staff open a picture, the system shall show it full screen with swipe, zoom, caption, category, room, level, provenance or credits and a heart.
- REQ-1410 [event] When a picture is hearted, the system shall save it to the family's favourites and show it in Summary.
- REQ-1411 [event] When staff tap "Show on TV", the system shall mirror only the picture and caption on the TV.
- REQ-1412 [event] When the Owner or a Designer taps "Hide from this flat" and confirms, the system shall hide the Specific item from this flat using the SPEC1 hide (restorable).
- REQ-1413 [always] The system shall load the first 24 cards of any tab within 3 s, lazy-loading the rest.
- REQ-1414 [always] The system shall show no prices, and the TV shall never show filters or staff controls.
- REQ-1415 [always] The system shall leave the other six chapters, their APIs, the mobile app and existing hearts unchanged.

## Quality
```
Q-1400 Tag: Speed
       Scale: seconds from opening a tab to the first 24 cards visible (preview, desktop)
       Meter: browser check, 3 trials per tab
       Must: 3
       Plan: 1.5
Q-1401 Tag: Picture.Presence
       Scale: card width of the large first picture per room on a 1366-px screen
       Meter: browser measurement
       Must: 480 px
       Plan: 640 px
Q-1402 Tag: Phone
       Scale: overlapping/off-screen controls at 390×844 in the chapter and viewer
       Meter: emulation
       Must: 0
       Plan: 0
```
