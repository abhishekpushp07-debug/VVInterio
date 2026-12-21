# NOTE1 — Notes per space + numbered Remarks (Phase 29, 25 pockets)

Phase version: phase-29 (note1). Plan: plan_vibe.md → 29. "Upload your dream" is its own phase, DRM1 (Phase 30, drm1/requirement.md). Builds on VB1 (done): room order and room pages come from the SEL1/VB1 room plan; VB1 book pages already exist.

Owner, production feedback, 20 Dec: "At the top of Summary… there is an option of Remarks… but we also need a section of Notes… notes will have all the spaces… In the living room, when we write a particular thing, it should also have a bullet… 1… after entering, the second number should come… Then there should be a save button for the living room. Then I can go to the next room… At the end… remarks… also numbered… The remarks section will be redesigned in a very beautiful way and a very organised way."

Builds on: the p7 Review Remarks (older flow, `ReviewChapter.jsx`), VvSummary, the SEL1 room plan (room order), BOOK2/SEL1 book, the GAL2 Ref errors.

## Goal
In the Summary, for every family, staff write numbered notes for each space, save each room, then finish with numbered remarks. It is calm, organised and beautiful, and it goes into the book.

## Decisions (CTO)
- **Notes per space:**
  - The Summary gets a "Notes" card with one collapsible section per room of this flat (SEL1 room order) plus Whole home.
  - Each section is a numbered list editor:
    - Enter adds the next number (1, 2, 3 …), and Backspace on an empty line removes it.
    - Points can be dragged to reorder; long text wraps.
    - Pasting several lines makes several points.
  - Each room has its own "Save" button showing "Saved · <time>", a quiet "Unsaved changes" dot, and "Next room".
  - Notes are stored per family + unit + room in `sum_notes` (list of strings, updated_by, at), with an audit trail. Undo is available for 10 s after a save.
  - Leaving with unsaved changes asks "Save Living room notes?".
- **Remarks:**
  - A "Remarks" card after the rooms, using the same numbered editor and one Save.
  - An older family's existing p7 Remarks text appears as point 1 on first open. The old field is never deleted or overwritten (the new list is stored separately).
- **Design:**
  - A quiet paper look: large readable numbers, soft dividers, a small room icon per section, and counts ("3 notes").
  - Light and dark modes both have contrast ≥ 4.5:1.
  - Layouts for 1280, 1024 and 390.
  - On the TV the notes are not shown (staff-facing). Interpreted: they are internal working notes until printed in the book.
- **Book / PDF:**
  - A numbered "Notes" block on each room's page; if it doesn't fit, a following "Notes · <Room>" page.
  - A final "Remarks" page with numbered remarks.
  - Both appear in Book options, on by default. Draft and Confirm work as before, and earlier versions are never changed.
- **Roles:** meeting staff edit. Estimator is view-only.
- **Fresh start:** notes and remarks belong to group (a).
- **No prices.**


## The 25 pockets
1. Audit: where Remarks live today (p7 Review, VvSummary, older-family fields), with counts of families that have remarks. Snapshot of remarks fields + version SHAs.
2. `sum_notes` model + API (GET/PUT per family+unit+room, Whole home, remarks list), audit trail, roles (Estimator read-only), OpenAPI.
3. Undo-after-save (10 s) API + concurrency (two staff editing: last save wins per room, with a "changed by X" notice).
4. Numbered list editor component: Enter → next number, Backspace on empty removes, wrap, keyboard focus.
5. Paste several lines → several points; trim bullets/numbers already present in pasted text.
6. Drag to reorder (mouse + touch) with keyboard alternative (Alt+↑/↓).
7. Notes card in Summary: one collapsible section per room (SEL1/VB1 room order) + Whole home; counts ("3 notes"); room icon.
8. Per-room Save, "Saved · <time>", "Unsaved changes" dot, Next room.
9. Leave guard: "Save <Room> notes?" on chapter change / end meeting / browser close.
10. Remarks card: same editor, one Save; placed after rooms.
11. Older families: existing p7 remark shown as point 1 on first open; old field never written.
12. Error handling: "Couldn't save — try again. Ref <code>", text kept locally (draft in session storage) and retried.
13. Design polish: paper look, large numbers, soft dividers; light + dark contrast ≥ 4.5:1.
14. Layouts 1280 / 1024 / 390; tablet keyboard behaviour.
15. TV: notes/remarks never shown (staff-only); TV stays on its current view.
16. Book: numbered Notes block on each room page (SEL1/VB1 room pages).
17. Book: overflow → "Notes · <Room>" continuation page.
18. Book: final numbered Remarks page.
19. Book options: Notes / Remarks toggles, on by default.
20. Draft PDF + Confirm include notes; earlier confirmed versions unchanged (SHA).
21. Older-family book (book1) path: notes/remarks included without changing anything else.
22. Fresh start group (a) includes sum_notes; restore covers it.
23. Speed: Summary first paint unchanged (≤ +50 ms); saves ≤ 300 ms.
24. Tests + snapshot diff (remarks fields, versions, books SHA) + no-price check.
25. Independent E2E (CTO-run tester).

## Functional requirements
- REQ-2376 [always] Summary shall show a Notes section for each room of the flat plus Whole home.
- REQ-2377 [event] When Enter is pressed in a notes list, the system shall start the next numbered point.
- REQ-2378 [event] When Backspace is pressed on an empty point, the system shall remove that point.
- REQ-2379 [event] When a room's Save is pressed, the system shall store that room's notes and show "Saved · <time>".
- REQ-2380 [state] While a room has unsaved changes, its header shall show an "Unsaved changes" mark.
- REQ-2381 [event] When staff leave the Summary with unsaved notes, the system shall ask "Save <Room> notes?".
- REQ-2382 [always] Summary shall show a Remarks section as a numbered list with its own Save.
- REQ-2383 [always] An older family's existing remarks text shall appear as point 1 and never be deleted.
- REQ-2384 [unwanted] If saving fails, then the system shall show "Couldn't save — try again. Ref <code>" and keep the typed text.
- REQ-2385 [always] The book shall include each room's numbered notes and a final numbered Remarks page.
- REQ-2386 [always] Earlier confirmed versions shall never change.

## Quality
Q-1991 Tag: Note.Taps  Scale: taps/keys (excluding typing) to add 3 numbered notes to Living room and save  Meter: browser script  Must: ≤ 6  Plan: 4
Q-1994 Tag: Note.Look  Scale: clipped text, contrast < 4.5:1, misaligned numbers at 1280/1024/390, light + dark  Meter: screenshots  Must: 0  Plan: 0
Q-1995 Tag: Book.Notes  Scale: notes/remarks missing from the PDF  Meter: PDF text check  Must: 0  Plan: 0
Q-1996 Tag: Note.Kept  Scale: older remarks lost; earlier versions changed  Meter: DB + SHA diff  Must: 0  Plan: 0
