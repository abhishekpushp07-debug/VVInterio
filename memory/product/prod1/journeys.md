# PROD1 journeys

- id: JRN-1300
  steps: On a model's Living room, tap "Add product categories"; keep Sofa, TV cabinet, False ceiling on, add "Trophy cabinet" via Add another.
  expected: 4 categories listed with "0 / 100"; rename/reorder persist after reload.
- id: JRN-1301
  steps: Upload 12 sofa images into Sofa, including one twice.
  expected: 11 cards, "Already in Sofa" for the duplicate; count "11 / 100"; checklist no longer lists Living room · Sofa.
- id: JRN-1302
  steps: Fill Sofa to 100 and upload 3 more.
  expected: "Sofa already has 100 products"; nothing past 100.
- id: JRN-1303
  steps: Tap ⓘ on a sofa; set name, 210 × 90 × 85 cm, material Fabric, finish Matte, notes.
  expected: Sheet shows all with 6′10¾″ × 2′11½″ × 2′9½″; saved after reload.
- id: JRN-1304
  steps: Select 5 sofas, bulk set material "Leather".
  expected: All 5 show Leather; Undo restores each previous value.
- id: JRN-1305
  steps: Look at TV cabinet with none marked; mark the 4th "In walkthrough"; mark another.
  expected: First card "First product"; then only the 4th; then only the new one.
- id: JRN-1306
  steps: Turn on "Allow several" for Wardrobe in Master bedroom.
  expected: Saved; shown on the category header.
- id: JRN-1307
  steps: Tap Confirm while TV cabinet has 7 products.
  expected: Refused "Living room · TV cabinet: 7 of min 10".
- id: JRN-1308
  steps: Remove category False ceiling that has 12 products.
  expected: "Remove False ceiling and its 12 products?"; after yes it's gone and its products archived; Undo brings both back.
- id: JRN-1309
  steps: Add 5 shared "Living room · Sofa" products on the tower.
  expected: Models show them in Sofa labelled "From tower", counting toward 100.
- id: JRN-1310
  steps: Hide 2 sofas from flats 103 and 104; read packs of 103 and 102.
  expected: 103 excludes them; 102 includes them; categories carry default, allow-several and source.
- id: JRN-1311
  steps: Open a space with 5 categories × 100 products.
  expected: First row visible within 2 s; scrolling loads more smoothly.
- id: JRN-1312
  steps: Consultant opens the model; check guard after tests.
  expected: View-only; patterns, Specific items, boards, families, selections and PDFs unchanged.
