# VV1 journeys

- id: JRN-1200
  steps: Owner opens Studio → Veena Vatika for the first time and taps "Create Veena Vatika".
  expected: The module (red accent) shows 6 tower cards: Aqua 0 of 48, Marine 0 of 144, Olive 0 of 144, Pearl 0 of 72, Aries 0 of 72, Orion 0 of 48.
- id: JRN-1201
  steps: Owner opens Aqua, taps "Add flat", types 101.
  expected: Flat 101 appears under Floor 1; the Aqua card shows 1 of 48.
- id: JRN-1202
  steps: Owner taps "Paste codes" in Aqua and pastes 102, 103, 101, 1203, X?, G01 (one per line).
  expected: Preview shows 4 new (102, 103, 1203 → Floor 12, G01 → Ground), 1 duplicate (101 "Already added"), 1 unreadable (X? → "Floor not set" option); confirming adds only the new ones; counter updates.
- id: JRN-1203
  steps: Owner pastes 48 more codes into Aqua when it already has 5.
  expected: "Aqua already has 48 of 48 — add anyway?" appears before passing the target; Cancel adds none past the target.
- id: JRN-1204
  steps: Owner pastes 144 codes into Marine.
  expected: All 144 listed grouped by floor within 5 s; the Marine page opens again within 1.5 s.
- id: JRN-1205
  steps: Owner searches "1203" in Aqua, edits its code to 1204, then tries to rename another flat to 1204.
  expected: Search finds it; first edit saves; second is refused "Already added".
- id: JRN-1206
  steps: Owner selects 10 flats in Marine and sets flat type L02.
  expected: All 10 show L02.
- id: JRN-1207
  steps: Owner tries to remove a flat that a family uses, then removes an unused one.
  expected: First is refused "Used by <family> — can't remove"; second is removed.
- id: JRN-1208
  steps: Owner undoes the Marine paste from Recent changes.
  expected: The 144 flats added by that paste are gone (unless used since); the counter returns.
- id: JRN-1209
  steps: Owner saves a walkthrough link on Olive and taps "Auto walk" and "Gallery".
  expected: Each opens the walkthrough in that mode; a bad link saves but shows "Couldn't open this link — check it".
- id: JRN-1210
  steps: Owner renames tower "Aries" to "Aries Tower" and back.
  expected: Name updates on the card, tower page and pickers.
- id: JRN-1211
  steps: Owner turns Focus project OFF then ON in Settings; opens Studio home and a new Present.
  expected: ON → Veena Vatika is first/selected; OFF → pickers behave as before.
- id: JRN-1212
  steps: Consultant and Front desk open the module; Estimator looks for it.
  expected: Consultant/Front desk see everything read-only (no add/edit/remove); Estimator has no module.
- id: JRN-1213
  steps: Check Studio home, Present and Families screens, and the guard after tests.
  expected: No red outside the module; no existing project, flat, family, selection, board or PDF changed.
