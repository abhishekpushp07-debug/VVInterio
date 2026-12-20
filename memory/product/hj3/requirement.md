# HJ3 — Home Jewels store + Room complete (Phase 22)

Phase version: phase-22 (hj3). Plan: /app/memory/product/plan_perfect.md → 22 and plan_homejewels.md → Phase 15. Built while HJ2 collection runs, so it works on whatever is approved and grows as more is approved. The Owner asked: "after the completion of room take them to a store of home jewels… highly aesthetic, highly beautiful and easy to navigate. Same hearting a card means selecting it for flat." The Room Complete TV moment was asked for earlier. Builds on HJ2 (`hj_items`, 7 tags), CARD1 selections, INSP5 image engine/SafeImg, HRT1 Heart (Home Jewels slot), BOOK2 (Home Jewels slot), the TV mirror. Product rules: overview.md.

## Goal
A calm, beautiful "Home Jewels" chapter right after Inspiration. It works like a boutique for each room of the flat: large pictures, category aisles, simple tag chips, and "Goes with your pattern" first. Hearting a jewel adds it to that room (several allowed). The jewels show in Heart, the book and on the TV. When a room becomes complete during the meeting, the TV celebrates it for 4 seconds.

## Decisions (CTO)
- **Chapter:**
  - Key `jewels`, title "Home Jewels" (phone short label "Jewels").
  - It sits between Inspiration and Heart: Welcome · Your home · InDesign · Inspiration · Home Jewels · Heart · Summary.
  - It appears only when ≥ 1 approved jewel exists, and only while the Owner setting "Home Jewels chapter" is on (default on). Turning it off hides the chapter and never deletes any hearts.
- **Only approved items** (HJ2 status `approved`) are ever shown to families. Ready, held and rejected items are never shown.
- **Layout:**
  - **Hero:** one large, calm image per room (the best-scoring jewel for that room), with the line "Little things that make <Room> yours".
  - **Room chips:** the flat's rooms, using VV model spaces or the older layout rooms, plus Whole home.
  - **Aisles:** HJ categories in a fixed calm order. Each aisle is a horizontal row of big cards, ≥ 286 px at 1280.
  - **Grid view:** a toggle to an editorial masonry grid of all jewels for the room.
  - **Filter chips:** style, material, colour, placement and size, as one row of chips that open small glass menus. A "Clear" chip resets them.
  - **Ranking:** "Goes with your pattern" puts first the jewels whose style matches the room's hearted or default pattern style and whose palette is close to it; next comes the room fit score.
- **Card + viewer:** the CARD1 card and the shared viewer (±3 prefetch). The viewer shows the title, the one-line description and a small credit line "Photo: <author> · <licence>". No prices or brands anywhere.
- **♥ hearting:**
  - ♥ opens the room picker (IND2), preselecting the room on screen. Several jewels per room are allowed (kind `jewel`, no replace rule).
  - Undo lasts 10 s.
  - A "Your jewels" tray at the bottom of each room shows that room's hearted jewels; tapping a tray item opens the viewer.
- **Heart:** the HRT1 "Home Jewels" slot shows the hearted jewels per room. The Heart room header gets a link "See Home Jewels for <Room>".
- **Book:** the BOOK2 "Home Jewels" chapter shows the hearted jewels per room, up to 6 per page. It is on by default in Book options. Draft and Confirm work as BOOK2. Earlier versions are never changed.
- **TV:** mirrors the room chip, the aisle and the open jewel. The TV grid uses the new sizes.
- **Room complete moment:**
  - When a family action during the meeting brings a room to 0 "to choose", and that room has ≥ 1 heart of any kind, the TV shows a 4-second calm full-screen moment: the room's hero image with "<Room> is complete" and a soft fade.
  - It shows at most once per room per meeting and never on page load. The tablet shows a small toast "<Room> is complete — see Home Jewels for <Room>".
  - Owner setting "Room complete moment" (default on).
  - Older families have no "to choose", so they never trigger it (interpreted).
- **Speed:** the chapter opens with its first images painted ≤ 1 s warm. Rows load lazily.
- **Empty states:** a room with no matching jewels shows "No jewels for this room yet". A filter with no match shows "Nothing matches — Clear filters".
- **Privacy:** a family sees only its own hearts. No prices.
- **Fixture:** a uitest HJ3 set of approved tiny local jewels. Tests never call AI.

## Functional requirements
- REQ-2258 [state] While at least one approved jewel exists and the setting is on, Present shall show a "Home Jewels" chapter between Inspiration and Heart.
- REQ-2259 [state] While the Owner setting "Home Jewels chapter" is off, Present shall hide the chapter (a meeting currently on that chapter keeps it until it moves on — interpreted, so a live meeting is not pulled away).
- REQ-2260 [always] Hiding the chapter shall never delete jewel hearts.
- REQ-2261 [always] The chapter shall show only approved jewels.
- REQ-2262 [always] Each room shall open with a hero image and the line "Little things that make <Room> yours".
- REQ-2263 [always] The chapter shall show room chips for this flat's rooms plus Whole home.
- REQ-2264 [always] Each room shall show category aisles of cards at least 286 px wide at 1280.
- REQ-2265 [event] When the grid toggle is tapped, the system shall show an editorial grid of the room's jewels.
- REQ-2266 [event] When a filter chip value is chosen, the system shall show only matching jewels.
- REQ-2267 [unwanted] If no jewel matches the filters, then the system shall show "Nothing matches — Clear filters".
- REQ-2268 [always] Jewels matching the room's pattern style and palette shall be ranked first under "Goes with your pattern".
- REQ-2269 [always] The jewel viewer shall show the title, the description and "Photo: <author> · <licence>".
- REQ-2270 [event] When ♥ is tapped on a jewel, the system shall open the room picker with the room on screen preselected.
- REQ-2271 [always] A room shall accept several hearted jewels.
- REQ-2272 [event] When a jewel heart is saved or removed, the system shall show an Undo toast for 10 seconds.
- REQ-2273 [always] Each room shall show a "Your jewels" tray of its hearted jewels.
- REQ-2274 [always] Heart shall list hearted jewels in each room's Home Jewels slot.
- REQ-2275 [always] Each Heart room header shall link "See Home Jewels for <Room>".
- REQ-2276 [always] The book shall include a Home Jewels chapter with hearted jewels per room.
- REQ-2277 [event] When the tablet changes room, aisle or open jewel, the paired TV shall mirror it within 2 s.
- REQ-2278 [event] When a family action brings a room with at least one heart to 0 "to choose", the TV shall show "<Room> is complete" for 4 seconds.
- REQ-2279 [always] The Room complete moment shall show at most once per room per meeting.
- REQ-2280 [always] The Room complete moment shall never show on page load.
- REQ-2281 [optional] Where the Owner turns "Room complete moment" off, the system shall not show it.
- REQ-2282 [always] A room with no matching jewels shall show "No jewels for this room yet".
- REQ-2283 [always] Home Jewels, its viewer, Heart, book and TV shall show no prices.
- REQ-2284 [always] Earlier confirmed versions and their PDFs shall never change.

## Quality
Q-1960 Tag: HJS.Speed  Scale: ms from opening the chapter to first images painted (warm)  Meter: browser timing, 3 runs  Must: ≤ 1500  Plan: ≤ 1000
Q-1961 Tag: HJS.View  Scale: ms worst warm viewer step  Meter: 3 runs × 10 steps  Must: ≤ 200  Plan: ≤ 120
Q-1962 Tag: HJS.Taps  Scale: taps from seeing a jewel to hearted for the room on screen  Meter: browser script  Must: ≤ 3  Plan: 2
Q-1963 Tag: HJS.Leak  Scale: non-approved jewels visible to families/TV/share  Meter: API + DOM  Must: 0  Plan: 0
Q-1964 Tag: HJS.Moment  Scale: wrong Room complete moments (on load, repeated, or incomplete room)  Meter: browser script, 5 scenarios  Must: 0  Plan: 0
Q-1965 Tag: HJS.Look  Scale: stretched/blurry/broken images, clipped chips at 1024/1280/390/TV  Meter: screenshots  Must: 0  Plan: 0
Q-1966 Tag: HJS.Kept  Scale: changes to earlier versions, older books, Heart/Inspiration behaviour  Meter: SHA + snapshot diff  Must: 0  Plan: 0
