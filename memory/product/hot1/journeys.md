# HOT1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-524
  steps: Owner creates a new project → tower → a new flat type (living, kitchen, master bedroom, bedroom 2, bath, balcony, pooja) → a flat; adds a new family "Suman Uncle" with that flat; starts the meeting → InDesign.
  expected: Within 60 s of creating the flat type (or at once when the meeting opens) Minimal, Modern and Luxe designs show with "Choose this style" enabled; the pooja room shows "Designed with you".
- id: JRN-525
  steps: Choose Minimal 06 for Suman Uncle → Customise → Review → Selection PDF.
  expected: Each step works as for Green Meadows C-1102; the PDF downloads.
- id: JRN-526
  steps: Run the readiness script across all 2,762 flats in preview.
  expected: 0 flats whose meeting shows no choosable design; every flat type has looks.
- id: JRN-527
  steps: Restart the backend twice at the same time (simulating 2 production servers booting).
  expected: No duplicate looks; counts identical after both boots.
- id: JRN-528
  steps: Compare existing active looks, families' chosen designs and frozen PDF hashes before and after.
  expected: No change.
- id: JRN-529
  steps: A family "In meeting" with an open meeting → staff change status to "New" in Families → reload Families and the family page.
  expected: Status shows "New"; the open meeting is ended; it stays "New" after reload.
- id: JRN-530
  steps: In a meeting press "End meeting"; then change status to Selected and reload.
  expected: Meeting ends, staff return to the family page; status stays as chosen.
- id: JRN-531
  steps: For a design that truly cannot be prepared (e.g. its recipe removed), open the meeting and the paired TV.
  expected: The design is hidden from the meeting and TV; staff see "1 design is being prepared for this flat type"; the readiness screen names the reason.
- id: JRN-532
  steps: Check the AI log diff.
  expected: 0 paid AI calls.
