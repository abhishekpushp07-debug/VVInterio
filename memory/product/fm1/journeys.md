# FM1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-598
  steps: Owner opens the flat-type page of OWNER-3BHK → "Films & walkthroughs" → pastes `https://vv-interio-pearl.quick-hare-6379.chatgpt.site/?room=2` → ticks General → Save.
  expected: Added to the library as a Walkthrough (provider chatgpt.site, title "VV Interio - Pearl", "Plays inside VV") and linked in ≤4 taps; "Plays for N flats" shown.
- id: JRN-599
  steps: Same panel shows the full list of library videos and walkthroughs; tick an existing Modern video and untick it again.
  expected: List complete; linking and unlinking update at once.
- id: JRN-600
  steps: Add flats 601–602 to a tower picking OWNER-3BHK; in the add-flats step tick a different walkthrough for 602 only.
  expected: 601 gets the flat-type walkthrough; 602 gets its own.
- id: JRN-601
  steps: Meeting for P-101 → Your flat.
  expected: "Walk through your home" plays the tour inside a VV glass frame, full width, no external address or new tab; first frame in ≤6 s.
- id: JRN-602
  steps: Add room links Living → ?room=1, Bedroom1 → ?room=2; tap the room chips.
  expected: Player jumps to each room.
- id: JRN-603
  steps: Press full screen, then "Back to meeting".
  expected: Tour fills the screen with a VV back control; returns to the same place.
- id: JRN-604
  steps: With a paired TV press "Show on TV".
  expected: TV shows the same tour full screen; staff see "TV shows its own copy — move it there".
- id: JRN-605
  steps: Link a site that blocks embedding, a 404 link and a very slow link to test flats; open Your flat.
  expected: Each shows the glass "Open full screen" card (blocked / slow) or is listed under "Broken links" (404); never a blank box.
- id: JRN-606
  steps: Open Your flat for a flat with no walkthrough.
  expected: No walkthrough section rendered at all.
- id: JRN-607
  steps: Capture network requests while playing a walkthrough.
  expected: No family name, phone or id in any media URL; frame is sandboxed.
- id: JRN-608
  steps: Owner opens analytics; re-run PRES1 film checks; check AI log.
  expected: Opens / minutes shown per walkthrough; PRES1 films and tabs unchanged; 0 paid AI calls.
