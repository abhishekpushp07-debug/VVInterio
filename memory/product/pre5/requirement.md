# PRE5 — Choose items, Confirm, book (Phase 10)

Phase version: phase-10 (pre5). Plan: /app/memory/product/plan_present2.md → "Phase 10 — PRE5". Builds on CARD1/PRE3/PRE4 selections (`card1_selections`, rules, audit, "Your picks" strip), MOD1 pack (spaces, categories, In-walkthrough defaults), BOOK1 (book pages, share link, PDF), PRE1 chapters. Product rules: overview.md.

## Goal
Choose items becomes the family's review and confirmation hub for this flat. For each space it shows the look, the pattern and one product per category (hearted or "Default"), what's still missing, and an "Options" jump back to the exact place to change it. Confirm freezes a version, then the family gets its book ("Your selections" by space) as a PDF and a share link. Nothing earlier breaks.

## Decisions (CTO)
- **VV flats** (flats with a MOD1 pack) get the new hub. The "coming soon" note from PRE3 goes away.
- **Older families** (flat type, no pack) keep today's Choose items and book unchanged. They only gain a "Your selections" section when they have CARD1 selections.
- **Contents per space, in this order:**
  1. Look (vibe/board)
  2. Pattern
  3. Product categories in model order, each showing the hearted pick(s), else the In-walkthrough default labelled "Default", else "Not chosen"
  4. Picks from Inspirational/WoA with their source label
- A "Whole home" look shows once at the top.
- **"Options"** opens Inspiration at that space (Pattern) or that space + category (Specific), with a "Back to Choose items" pill. Returning lands at the same spot.
- **Missing list:** "3 to choose" with the categories that have neither a pick nor a default.
- **Confirming:**
  - Confirm is staff-only, on the tablet. It is allowed with items missing, after a short sheet listing them: "Confirm anyway" / "Keep choosing" (interpreted).
  - It creates version N: a frozen snapshot of every choice, its image and its source.
  - A later change marks the hub "Changed since v<N>"; Confirm again makes v<N+1>.
  - Earlier versions and their PDFs are never altered.
- **Book:**
  - The BOOK1 pipeline gets a "Your selections" chapter: one page (or more) per space, with large images, names and the ⓘ details (size, material, finish). Never prices.
  - The PDF download appears after Confirm, in the hub and in Summary. The share link shows the latest confirmed version.
  - The Hindi title stays as in BOOK1.
- **TV:** shows the hub read-only: spaces with their chosen images, "Default" chips and the version badge. No staff controls.

## Functional requirements
- REQ-1921 [always] For a VV flat, Choose items shall list every space of the flat's pack in model order.
- REQ-1922 [always] Each space shall show its Look, its Pattern and each product category's pick(s).
- REQ-1923 [state] While a category has no pick, the system shall show its In-walkthrough item with a "Default" chip.
- REQ-1924 [unwanted] If a category has neither a pick nor a default, then the system shall show "Not chosen".
- REQ-1925 [always] Picks from Inspirational or WoA shall show their source label.
- REQ-1926 [always] A "Whole home" look shall show once at the top.
- REQ-1927 [always] The hub shall show "<n> to choose" with the names of the "Not chosen" categories.
- REQ-1928 [event] When the user taps "Options" on a pattern, the system shall open Inspiration → Pattern at that space with a "Back to Choose items" pill.
- REQ-1929 [event] When the user taps "Options" on a category, the system shall open Inspiration → Specific at that space with that category row expanded.
- REQ-1930 [event] When the user taps "Back to Choose items", the system shall return to the same space in the hub.
- REQ-1931 [event] When staff taps "Confirm", the system shall create version N with a frozen snapshot of every choice.
- REQ-1932 [unwanted] If items are "Not chosen" at Confirm, then the system shall first show them with "Confirm anyway" and "Keep choosing" (interpreted).
- REQ-1933 [unwanted] If a non-staff session or the TV calls Confirm, then the system shall refuse with 403.
- REQ-1934 [state] While the current choices differ from the latest version, the hub shall show "Changed since v<N>".
- REQ-1935 [always] A confirmed version, its book data and its PDF shall never change after confirmation.
- REQ-1936 [event] When a version is confirmed, the system shall offer "Download book (PDF)" in the hub and in Summary.
- REQ-1937 [always] The book shall contain a "Your selections" chapter with one page or more per space: large images, names, size, material and finish.
- REQ-1938 [always] The family's share link shall show the latest confirmed version's book.
- REQ-1939 [unwanted] If no version is confirmed yet, then the share link shall show "Your selections will appear here after confirmation".
- REQ-1940 [always] Older (non-VV) families shall keep their existing Choose items, book and share exactly as before.
- REQ-1941 [optional] Where an older family has CARD1 selections, its book shall add a "Your selections" chapter.
- REQ-1942 [event] When the hub opens on a paired TV, the system shall mirror the spaces, chosen images, "Default" chips and version badge within 2 s.
- REQ-1943 [always] The system shall never show a price in the hub, the book, the PDF, the share link or the TV.
- REQ-1944 [always] Only the family's own staff session, its TV and its share token shall read its versions.
- REQ-1945 [always] The book's Hindi title shall stay as in BOOK1.
- REQ-1946 [always] Confirm and each new version shall write an audit entry (who, family, version, counts, time).
- Carry-over fixes from the PRE4 E2E:
  - REQ-1947 [unwanted] If a room chip is changing, then the system shall not save a heart for the previous room.
  - REQ-1948 [always] The "Your picks" thumbnails shall show the item's image (no blank tiles).

## Quality
Q-1858 Tag: Hub.Speed  Scale: ms from opening Choose items to all spaces visible (8 spaces × 6 categories)  Meter: browser timing, 5 trials  Must: ≤ 1500  Plan: ≤ 600
Q-1859 Tag: Book.Speed  Scale: seconds from Confirm to "Download book (PDF)" ready  Meter: timing, 3 trials  Must: ≤ 60  Plan: ≤ 20
Q-1860 Tag: Book.Look  Scale: pages with stretched, blurry, cropped-wrong or missing images; text overflow  Meter: render every page to PNG, visual review  Must: 0  Plan: 0
Q-1861 Tag: Version.Integrity  Scale: changes to a confirmed version's snapshot/PDF after later edits  Meter: sha256 before/after  Must: 0  Plan: 0
Q-1862 Tag: Selection.Loss  Scale: choices missing from the hub or book vs saved selections  Meter: API compare on fixture + all real families  Must: 0  Plan: 0
Q-1863 Tag: Exposure  Scale: another family's choices or any price visible in hub/book/share/TV  Meter: API + DOM + PDF text scan  Must: 0  Plan: 0
Q-1864 Tag: Hub.Clarity  Scale: seconds for a first-time family to find what is still missing and jump to change it  Meter: human  Must: ≤ 20  Plan: ≤ 8
Q-1865 Tag: Device.Fit  Scale: overlaps / targets < 44 px at 390, 1024, TV  Meter: screenshots  Must: 0  Plan: 0
Q-1866 Tag: Regression.Older  Scale: differences in older families' Choose items/book/share output  Meter: before/after JSON + PDF page count  Must: 0  Plan: 0
