# INSP6 journeys

superseded: the vertical category list in the Specific section, the alphabetical/today's aisle order in the Inspiration WoA section, and the False ceiling content of both sections while the switch is ON.

- JRN-1890 · steps: Summary and Heart on the VBL1 fixture flat at 390, 1024 and 1280 · expected: every "Products from the vibe" row and its Keep label is fully visible; there is no sideways scroll; categories read as friendly names, e.g. "Bookshelf", never "BOOKSHELVES MAHOGANY".
- JRN-1891 · steps: Inspiration → Specific · expected: the categories sit in a horizontal sticky chip bar with rows like World of Aesthetics; tapping a chip scrolls to that row; the content in each row is the same as before.
- JRN-1892 · steps: Inspiration → Inspirational → False ceiling, then World of Aesthetics → False ceiling (switch ON) · expected: Inspirational shows the former WoA false-ceiling cards; WoA shows the former Inspirational pictures; hearting a card works and appears in Heart.
- JRN-1893 · steps: Owner sets "False ceiling swap" OFF → reopen both sections; then ON again · expected: OFF shows exactly today's content in both; ON swaps them back; no record changes.
- JRN-1894 · steps: World of Aesthetics → category search: "tv cabinet", "beds", "ceiling", "almirah", "sofa" · expected: TV unit, Bed, False ceiling, Wardrobe and Sofa are found (synonyms work); main items are listed first; each search shows results in ≤200 ms.
- JRN-1895 · steps: open World of Aesthetics with no search (meeting and staff page) · expected: rows and chips start with Sofa, TV unit, Bed, Headboard, False ceiling, Kitchen, Wardrobe, Dining…, then the rest.
- JRN-1896 · steps: search "xyzq" · expected: "No category matches 'xyzq'" with Clear; Clear restores all categories.
- JRN-1897 · steps: snapshot diff + MEET3/VBL1 regressions · expected: 0 changed items, aisles, cards, hearts or pool records; "PDF in meeting" is still OFF; Show All still shows 504.
