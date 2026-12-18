# CARD1 — Universal card + Heart = select (Phase 7)

Phase version: phase-7 (card1). Plan: /app/memory/product/plan_present2.md → "Phase 7 — CARD1". Builds on PRE1 (InDesign shell with Designs · Inspiration · Home Vibe · Room by Room · Colours), PAT1/PROD1 data, MOD1 resolver, BOOK1 hearts. Product rules: overview.md.

## Goal
Every item in InDesign looks and works the same: an image card with **ⓘ View details** and **♥ Heart**. A heart means "selected for this flat", tagged with what and where (one room, several rooms, or the whole home). It is easy, quick, and nothing a family loved before is lost.

## Decisions (CTO)
- The card shows only the image, plus a small "Default" or "♥ Living room" chip when one applies. There is no text block on the card.
- Tapping the image opens it large (full-screen viewer, swipe/arrow keys to the next item, Esc closes).
- Heart sheet: the current room is ON, with "Also use in…" toggles for the flat's other spaces. Designs, boards, home vibes and colours also get a "Whole home" toggle.
- Rules are kept in the selection model now, for Phase 8:
  - Patterns: one per space. Hearting another replaces it, with Undo.
  - Products: one per category per space, unless the category is marked "allow several".
- Old hearts are read as selections. They are never deleted or rewritten destructively, and the book and share keep working unchanged.
- Staff "Move to…" is renamed "Re-file (staff)".

## Functional requirements
- REQ-1848 [always] The system shall show every item in InDesign Designs, Inspiration, Home Vibe, Room by Room and Colours as an image-only card with "ⓘ" and "♥" buttons.
- REQ-1849 [event] When the user taps a card image, the system shall open it large in a full-screen viewer.
- REQ-1850 [event] When the user swipes or presses ←/→ in the viewer, the system shall show the previous/next item of the same list.
- REQ-1851 [event] When the user taps "ⓘ", the system shall open "View details" with name, room, size W×D×H (ft-in and m), material/finish, notes and source, showing only the fields that exist.
- REQ-1852 [unwanted] If an item has no details, then "View details" shall show "No details yet".
- REQ-1853 [event] When the user taps "♥", the system shall open the heart sheet with the current room toggled ON.
- REQ-1854 [always] The heart sheet shall list "Also use in…" toggles for each space of this flat (resolved flat → model → tower → project).
- REQ-1855 [optional] Where the item is a design, board, home vibe or colour, the heart sheet shall show a "Whole home" toggle.
- REQ-1856 [event] When the user taps "Save" in the heart sheet, the system shall save one selection per chosen room tagged with item, kind, room (or whole home), flat, family and time.
- REQ-1857 [unwanted] If the save fails, then the system shall keep the sheet open with "Couldn't save — try again" and change nothing.
- REQ-1858 [state] While an item is selected, its card shall show a filled ♥ and a chip naming the room(s) ("Living room", "+2", or "Whole home").
- REQ-1859 [event] When the user hearts a second pattern for the same space, the system shall replace the first with a toast "Replaced · Undo".
- REQ-1860 [event] When the user hearts a second product in a category that isn't "allow several", the system shall replace the first with "Replaced · Undo".
- REQ-1861 [optional] Where a product category is set to "allow several", the system shall keep every hearted product in it.
- REQ-1862 [event] When the user taps "Undo" within 10 s, the system shall restore the exact previous selection.
- REQ-1863 [event] When the user un-hearts a card, the system shall remove only that item's selections.
- REQ-1864 [state] While a space has no selection, the system shall show its "In walkthrough" item with a "Default" chip.
- REQ-1865 [always] The system shall show each family's earlier hearts as selections with their saved rooms (or "Whole home" when none) without deleting the originals.
- REQ-1866 [always] The book, share link and Summary shall show the same loved items as before this phase.
- REQ-1867 [event] When a selection changes, the paired TV shall show the updated ♥ state within 2 s.
- REQ-1868 [always] Staff-only "Move to…" shall read "Re-file (staff)" and stay hidden on TV and share.
- REQ-1869 [always] The system shall never show a price on cards, details, sheets or the TV.
- REQ-1870 [always] The system shall keep selections of one family invisible to every other family.

## Quality
Q-1835 Tag: Card.Speed  Scale: ms from tap ♥ to sheet open  Meter: browser timing, 10 trials  Must: ≤ 300  Plan: ≤ 120
Q-1836 Tag: Card.Speed  Scale: ms from Save to filled ♥ on card  Meter: browser timing, 10 trials  Must: ≤ 600  Plan: ≤ 250
Q-1837 Tag: Viewer.Look  Scale: images shown stretched, cropped wrongly or below source resolution in the large view  Meter: screenshots at 1440 and 390 px, 10 items  Must: 0  Plan: 0
Q-1838 Tag: Selection.Loss  Scale: earlier hearts missing after this phase  Meter: before/after count on every existing family  Must: 0  Plan: 0
Q-1839 Tag: Selection.Exposure  Scale: another family's selections visible  Meter: API + UI check with 2 families  Must: 0  Plan: 0
Q-1840 Tag: Card.Clarity  Scale: seconds for a first-time family member to heart an item for 2 rooms unaided  Meter: human  Must: ≤ 20  Plan: ≤ 8
Q-1841 Tag: Card.Device  Scale: overlaps / touch targets under 44 px at 390 px and on TV  Meter: browser screenshots  Must: 0  Plan: 0
Q-1842 Tag: Grid.Speed  Scale: ms to render a 60-card sub-tab  Meter: browser timing, 3 trials  Must: ≤ 1200  Plan: ≤ 500
