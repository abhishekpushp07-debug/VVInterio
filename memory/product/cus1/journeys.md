# CUS1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-660
  steps: Open "Flat plans" → "+ Add flat plan" "3 BHK Type 1" → tap Living + Dining, Kitchen, Master bedroom, Bedroom, Bedroom, Pooja → sizes → Save; duplicate it as "3 BHK Type 2" and change one size.
  expected: Both plans listed with BHK and room count.
- id: JRN-661
  steps: Tower T1 → "+ Add flat" 703 → "Use a flat plan" → 3 BHK Type 1 → Save.
  expected: Rooms and sizes filled (editable); floor 7; list shows "703 · 3 BHK Type 1"; ≤6 taps.
- id: JRN-662
  steps: Add flat 704 by typing rooms, tick "Save as a flat plan" "3 BHK Corner".
  expected: New plan "3 BHK Corner" appears in Flat plans.
- id: JRN-663
  steps: Edit plan 3 BHK Type 1 (bedroom size); open flat 703.
  expected: Message "Flats already made from this plan keep their sizes"; 703 unchanged.
- id: JRN-664
  steps: Open Societies.
  expected: "Beautiful personal homes" listed; no Delete or Rename on it.
- id: JRN-665
  steps: New family "Sharma", mobile → Their home: Society.
  expected: Tower and Flat hidden until a society is chosen; nothing pre-selected.
- id: JRN-666
  steps: Choose society Vinayak → Tower T1 → flat list → search 303 → pick → Save.
  expected: Family linked to Vinayak · T1 · 303; ≤10 taps total.
- id: JRN-667
  steps: New family "Rao" → Society "Not applicable" → "+ Add their home" "Rao Villa" with 4 rooms + sizes → Save.
  expected: Flat created in "Beautiful personal homes" with no tower; family linked.
- id: JRN-668
  steps: New family → society → tower with no flat 909 → "+ Add flat here" 909 → Save.
  expected: Flat 909 created in that tower and linked.
- id: JRN-669
  steps: New family saved with no home.
  expected: Saved; profile shows "No home yet — add it any time"; Present opens a guest meeting with "Add their home to see what fits".
- id: JRN-670
  steps: Family with two homes → mark the second as main.
  expected: Header and Present use the main home.
- id: JRN-671
  steps: Open the profile of a family with a meeting history.
  expected: One page: header with name, phone, home, status, "Present"; sections Overview · Home & rooms · Designs & choices · Measurement · Documents · Payments · Agreement · Timeline; chosen design, loved designs, hearted pictures and Summary / Selection PDFs downloadable.
- id: JRN-672
  steps: Profile → "Present".
  expected: SIM2 meeting opens for that family on its main home.
- id: JRN-673
  steps: Check Present on Home Start meeting, flat screen, tower flat list, families list row, profile.
  expected: All 5 present and working.
- id: JRN-674
  steps: Profile → Timeline → add note "Wants Luxe kitchen".
  expected: Note shows with name and time.
- id: JRN-675
  steps: Measurement → "+ Add measurement" → Bedroom 2 measured 10′2″ × 11′0″ (plan 10′6″ × 11′0″), photo → Save → "Use these sizes".
  expected: History shows the visit with difference −4″; family's Bedroom 2 now 10′2″; master flat unchanged; next meeting uses 10′2″.
- id: JRN-676
  steps: Owner on a measurement → "Also update the flat".
  expected: SIM1 question "Change only 303, or all N flats?" appears and does what is chosen.
- id: JRN-677
  steps: Documents → upload a PDF (Plans), a JPG (Photos), a 30 MB file, a .exe.
  expected: First two stored and listed with category; 30 MB refused "Too large (max 25 MB)"; .exe refused "This file type isn't supported".
- id: JRN-678
  steps: Rename, re-categorise, delete (Undo) a document.
  expected: Each works; Undo restores.
- id: JRN-679
  steps: Signed-out and as Front desk / Estimator without access, request a document URL; check public site, share links and TV.
  expected: Refused (401 / 403); documents never appear publicly. 
- id: JRN-680
  steps: As Estimator and Front desk open a profile.
  expected: Payments and Agreement sections not shown; Owner / Sales Manager / Consultant see "Coming in the next step".
- id: JRN-681
  steps: Open 5 existing families (incl. old free-typed flat links) in list and profile.
  expected: All data shown unchanged; old links work.
- id: JRN-682
  steps: Do JRN-666, 671, 677 at 390 px and 1024 px.
  expected: Usable; no overflow; touch targets ≥44 px; no green chrome.
- id: JRN-683
  steps: Before/after diff; AI log; re-run SIM1, SIM2, PRES checks.
  expected: No change to existing data / chosen designs / frozen PDFs; 0 paid AI; FM2b off; checks pass.
