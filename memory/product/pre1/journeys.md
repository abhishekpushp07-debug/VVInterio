# PRE1 journeys

superseded: [JRN-1100 (APP2a web/mobile chapter order with a Colours chapter) — web order changes now; mobile follows in Phase 12]

- id: JRN-1360
  steps: Start a meeting for a family on a flat whose model has a walkthrough.
  expected: Chapters read Welcome · Your home · InDesign · Inspiration · Choose items · Summary; Welcome shows project + tower names and the walkthrough moving in Auto walk within 4 s.
- id: JRN-1361
  steps: Same for a flat with no flat/model walkthrough but a tower link; then one with none at all.
  expected: Tower's walkthrough plays; with none, VV's Experience Centre walkthrough plays.
- id: JRN-1362
  steps: Open Your home for three flats on different models.
  expected: Each shows only its own code, tower, floor, flat type, spaces with sizes (ft-in + m) and plans; walkthrough opens on Gallery.
- id: JRN-1363
  steps: Open InDesign.
  expected: Sub-tabs Designs · Inspiration · Home Vibe · Room by Room · Colours with today's content; switching ≤ 400 ms.
- id: JRN-1364
  steps: Reopen a meeting last saved on the old Colours chapter.
  expected: Opens on InDesign → Colours.
- id: JRN-1365
  steps: Pair a TV and move through Welcome, Your home and InDesign sub-tabs.
  expected: TV follows chapter, sub-tab and walkthrough mode, no staff controls, no prices.
- id: JRN-1366
  steps: Block the VV media route and open Welcome.
  expected: Falls back to the hosted link, else "Walkthrough unavailable — continue"; the meeting continues.
- id: JRN-1367
  steps: Owner edits Marine's manifest URL in Asset sync (http refused, https saved).
  expected: Saved; Check for updates uses it.
- id: JRN-1368
  steps: Open an existing share link, book and a family's Summary.
  expected: Unchanged and working; no prices.
