# CUR1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-489
  steps: Studio opens the curation queue after the review.
  expected: 0 pictures left as "Candidate"; every reviewed picture shows "Pre-approved" or "Rejected" with a reviewer ("CTO review — local models" / "CTO review — visual") and a reason.
- id: JRN-490
  steps: Open a random 150 newly Pre-approved pictures on contact sheets.
  expected: ≤3% are wrong-room, dated / ornate-traditional, house exterior or near-repeats.
- id: JRN-491
  steps: Open the coverage dashboard.
  expected: Shown pictures ≥1,400; pooja, utility, balcony, ceiling, TV wall, foyer ≥20 each; Kerala, Rajasthani, Chettinad, Indian traditional, Indo-boho ≥12 each (or the dashboard names the gap and why the free libraries ran out). (interpreted)
- id: JRN-492
  steps: Query shown pictures for licence + credit.
  expected: 0 shown pictures missing licence or credit; Unsplash pictures are links (no stored bytes), Pixabay ones are stored copies.
- id: JRN-493
  steps: Compare Live designs, heroes and frozen Selection PDFs before and after.
  expected: 72 designs still Live; no hero changed unless it broke the uniqueness rule; frozen PDFs byte-identical.
- id: JRN-494
  steps: Check the AI log diff for the phase.
  expected: 0 paid AI calls.
- id: JRN-495
  steps: Import the new pictures pack into an empty scratch DB twice.
  expected: Counts match preview; second import adds nothing and changes nothing.
- id: JRN-496
  steps: Open InDesign Present for Green Meadows C-1102 and /designs/minimal-06.
  expected: Pages load as before with pictures; no "Pictures coming" where pictures existed before.
