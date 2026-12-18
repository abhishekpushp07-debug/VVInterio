# PRE3 — Inspiration chapter rebuilt: Pattern → Specific (Phase 8)

Phase version: phase-8 (pre3). Plan: /app/memory/product/plan_present2.md → "Phase 8 — PRE3". Builds on CARD1 (universal card, heart sheet, selection rules, `card1_selections`), PAT1 patterns, PROD1 categories/products, MOD1 resolver, PRE1 chapter order. Product rules: overview.md.

## Goal
In the **Inspiration** chapter the family does two clear steps for this flat: 1) choose the overall look (**Pattern**) of each space, then 2) choose a product in each **product category** of that space (**Specific**). Everything uses the CARD1 card and heart, and it is fast with up to 100 products per category.

## Decisions (CTO)
- The toggle bar at the top of the Inspiration chapter reads: **Pattern · Specific · Inspirational · World of Aesthetics**.
  - Inspirational and World of Aesthetics show their existing content unchanged in this phase; Phase 9 makes them selectable.
- Space chips come from this flat's resolved pack (flat → model → tower → project), in the model's order.
- A flat with no model or no VV content falls back to the existing Inspiration content, behind a calm hint. Nothing breaks for older projects.
- Hearting uses CARD1 rules:
  - one pattern per space, with "Replaced · Undo";
  - one product per category per space, unless "allow several".
- "Auto-advance to next space" is a toggle, ON by default (interpreted).
- Rows load lazily: first 12 cards per category, the rest on scroll or "Show all".
- Housekeeping from CARD1 E2E, included in this phase:
  - archived items are no longer offered as cards;
  - an existing heart on an archived item stays in the data and shows the chip "No longer available";
  - the fixture includes one item with no details;
  - duplicate test ids are fixed.

## Functional requirements
- REQ-1871 [always] The Inspiration chapter shall show a toggle bar "Pattern · Specific · Inspirational · World of Aesthetics" with Pattern selected first.
- REQ-1872 [always] Pattern shall show this flat's spaces as chips in the model's order.
- REQ-1873 [event] When the user taps a space chip in Pattern, the system shall show that space's 3–10 pattern cards.
- REQ-1874 [event] When the user hearts a pattern, the system shall save it as that space's pattern with the chip "♥ <space>".
- REQ-1875 [unwanted] If the space already has a pattern, then the system shall replace it with "Replaced · Undo".
- REQ-1876 [optional] Where "Auto-advance" is ON, the system shall move to the next space without a pattern 600 ms after a heart.
- REQ-1877 [always] Each space chip shall show "✓" when it has a hearted pattern and "Default" when it uses the In-walkthrough pattern.
- REQ-1878 [always] Specific shall show the same space chips with progress "<chosen>/<categories>" per space.
- REQ-1879 [always] Specific shall show the space's chosen (or default) pattern as a small card at the top.
- REQ-1880 [always] Specific shall show each product category of the space as a row of compact cards.
- REQ-1881 [event] When the user taps a category's minimise or maximise control, the system shall collapse or expand only that row.
- REQ-1882 [event] When the user hearts a product, the system shall save it for that space and category with the chip "♥ <space>".
- REQ-1883 [unwanted] If the category is not "allow several" and already has a product, then the system shall replace it with "Replaced · Undo".
- REQ-1884 [optional] Where the user turns on "Also use in…" for other spaces, the system shall save the product for those spaces too.
- REQ-1885 [optional] Where "Hearted only" is ON, the system shall show only hearted cards in each row.
- REQ-1886 [always] Each row shall load its first 12 cards at once and the rest on scroll or "Show all (<n>)".
- REQ-1887 [always] The system shall show only items resolved for this flat (its own, its model's, its tower's, its project's).
- REQ-1888 [state] While a space or category has no item, the system shall show "Nothing here yet" with a staff-only hint "Add in Studio → Veena Vatika".
- REQ-1889 [unwanted] If the flat has no model or VV content, then the system shall show the existing Inspiration content with "Patterns for this home are coming soon".
- REQ-1890 [event] When Pattern/Specific, a space or a card changes, the paired TV shall mirror it within 2 s.
- REQ-1891 [always] Every heart made here shall appear in Choose items and Summary for that flat.
- REQ-1892 [always] Inspirational and World of Aesthetics shall show their existing content unchanged in this phase.
- REQ-1893 [always] The system shall never show a price in this chapter, its details or the TV.
- REQ-1894 [always] The system shall not offer archived items as cards.
- REQ-1895 [unwanted] If an earlier heart points at an archived item, then the system shall keep it with the chip "No longer available".
- REQ-1896 [always] Only the family's own staff session and its TV shall read or change its selections.

## Quality
Q-1843 Tag: Specific.Speed  Scale: ms from space chip tap to first row of cards visible (space with 5 categories × 100 products)  Meter: browser timing, 5 trials  Must: ≤ 1200  Plan: ≤ 500
Q-1844 Tag: Specific.Scroll  Scale: dropped frames feel / long tasks > 200 ms while scrolling 100-card row  Meter: browser performance trace  Must: ≤ 2 long tasks  Plan: 0
Q-1845 Tag: Pattern.Look  Scale: pattern images stretched, cropped wrongly or blurry at 1440 px and TV  Meter: screenshots of 10 cards + viewer  Must: 0  Plan: 0
Q-1846 Tag: Flow.Clarity  Scale: minutes for a first-time family to pick patterns for 8 spaces unaided  Meter: human  Must: ≤ 6  Plan: ≤ 3
Q-1847 Tag: Selection.Loss  Scale: hearts missing in Choose items/Summary after a meeting  Meter: API compare, 20 hearts  Must: 0  Plan: 0
Q-1848 Tag: Selection.Exposure  Scale: items of another flat/tower/model shown, or another family's hearts visible  Meter: API + UI with 2 flats on different models  Must: 0  Plan: 0
Q-1849 Tag: Device.Fit  Scale: overlaps / targets < 44 px at 390 px, tablet 1024 px and TV  Meter: browser screenshots  Must: 0  Plan: 0
