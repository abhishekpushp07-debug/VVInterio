# EXP1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-705
  steps: Switch Off (default). Visit /experience, /experience/marine and /experience/marine/rooms/master?light=night directly and refresh each.
  expected: Normal public 404 on all; no "Experience Centre" menu link; no sitemap entries.
- id: JRN-706
  steps: Owner → Settings → Experience Centre → Marine.
  expected: Menu link appears; /experience opens Marine home.
- id: JRN-707
  steps: Signed out, private window, 390 px Android profile: open /experience/marine, a room link with ?light=night, the plan, the gallery, the film (?room=master&part=c), downloads; refresh each.
  expected: Each loads without sign-in, without redirect, without calls to private APIs; refresh keeps the same view.
- id: JRN-708
  steps: With mediaBase empty, open every experience screen.
  expected: Branded "This view is being prepared — please check back soon" where media would be; no broken players, blank pages or errors; layout intact.
- id: JRN-709
  steps: Set mediaBase to a test URL; inspect requested media URLs.
  expected: All media requests go to `<mediaBase>/<file>`; none to /api/experience/media.
- id: JRN-710
  steps: Plan editor: move a piece, undo, export.
  expected: Works locally in this browser; nothing saved to the server.
- id: JRN-711
  steps: Switch Marine → Off; revisit direct links.
  expected: 404 again; menu link gone; previous navigation restored.
- id: JRN-712
  steps: With the switch on, re-run flat → Present (incl. Pearl walkthrough), Families profile, payments, booking, staff Home; compare 10 existing pages to before.
  expected: All unchanged and working; no visual differences.
- id: JRN-713
  steps: Check storage and backend.
  expected: No Marine media uploaded; no /api/experience routes; no new packages in package.json; main bundle grows ≤5 KB.
