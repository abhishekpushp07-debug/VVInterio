# APP4b — Phone/tablet Home Jewels + Room complete (Phase 23, part b)

Phase version: phase-23b (app4). Adds the HJ3 web chapter to the Expo app. Same rules as APP4a (`requirement.md` in this folder). Web reference: hj3/requirement.md.

## Decisions (CTO)
- **Chapter:** "Home Jewels" ("Jewels" on phone) sits between Inspiration and Heart. It shows only when the web would show it (same API), and only approved jewels appear.
- **Layout:** room chips + Whole home; a hero with "Little things that make <Room> yours"; aisles as horizontal rows (phone cards ≥ 172 pt, tablet ≥ 286 pt); a Grid toggle; filter chips (style, material, colour, placement, size) as bottom-sheet menus with Clear and "Nothing matches — Clear filters"; "Goes with your pattern" first.
- **Viewer:** swipe and pinch with ±3 prefetch, showing the title, description and "Photo: <author> · <licence>". No prices.
- **♥:** the room picker with the room on screen preselected; several per room; Undo; a "Your jewels" tray.
- **Heart:** a Home Jewels slot per room and the link "See Home Jewels for <Room>". **Book:** the Home Jewels pages come from the server book.
- **Room complete:** when the server reports a room complete after a heart action, the app shows the toast "<Room> is complete — see Home Jewels for <Room>" (the TV moment comes from the server, as on the web).
- **Empty:** "No jewels for this room yet".

## Functional requirements
- REQ-2310 [state] While the web shows the Home Jewels chapter, the app shall show it between Inspiration and Heart.
- REQ-2311 [always] The app shall show only approved jewels.
- REQ-2312 [event] When ♥ is tapped on a jewel, the app shall open the room picker with the room on screen preselected.
- REQ-2313 [always] A room shall accept several hearted jewels.
- REQ-2314 [always] Each room shall show a "Your jewels" tray of its hearted jewels.
- REQ-2315 [always] The jewel viewer shall show the title, the description and "Photo: <author> · <licence>".
- REQ-2316 [event] When a filter chip value is chosen, the app shall show only matching jewels.
- REQ-2317 [unwanted] If no jewel matches the filters, then the app shall show "Nothing matches — Clear filters".
- REQ-2318 [event] When the server reports a room complete, the app shall show "<Room> is complete — see Home Jewels for <Room>".
- REQ-2319 [always] Heart shall list each room's hearted jewels.
- REQ-2320 [always] The app shall show no prices in Home Jewels.

## Journeys
- JRN-1722 · steps: 390 px phone VV meeting · expected: chapter "Jewels" between Inspiration and Heart; only approved jewels.
- JRN-1723 · steps: Living room → filter Material, then no match, then Clear · expected: narrowing, "Nothing matches — Clear filters", restored.
- JRN-1724 · steps: open a jewel and swipe 10 times · expected: title, description, credit; ≤ 150 ms warm; not stretched; no prices.
- JRN-1725 · steps: ♥ 2 jewels for Living room, Undo the second · expected: both in the tray, then only the first.
- JRN-1726 · steps: open Heart · expected: the Living room Home Jewels slot lists the jewel; "See Home Jewels for Living room" opens it.
- JRN-1727 · steps: complete Study on VV C (Wall art pick) · expected: the toast "Study is complete — see Home Jewels for Study".
- JRN-1728 · steps: tablet 1024×768 · expected: cards ≥ 286 pt; layout clean.
