# PRES1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-507
  steps: Consultant opens the homepage, presses "Start meeting", leaves "Bring the flat from our records" off, picks "Home", presses Start.
  expected: A meeting titled "Guest meeting" opens on Welcome in ≤2 taps; every chapter opens without errors.
- id: JRN-508
  steps: Homepage → "Start meeting" → toggle on → search "Green Meadows" → Tower C → 1102 (or the family name / phone) → Start.
  expected: Meeting opens for that family's flat in ≤4 taps; Your flat shows the flat type, BHK, area and rooms with sizes.
- id: JRN-509
  steps: In a running guest meeting, turn on "Bring the flat from our records" and pick a flat.
  expected: The flat is linked; reactions, chosen design and edits made before stay.
- id: JRN-510
  steps: Open Welcome in a meeting with a paired TV.
  expected: The welcome film is in a large framed player with its title on the tablet; the TV shows the same film large.
- id: JRN-511
  steps: Designer opens Films, pastes a YouTube link, links it to Green Meadows Tower C flat type C (level Minimal) and to a flat type of a second project (level Minimal); saves.
  expected: The film shows "Plays for N flats" where N = all flats of those two flat types; both projects' flats of those types show it under Minimal.
- id: JRN-512
  steps: Link a Modern film to the single flat C-1102 and a Modern film to flat type C; open C-1102 and C-1101 Your flat.
  expected: C-1102 shows its own single-flat Modern film; C-1101 shows the flat-type Modern film. (interpreted)
- id: JRN-513
  steps: Flat with Minimal, Modern and Luxe films → Your flat; flat with only a Minimal film → Your flat; flat with no film → Your flat.
  expected: First shows 3 tabs; second shows the Minimal film with no tabs; third shows no films section at all (no heading, no empty text).
- id: JRN-514
  steps: Remove the Minimal link from a flat type; reopen a flat of that type.
  expected: The Minimal film is gone immediately; count on the film drops.
- id: JRN-515
  steps: During a meeting edit family name, phone, BHK, carpet area, a room's size, rooms in scope and a kept item; reload.
  expected: All edits are saved for this family; the Master flat and flat type are unchanged (DB diff = 0).
- id: JRN-516
  steps: Go offline, edit a room size, come back online.
  expected: "Not saved — tap to retry" is shown, typed value kept; retry saves it.
- id: JRN-517
  steps: Upload a 2D plan (PDF) and two 3D views (JPG) on flat type C; open C-1102 and C-1101 Your flat.
  expected: Both show a "Plans" section with the 2D plan and both 3D views.
- id: JRN-518
  steps: Upload a different 2D plan on C-1102 only; open C-1102 and C-1101.
  expected: C-1102 shows its own plan; C-1101 still shows the flat-type plan.
- id: JRN-519
  steps: Open Your flat for a flat with nothing uploaded and for a guest meeting.
  expected: No Plans section rendered at all — no heading, placeholder or "not available" text.
- id: JRN-520
  steps: Open Your flat for a mirrored unit of a flat type that has a 2D plan. (interpreted)
  expected: The plan is shown mirrored with "Mirror of <flat type>".
- id: JRN-521
  steps: Upload a .docx and a 30 MB JPG as a plan.
  expected: Both rejected with "Upload a JPG, PNG, WebP or PDF up to 25 MB"; nothing stored.
- id: JRN-522
  steps: Sign out and open a plan file URL directly; open the TV payload.
  expected: The file is not reachable signed out; the TV shows plans and films but no phone, notes, prices or budget.
- id: JRN-523
  steps: Look at Welcome and Your flat at 1440, 1024, 390 px and on the TV.
  expected: Built in the LG glass kit, light only, no green, no prices; the film area is obvious at first glance; nothing cramped or cut off.
