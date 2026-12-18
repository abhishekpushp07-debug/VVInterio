# MOD1 journeys

- id: JRN-1220
  steps: Owner opens a tower with flats 101–112, taps "Create model flat", picks 101.
  expected: "Model 101" (Draft) opens; flat 101 shows Model 101 in its dropdown.
- id: JRN-1221
  steps: On the model, tap "Add spaces", keep the 8 suggested toggles on, add "Pooja" as another.
  expected: 9 spaces listed in order; rename "Balconies" to "Balcony", drag Study above Kitchen, remove Pooja — all saved after reload.
- id: JRN-1222
  steps: Enter Living room size 18 × 12 ft, switch to metres.
  expected: Shown as 18′ × 12′ and 5.49 × 3.66 m.
- id: JRN-1223
  steps: Save a walkthrough link with default Auto walk, a gallery link, a 2D plan image and a 3D plan PDF.
  expected: All saved; Auto walk and Gallery buttons open those modes; plan thumbnails show; checklist shows nothing missing.
- id: JRN-1224
  steps: Create a second model from 108 with no spaces and tap Confirm; then add a space and Confirm.
  expected: First "Add at least one space first"; then Confirmed.
- id: JRN-1225
  steps: On the tower page, flat 102's Model dropdown.
  expected: Options: No model, Model 101, Model 108.
- id: JRN-1226
  steps: Select flats 102–106 and apply Model 101; select 109–112 and apply Model 108.
  expected: All rows update; Model 101 shows "Used by 6 flats" (incl. 101), Model 108 "Used by 5 flats".
- id: JRN-1227
  steps: Open flat 104's resolved pack (API or flat view).
  expected: Spaces, sizes, walkthrough, gallery and plans are Model 101's; no files or items were created for 104.
- id: JRN-1228
  steps: Rename Model 101's "Study" to "Study / Office" and change its walkthrough link.
  expected: Flat 104 shows the new space name and link immediately.
- id: JRN-1229
  steps: Give flat 105 its own walkthrough link.
  expected: 105 uses its own link; 104 still uses the model's.
- id: JRN-1230
  steps: Try to delete Model 108; archive it instead.
  expected: "Used by 5 flats — remove it from them first"; after Archive, 108 is gone from dropdowns but flats 109–112 still show Model 108.
- id: JRN-1231
  steps: Undo the bulk apply of Model 101 from Recent changes.
  expected: Flats 102–106 return to No model.
- id: JRN-1232
  steps: Consultant opens the tower and model.
  expected: Dropdowns and model page are view-only.
- id: JRN-1233
  steps: Apply a model to 144 flats in a large tower; check guard.
  expected: Done within 3 s; no existing project, flat, family, selection, tour link, board or PDF changed.
