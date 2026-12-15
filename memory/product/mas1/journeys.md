# MAS1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-582
  steps: Owner opens Masters → Flat types (library), searches "3BHK", opens OWNER-3BHK.
  expected: Library lists all flat types (141+) independent of projects; OWNER-3BHK shows rooms, plan, "first used in VV Proof…" and "Used by N flats in M projects".
- id: JRN-583
  steps: Create a new flat type "Compact 2BHK A" in the library (rooms with sizes, 2D plan).
  expected: Saved in the library without choosing any project.
- id: JRN-584
  steps: In a different project's tower, add flats 501–504 choosing "OWNER-3BHK" from the master, flat 503 as mirror.
  expected: Done in ≤5 taps; the 4 flats appear; OWNER-3BHK now shows used in 2 projects.
- id: JRN-585
  steps: Start a meeting for a new family on flat 502 of the second project.
  expected: Looks ready (Choose this style enabled), Fits my rooms options, the OWNER-3BHK films and the 2D plan all show — same as P-101.
- id: JRN-586
  steps: Edit a room size of OWNER-3BHK.
  expected: Warning "This changes N flats in M projects"; saved as a new plan revision; chosen designs and frozen PDFs unchanged.
- id: JRN-587
  steps: "Duplicate as new type" on OWNER-3BHK named "OWNER-3BHK B".
  expected: Copy with rooms and plan under the new name; original untouched.
- id: JRN-588
  steps: As Owner, visit Projects, Towers, Floors, Flats, Flat types, Families, Films, Library items, Pictures, Mood boards / posters, People.
  expected: Each shows Add, Edit and Delete; roles without permission don't see the actions.
- id: JRN-589
  steps: Delete an unused film, then Undo; delete an unused library item, then restore from "Recently deleted".
  expected: Both come back exactly as before.
- id: JRN-590
  steps: Try to delete OWNER-3BHK (used by flats), a flat with a family, a film linked to flats, and an item in a confirmed Selection.
  expected: Each refused with where it is used.
- id: JRN-591
  steps: Before/after diff of existing flat types, flats, families, chosen designs, active looks, frozen PDFs; AI log; re-run HOT1 / FIT1 / PRES1–4 checks.
  expected: No change beyond new usage fields; 0 paid AI calls; earlier checks pass.
