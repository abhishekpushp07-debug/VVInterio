# INSP1 — Inspiration boards in World of Aesthetics (see, sort, open)

Version: insp1 (18 Dec 2026). Builds on MB23R–MBR4 (415 approved boards) and World of Aesthetics (phase6; Woa.jsx).

## Owner's words
"Where to see. Cant see. Also every one of them is properly sorted and accessible from world of aesthetics right?"

## Finding (root)
World of Aesthetics → "Mood boards & colours" (/boards) shows only colour swatch cards. It has no poster images, mixes all board types, has no room, style or level filter, and doesn't show the World of Aesthetics menu bar. The full posters are visible only in Studio → Poster studio → Board library (Owner/Designer) and in Present → Colours.

## Decisions (root, as CTO)
- World of Aesthetics' third option becomes "Inspiration boards", with three tabs:
  - **Room boards:** the posters.
  - **Home vibe:** filled by VIBE1.
  - **Colours:** today's swatch cards, unchanged.
- Only approved boards are shown, through MB_VISIBLE and each board's credited render. There are no prices anywhere.
- Board library gets its own sidebar entry under Design for Owner and Designer.

## Functional requirements
- REQ-1270 [always] The system shall label World of Aesthetics' third option "Inspiration boards" and show the WoA menu bar on that page.
- REQ-1271 [always] The system shall show approved boards as poster images in a gallery on the "Room boards" tab.
- REQ-1272 [always] The system shall offer filters for Room, Style, Level (Minimal / Modern / Luxe) and Colour family, plus a search box, and show the count of matching boards.
- REQ-1273 [always] The system shall sort boards by Room then Style by default, with "Newest" and "Most loved" as other sorts.
- REQ-1274 [event] When staff open a board, the system shall show it full screen with zoom, the style, room, level, palette, story line and credits, plus Previous/Next within the current filter.
- REQ-1275 [event] When staff tap the heart on a board, the system shall save it to the chosen family's favourites using the existing WoA favourites flow.
- REQ-1276 [always] The system shall keep the existing colour swatch cards on a "Colours" tab.
- REQ-1277 [always] The system shall show a "Home vibe" tab that says "Coming soon" until VIBE1 fills it. (interpreted)
- REQ-1278 [always] The system shall add "Board library" to the sidebar under Design for Owner and Designer.
- REQ-1279 [always] The system shall load the gallery with thumbnails first, then full images on demand.
- REQ-1280 [always] The system shall keep Present, the board library, the existing /api/library/boards contract and the mobile app unchanged (additive only).
- REQ-1281 [unwanted] If a signed-out user calls the new gallery API, then the system shall refuse with 401.

## Quality
```
Q-1270 Tag: Gallery.Speed
       Scale: seconds from opening Room boards to the first 24 posters visible (preview, desktop)
       Meter: browser check, 3 trials
       Must: 3
       Plan: 1.5 (estimate)
Q-1271 Tag: Findability
       Scale: taps from the World of Aesthetics menu to a specific board (e.g. Japandi · Kids room)
       Meter: browser check
       Must: 4
       Plan: 3
Q-1272 Tag: Accuracy
       Scale: boards shown under a Room/Style/Level filter that do not match it
       Meter: API sweep across all filter values
       Must: 0
       Plan: 0
```

## Added 18 Dec (Owner): inside Present, and "Move to…" on every card
Owner's words: "Families can't see it if I can't access it directly from the presentation module while showing flats to family." and "On each card, I should get an option, when accessing it, to transfer it to another section."

Decisions (root, as CTO):
- **Present access:** Present gets an "Inspiration" button in its top bar, available from every chapter. It opens the same gallery inside the meeting, already filtered to this family's rooms and chosen style. Hearts save to this family.
  - It shows no prices and no staff-only controls on the TV mirror.
  - The existing Designs → Inspiration tab opens the same gallery.
- **Who moves cards:**
  - **Owner and Designer:** get "Move to…" on every board and picture card: gallery viewer, board library, Studio → Assets cards, Needs review, and the staff-only view in Present.
  - **Consultants and other staff:** get "Wrong room? Tell the studio", which queues the card for the Owner.
- **What a move does:**
  - It changes only the card's room or section label, never its file or credits.
  - It is logged with who and when, and can be undone.
  - The card shows under its new room immediately.
  - Moving a board never changes approval status.
  - Moving a picture that is already placed in designs lists those placements and asks for confirmation. Placements themselves are not changed.

- REQ-1282 [always] The system shall show an "Inspiration" button in Present's top bar on every chapter (staff view).
- REQ-1283 [event] When staff tap Inspiration in Present, the system shall open the Room boards and Home vibe gallery inside the meeting, pre-filtered to the family's rooms and chosen style, with "Show all" to clear.
- REQ-1284 [event] When staff heart a board inside Present, the system shall save it to that family's favourites and show it in the Summary.
- REQ-1285 [state] While the TV mirror is on, the system shall mirror the opened board full-screen and hide Move, Report and filter controls.
- REQ-1286 [always] The system shall show no prices, quotations or credits-editing controls in Present's gallery.
- REQ-1287 [always] The system shall show "Move to…" on every board and picture card for Owner and Designer, offering a Room (the VV room list) and, for pictures, a Section (item category).
- REQ-1288 [event] When a card is moved, the system shall save the new room or section, record old→new, who and when, and show "Moved to <room> · Undo".
- REQ-1289 [event] When Undo is tapped, the system shall restore the previous room or section.
- REQ-1290 [unwanted] If a moved picture is already used in designs or boards, then the system shall list where it is used and ask "Move anyway?" before saving, without changing those placements.
- REQ-1291 [always] The system shall show "Wrong room? Tell the studio" on boards and pictures for Consultant, Front desk and Estimator. It saves a report with an optional suggested room to a "Reported cards" list for the Owner.
- REQ-1292 [event] When the Owner opens Reported cards and taps Move or Dismiss, the system shall apply the move (as REQ-1288) or close the report, recording who and when.
- REQ-1293 [always] The system shall show a "Recently moved" list (last 100 moves with Undo) to the Owner in the board library.
- REQ-1294 [unwanted] If a signed-out user or a role without rights calls the move API, then the system shall refuse with 401 or 403.
