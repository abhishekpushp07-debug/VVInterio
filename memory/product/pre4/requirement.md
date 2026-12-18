# PRE4 — Inspirational + World of Aesthetics become selectable (Phase 9)

Phase version: phase-9 (pre4). Plan: /app/memory/product/plan_present2.md → "Phase 9 — PRE4". Builds on PRE3 (Inspiration toggle bar, Pattern/Specific, TvInspo), CARD1 (card, heart sheet, rules, `card1_selections`), POOL1 pool pictures, World of Aesthetics (WoA), PAT1/PROD1, MOD1 resolver. Product rules: overview.md.

## Goal
The Inspirational and World of Aesthetics tabs become real options. Every item is a CARD1 card a family can heart for a room and a product category (or for a room's look). They also bring in the unused assets from other towers and models (e.g. Pearl's) by category, so nothing is wasted. Choices flow into Choose items and Summary exactly like Specific picks.

## Decisions (CTO)
- **Inspirational shows:**
  - the existing pool pictures (POOL1);
  - patterns and products from *other* models, towers and projects that this flat doesn't already have ("From other homes"), grouped by product category.
  This flat's own items are excluded, because they already sit in Pattern/Specific.
- **World of Aesthetics** shows its existing boards and pictures as cards.
- **Hearting:**
  - The heart sheet asks the room (current room preselected) and, for a product-like item, the product category (prefilled from tags or the source, editable).
  - A board or vibe can be saved as the room's "Look" (vibe), or as "Whole home".
  - CARD1 rules apply: a category that isn't "allow several" gets "Replaced · Undo".
- A small source label on each card: "Pool", "From Pearl · Model A", or "World of Aesthetics". It never shows a family, flat or price.
- **Filters:** a room chip row plus a category toggle row. "For your rooms" ranking puts items for this flat's spaces and its chosen patterns' style first (interpreted).
- **Dedupe by sha256:** the same image appears once, even if it exists in several towers.
- **Coverage report (Studio, Owner):** "Nothing wasted" counts per tower and model: total assets, used by a flat, and shown in Inspirational. Read-only.
- **Housekeeping carried in from PRE3/SUPA2:**
  - Fixture/test uploads (env `local`) are hidden from the Owner's "Where files landed" trial list (a "Show test files" toggle stays available).
  - Each fixture's `--drop` deletes its own Supabase files.
  - Fixtures created from now on don't upload real-size images to Supabase.

## Functional requirements
- REQ-1897 [always] Inspirational shall show pool pictures and "From other homes" items as CARD1 cards grouped by product category.
- REQ-1898 [always] Inspirational shall exclude items already resolved for this flat.
- REQ-1899 [always] World of Aesthetics shall show its existing boards and pictures as CARD1 cards.
- REQ-1900 [always] Each card shall show a small source label: "Pool", "From <tower> · <model>" or "World of Aesthetics".
- REQ-1901 [always] Cards, labels, details and TV shall never show a family, flat code or price.
- REQ-1902 [event] When the user hearts an Inspirational or WoA item, the system shall open the heart sheet with the current room on and a product-category picker prefilled when known.
- REQ-1903 [unwanted] If no category is known for a product-like item, then the sheet shall require a category before "Save" is enabled.
- REQ-1904 [optional] Where the item is a board or vibe, the sheet shall offer "Use as room look" and "Whole home".
- REQ-1905 [event] When the user saves, the system shall store the selection with room, category (or look) and source.
- REQ-1906 [unwanted] If the category isn't "allow several" and already has a pick, then the system shall replace it with "Replaced · Undo".
- REQ-1907 [event] When the user taps "Undo" within 10 s, the system shall restore the exact previous selection.
- REQ-1908 [always] A pick made here shall count in Specific progress for that room and category.
- REQ-1909 [always] A pick made here shall appear in Choose items and Summary "Your picks" with its source label.
- REQ-1910 [optional] Where room or category filters are on, the system shall show only matching cards with a count.
- REQ-1911 [always] The default order shall put items for this flat's spaces and its chosen patterns' style first (interpreted).
- REQ-1912 [always] The system shall show an image only once when copies share a sha256.
- REQ-1913 [always] Rows shall load lazily (first 12, then scroll / "Show all (n)").
- REQ-1914 [event] When the tab, room filter or open card changes, the paired TV shall mirror it within 2 s.
- REQ-1915 [event] When the Owner opens Studio → Veena Vatika → Coverage, the system shall show per tower and model: total assets, used by flats, shown in Inspirational.
- REQ-1916 [always] Only the Owner shall see Coverage; other roles get 403.
- REQ-1917 [always] Earlier pool or WoA hearts shall stay visible with their rooms (or "Whole home") without being rewritten.
- REQ-1918 [always] The Owner's trial list shall hide env `local` test uploads unless "Show test files" is on.
- REQ-1919 [event] When a fixture is dropped, the system shall delete that fixture's Supabase files and records only.
- REQ-1920 [always] Each heart or replace here shall write an audit entry (who, family, item, room, time).

## Quality
Q-1850 Tag: Inspo.Speed  Scale: ms from tab tap to first row visible with 500 pool + 300 other-home items  Meter: browser timing, 5 trials  Must: ≤ 1500  Plan: ≤ 600
Q-1851 Tag: Inspo.Relevance  Scale: share of first 12 cards that match one of this flat's spaces  Meter: API check on fixture A  Must: ≥ 70%  Plan: ≥ 90% (estimate)
Q-1852 Tag: Inspo.Dupes  Scale: duplicate images (same sha256) visible in one tab  Meter: API check  Must: 0  Plan: 0
Q-1853 Tag: Inspo.Exposure  Scale: family names, flat codes or prices visible on cards/TV  Meter: API + DOM scan  Must: 0  Plan: 0
Q-1854 Tag: Inspo.Look  Scale: stretched/blurry images in cards or viewer at 1440 px and TV  Meter: screenshots, 10 items  Must: 0  Plan: 0
Q-1855 Tag: Selection.Loss  Scale: earlier pool/WoA hearts missing  Meter: before/after count on all real families  Must: 0  Plan: 0
Q-1856 Tag: Flow.Clarity  Scale: seconds for a first-time family to heart a pool sofa for Living room unaided  Meter: human  Must: ≤ 20  Plan: ≤ 8
Q-1857 Tag: Device.Fit  Scale: overlaps / targets < 44 px at 390, 1024, TV  Meter: screenshots  Must: 0  Plan: 0
