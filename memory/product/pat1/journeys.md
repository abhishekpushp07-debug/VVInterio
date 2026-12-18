# PAT1 journeys

- id: JRN-1240
  steps: Owner opens a model with 8 spaces; Living room shows "0 / 10"; uploads 4 images.
  expected: 4 pattern cards with thumbnails; count "4 / 10"; the checklist no longer lists Living room.
- id: JRN-1241
  steps: Upload 8 more to Living room.
  expected: 6 added; "Living room already has 10 patterns" for the other 2; count "10 / 10".
- id: JRN-1242
  steps: Upload a HEIC and a .txt to Kitchen.
  expected: "Save it as JPG" and "Not a picture"; nothing added.
- id: JRN-1243
  steps: Tap ⓘ on a Living pattern, set title "L-shaped sofa, TV in front, trophy wall" and a note.
  expected: Details sheet shows picture, title, notes, Living room and its size; saved after reload.
- id: JRN-1244
  steps: Look at Kitchen with 3 patterns and none marked; then mark the third "In walkthrough"; then mark the first.
  expected: First shows "First pattern"; after marking, only the third is "In walkthrough"; then only the first.
- id: JRN-1245
  steps: Reorder Kitchen patterns, replace one image, archive one, then restore it.
  expected: Order saved; replaced card keeps title and default mark; archive and restore work.
- id: JRN-1246
  steps: Tap Confirm while Study has 1 pattern.
  expected: Refused with "Study: 1 of min 3 patterns".
- id: JRN-1247
  steps: Fill every space to 3+, Confirm; then archive a Dining pattern leaving 2.
  expected: Confirmed; afterwards checklist shows "Needs attention · Dining: 2 of min 3 patterns" and the model stays Confirmed.
- id: JRN-1248
  steps: Add 2 shared patterns for "Living room" on the tower.
  expected: Each model of the tower shows them on its Living room with "From tower"; Living count includes them (max 10 still enforced).
- id: JRN-1249
  steps: Hide one Living pattern from flats 103 and 104; read their packs and flat 102's.
  expected: 103/104 packs exclude it; 102 includes it; restore brings it back.
- id: JRN-1250
  steps: Read a flat's pack.
  expected: Each space lists patterns in order, default marked, with source (model / tower / project), within 300 ms.
- id: JRN-1251
  steps: Undo a bulk upload from Recent changes.
  expected: That upload's patterns are gone; counts return.
- id: JRN-1252
  steps: Consultant opens the model; check guard after tests.
  expected: View-only; no existing Specific item, board, family, selection or PDF changed.
