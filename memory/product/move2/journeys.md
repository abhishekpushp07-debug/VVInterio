# MOVE2 journeys

superseded: [] — existing MB/vibe Move to and Report journeys are unchanged.

- id: JRN-1140
  steps: Owner opens a library picture used on room boards, a design and a Specific place; taps "Where is this used".
  expected: Every use is listed by type with names (boards, vibe boards, designs, Specific places with flat counts, hearts count, books) within 2 s.
- id: JRN-1141
  steps: Designer opens a Specific picture in the Present Inspiration viewer, taps "Move to…", changes room Living → Dining.
  expected: Where-used shows first; after confirming, the picture shows under Dining in that flat's Specific tab; "Recently changed" has the entry with Undo.
- id: JRN-1142
  steps: Consultant opens the same viewer and an Unused picture card.
  expected: No "Move to…"; "Report" is there; reporting "Wrong room" with a note records it; cancelling records nothing.
- id: JRN-1143
  steps: Designer moves a tower-level Specific item down to 2 chosen flats.
  expected: The confirm shows "Seen in 12 flats now → 2 flats after" and lists flats that lose it; afterwards only those 2 flats show it (provenance "Made for this flat").
- id: JRN-1144
  steps: Designer moves a flat-level item up to its project.
  expected: All flats of the project show it with project provenance, except flats where it was hidden before.
- id: JRN-1145
  steps: Designer selects 5 items in a tower's Specific panel and re-categorises them to Wardrobe / Master bedroom.
  expected: All 5 change in one action; one "Recently changed" entry; Undo restores each item's previous category and room exactly.
- id: JRN-1146
  steps: Designer bulk-hides 3 items from 2 flats, then bulk-restores them.
  expected: Hidden in those flats only; restore brings them back; other flats unaffected.
- id: JRN-1147
  steps: Move an item, edit it again, then tap Undo on the first move.
  expected: "This was changed again since — undo the later change first"; nothing changes.
- id: JRN-1148
  steps: Owner opens Studio → Tidy.
  expected: Tabs Reports / Unused / Duplicates with counts; the report from JRN-1142 is listed with Fix and Dismiss; Fix opens Move to…; Dismiss removes it from the open list.
- id: JRN-1149
  steps: Owner opens Duplicates, picks a group with one unused copy and one used copy.
  expected: Each copy shows its where-used; Archive works on the unused copy; on the used copy Archive is disabled with "Used in N places".
- id: JRN-1150
  steps: Front desk and Estimator sign in.
  expected: No Studio → Tidy, no Move to…, no bulk select; Report available; no prices anywhere.
- id: JRN-1151
  steps: Check guard after the phase's tests.
  expected: No unintended change to placements, designs, choices, selection PDFs, BOOK1 book, vibe checks; MB and vibe Move to / Report still work.
