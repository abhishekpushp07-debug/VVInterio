# VB1 — Vibe Board: choose a board for a room or the whole home; its products fill the rooms until you ♥ replacements (Phase 28, 25 pockets)

Phase version: phase-28 (vb1). Plan: plan_vibe.md → 28. Journey IDs are JRN-1821 to JRN-1835, because LIB1-LIVE uses JRN-1801 to JRN-1807.

**Owner, 20 Dec (verbatim intent):**
- "The board stays exactly as it is. When you click it, its products show with their categories. Selecting a vibe asks which room it's for. Its products then go into that room, and until a product is hearted, the vibe board and its products stay in that room. When, say, a bed or any product is replaced, that product of the vibe board is replaced in that room by the one that was hearted."
- "Example: chose Moonlight as home vibe, meaning the whole house has the same vibe, basically one board for all spaces. Now the customer chose 3 beds for different rooms, so the bed of the vibe board will be replaced in the Heart section with the products the customer chose by hearting. Same for all."
- Earlier: "InDesign: remove Designs, Home Vibe, Room by Room; keep Inspiration, renamed Vibe Board; mix Colours in; include the 41 Boards from Inspiration → Inspirational; Show All → a 5×5 listing inside the presentation; make it beautiful." "Backend: search which customer selected which vibe."

**What the CTO understood (the rules of this phase):**
1. **A board is never altered.** It is shown whole, as it is: the same picture, name and colours.
2. **Opening a board** shows the board large, with its products listed underneath, grouped by category: Sofa, Bed, Lights… Each product has its name and a small picture where we have one (see 15).
3. **Choosing a board** ("Use this vibe") asks "For which room?", with this flat's rooms plus Whole home. Choosing again for the same room replaces the previous vibe there, with Undo.
4. **Whole home** = one board for every space. Its products are spread to every room where that kind of product belongs: the board's bed goes to every bedroom, its sofa to Living, its dining table to Dining, and lights, rugs, curtains and art to every room they fit.
5. **A room board beats the Whole home board** for that room.
6. **Until the family hearts something, the board and its products ARE the room's plan.** A hearted product replaces only the board's product of the same category, in that room only. Three different hearted beds for three bedrooms → each bedroom shows its own hearted bed. The board's bed stays only where nothing was hearted.
7. Heart, Summary, the book and the TV all show exactly this, through the SEL1 room plan engine, which already implements "hearted wins, vibe fills the rest, tick to leave out".

## Decisions (CTO)
- **InDesign becomes one sub-tab, "Vibe Board".** Designs, Home Vibe and Room by Room are hidden from view. Their code and data are kept, and old hearts on them still count (rule 18).
- **Vibe Board contents** (deduplicated by board code / sha256):
  - the curated InDesign mood boards;
  - every approved Inspirational "Board" (POOL1; 41 on live, 282 in preview, never hard-coded);
  - the Colours palettes, shown as colour boards (they carry colours, no products).
- **Layout:**
  - a calm hero ("Find your home's vibe");
  - sections as horizontal rows: "For your whole home", then one row per style family (Modern, Minimal, Luxe, Traditional/Indian, Boho, Japandi… from the board styles), then "Colour palettes";
  - every row has "Show All";
  - cards are large (≥ 286 px at 1280), as INSP5;
  - the shared image engine (±3 prefetch).
- **Show All** opens an in-presentation overlay grid: 5 columns × 5 rows per page at 1280 (4×4 at 1024, 2 columns on phone), with page arrows, swipe and keys, ♥/"Use this vibe" on each card, and "Back to Vibe Board". Never a new tab.
- **Board detail (rule 2):**
  - the full board picture untouched;
  - name, style and palette swatches;
  - "Products in this vibe" grouped by taxonomy category (LIB1), each with its name and picture;
  - a primary button "Use this vibe" → room picker (rule 3).
- **Room fit table** (LIB1 taxonomy): category → room kinds. For example:
  - bed, wardrobe, bedside, dresser → bedrooms;
  - sofa, coffee table, TV unit → living;
  - dining table and chairs → dining;
  - study table → study;
  - kitchen cabinets → kitchen;
  - vanity → bath;
  - lights, rugs, curtains, art, mirrors, decor, plants → any room.
  Room kinds come from the MOD1 space names through the GAL1/IND2 matcher.
- **Room plan (SEL1 engine, extended):**
  - the room's vibe = its own board, else the Whole home board;
  - vibe products = the board's items whose category fits this room;
  - hearted products replace by category in that room only (allow-several categories keep all hearted);
  - ticks still work;
  - older families keep Customise (SEL1).
- **Product pictures in the board's product list (rule 15):**
  - The board picture itself is NEVER changed.
  - Each product's picture comes, in order, from:
    1. a staff "Pick a picture" override;
    2. that item's own crop, read from the board by LIB1 and filed in World of Aesthetics under its category;
    3. the precise library match (SEL1, 50/50 precision);
    4. a CLIP match;
    5. the neutral name tile.
- **Earlier hearts (rule 18):** existing design / vibe / palette / board hearts are read as that room's vibe (latest wins), never rewritten.
- **Vibe search (Studio):** a "Vibe search" page.
  - Type a board name or code, or pick a style or colour, to see which customers chose it.
  - Results show family, flat, rooms, date and stage, with a link to the profile.
  - The board's usage count also shows on its Studio card.
  - Owner, Sales Manager and Designer see it; Front desk sees names only, with masked phones.
- **TV:** mirrors the Vibe Board rows, Show All page, board detail and "Use this vibe".
- **No prices.** Families see only their own choices.

## The 25 pockets
1. Data audit: count boards per source; items per board with category coverage; duplicates; picture sizes. Report it.
2. LIB1 taxonomy hook: room-fit table + space-name → room-kind matcher, with tests.
3. Vibe Board source merge API: curated + 41 Inspirational + palettes, deduplicated, with section/style assignment.
4. Hide Designs, Home Vibe and Room by Room (setting kept for the Owner). Vibe Board becomes the only sub-tab.
5. Vibe Board layout: hero + sectioned rows + large cards (web 1280/1024/390).
6. Show All overlay 5×5 grid with paging, keys, swipe and Back.
7. Board detail view: the untouched board, swatches, and "Products in this vibe" by category.
8. Product thumbnails in detail (override → own board crop filed in WoA → library match → CLIP → name tile). The board itself is untouched.
9. "Use this vibe" → room picker (rooms + Whole home); replace the earlier vibe with Undo.
10. Whole home spread via room fit (engine + tests: bed → every bedroom).
11. Room board beats Whole home (tests).
12. SEL1 plan integration: board items as the vibe products per room, by room fit.
13. Hearted replaces per room only. The "3 beds in 3 bedrooms" test and the "Moonlight whole home" fixture.
14. Allow-several categories (lights) keep all hearted; ticks still work.
15. Heart section: per room, the vibe board thumbnail + products by category with labels ("From your vibe" / "You chose ♥ · replaces <board item>").
16. Summary "Your choices": the same, plus the board picture per room / Whole home.
17. Book: a Whole home / room vibe page with the board picture, then per-room products with the replacements.
18. Earlier hearts read as vibes (design/vibe/palette/board), read-only. A snapshot shows 0 changed rows.
19. TV mirror: rows, Show All page, board detail, the chosen-room toast.
20. Vibe search page + per-board usage count + roles and masking.
21. Colour palettes as colour boards (colours only, no products); chosen palette shown in Heart, Summary and book.
22. Speed: prefetch, ±3 engine in detail and Show All; ≤ 1 s first paint; ≤ 150 ms grid paging.
23. Empty and error states ("No products listed for this board", "Couldn't save — try again. Ref …").
24. Tests + snapshots (hearts, selections, versions SHA, older books) + no-price check + isolation.
25. Independent E2E (CTO-run tester).

## Functional requirements
- REQ-2441 [always] InDesign shall show one sub-tab named "Vibe Board".
- REQ-2442 [always] Vibe Board shall include the curated mood boards, the Inspirational Boards and the colour palettes, without duplicates.
- REQ-2443 [always] Vibe Board shall show boards in sectioned horizontal rows of large cards.
- REQ-2444 [event] When "Show All" is tapped on a row, the system shall open a 5×5 grid of that row's boards inside the presentation.
- REQ-2445 [event] When a board is opened, the system shall show the board unchanged with its products grouped by category.
- REQ-2446 [always] Each product in a board's list shall show its name and a picture or neutral name tile.
- REQ-2447 [always] The system shall never alter a board's picture.
- REQ-2448 [event] When "Use this vibe" is tapped, the system shall ask "For which room?" with this flat's rooms plus Whole home.
- REQ-2449 [event] When a room already has a vibe and another is chosen, the system shall replace it and show Undo.
- REQ-2450 [state] While Whole home has a board, every room without its own board shall use the Whole home board's products that fit that room.
- REQ-2451 [always] A room's own board shall take precedence over the Whole home board for that room.
- REQ-2452 [always] A hearted product shall replace the board's product of the same category in that room only.
- REQ-2453 [always] Rooms without a hearted product in a category shall keep the board's product of that category.
- REQ-2454 [always] Heart, Summary, the book and the TV shall show each room's board and products per these rules.
- REQ-2455 [always] Earlier design, vibe, palette and board hearts shall count as that room's vibe without being rewritten.
- REQ-2456 [event] When staff search a vibe in Studio, the system shall list the customers who chose it, with rooms and dates.
- REQ-2457 [always] Front desk shall see vibe search results with masked phone numbers.
- REQ-2458 [event] When the tablet opens a row, Show All page or board, the paired TV shall show the same within 2 s.
- REQ-2459 [always] Colour palettes shall carry colours only and add no products.
- REQ-2460 [unwanted] If a board lists no products, then its detail shall show "No products listed for this board".
- REQ-2461 [always] Vibe Board, Heart, Summary, book and TV shall show no prices.

## Quality
Q-2011 Tag: VB.Rule  Scale: rooms whose products break rules 4–6 in the fixtures (Moonlight whole home + 3 hearted beds; room board over whole home)  Meter: API diff vs answer key  Must: 0  Plan: 0
Q-2012 Tag: VB.Taps  Scale: taps from seeing a board to its products in a chosen room  Meter: browser script  Must: ≤ 4  Plan: 3
Q-2013 Tag: VB.Speed  Scale: ms first paint of Vibe Board / Show All page change (warm)  Meter: browser timing  Must: ≤ 1500 / ≤ 300  Plan: ≤ 1000 / ≤ 150
Q-2014 Tag: VB.Kept  Scale: changed earlier hearts/selections/versions  Meter: snapshot + SHA  Must: 0  Plan: 0
Q-2015 Tag: VB.Pics  Scale: % of products shown in a board's detail (listed + seen) with a real picture (not a name tile)  Meter: API over all boards (the deduplicated room boards)  Must: ≥ 55 (CTO, 21 Dec; audit 56.3)  Plan: ≥ 75  Now: 75.3 after the verified look-alike pass
  Named tiles are acceptable only as a beautiful fallback (category line icon on a soft tint from the board's own palette, the name in two lines, a small "From the vibe" caption, same size and radius as picture cards) — never a blank box. A whole board / room picture never stands in for a product (the 34 'board picture' cases were removed). Library look-alikes (method 'ai_lookalike': top-3 free CLIP candidates in the same category, material rule, one ~₹0.01 verify call each, best "yes" ≥ 0.8; pilot 50 judged 28/29 = 97% precise) are labelled internally as look-alikes, never as the board's own crop.
Q-2016 Tag: VB.Look  Scale: clipped/stretched/blank cards, altered board pictures at 1280/1024/390/TV  Meter: screenshots + sha of board files  Must: 0  Plan: 0


## LIB1 inputs (CTO decision, 20 Dec, after the LIB1 board run)
- LIB1 read 764 unique board pictures. 456 listed items have their own board crop. 1,501 **seen products** (visible in the board but not on its list) are stored separately as `board.seen_products`. 422 boards are flagged "item list doesn't match picture" (Need a look).
- In a board's product list, VB1 shows two groups: **In this board** (listed items with their own crop, plus seen products) and **Also in this vibe** (listed items without a crop, which use a library look-alike or a named tile). low_res crops appear only as thumbnails here, never as large cards.
- **Room auto-fill stays list-based (SEL1, unchanged).** Seen products never auto-fill a room. The customer can heart or add them to a room, and staff can promote a seen product into the board list from Studio → Need a look. Open drafts, room plans and confirmed versions are not changed by LIB1 data.
- The 41 Inspirational Boards are what the Owner sees on live. Preview has 282 approved boards behind that tab. VB1 merges by source and works on whatever count the environment has. Never hard-code 41.
