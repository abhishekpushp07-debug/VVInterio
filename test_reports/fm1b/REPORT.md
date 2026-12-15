# FM1b — Tour files download inside the meeting · Plan upload while creating or editing flats (Dec 15 2026)

Independent test: /app/test_reports/iteration_53.json — all flows pass; 1 HIGH bug found and fixed (below). After the fix, tests/test_fm1b_plans.py (14) and tests/test_fm1_media.py (18) give 32/32 passed. Frozen Selection PDFs: 12/12 byte-identical.

## Tour files (REQ-904..907)
- On save and on "Check link", the tour page's `<a href>` PDF / JPG / PNG files and the PDF names in its same-site scripts are copied to Object Storage. Only public hosts are fetched, and redirects are re-checked. Files must be ≤25 MB and have their type confirmed, are kept under their own names, and are not duplicated on re-check.
- The Owner's tour has 2 files: VV_Interio_Pearl_Plan.pdf (406 KB) and VV_Interio_Pearl_360_Plan.pdf (431 KB).
- Meeting → Your flat: under the tour, VV buttons "Download Pearl Plan" / "Download Pearl 360 Plan" (one file → "Download plan"). They also appear in full screen. The download is a same-origin blob saved in place.
  - Verified with Playwright at 1440 and 390, normal and full screen: pages stay at 1, the URL is unchanged, and the meeting stays on Your flat.
- iframe sandbox = "allow-scripts allow-same-origin allow-downloads". There is still no allow-popups / allow-top-navigation, so the tour's own target=_blank PDF link still does nothing inside VV.
- Hub → tour card → Files: Download, plus "Use as 2D plan · OWNER-3BHK" (with a flat-type pick when the tour is linked to several). It sets the flat type's 2D plan; the previous plan goes to the history.

## Plans everywhere (REQ-908..913)
- Create flat type (library form + project form): "Add 2D plan" / "Add 3D views" / Clear inside the form. Files upload right after the type is created: pick the file, then Create, so 2 taps for the plan. If a file fails, a clear warning names it; no false "added" message.
- Flat-type library detail: a Plans panel (Upload / Replace / Remove / History).
- Add-flats step: the "Just added" flat chips open "Plan of flat X only" (override) + films.
- Each Masters flat row: the clapperboard sheet now has "Plan of this flat only" + films.
- History: every 2D plan / 3D view with "Added <date> by <who>", "replaced by / removed by <who> <date>", "(from walkthrough)", "restored by". Restore on any old row; a restored 2D plan moves today's one into the history.
- New meetings and new PDFs use the current plan (PRES1 plans_for unchanged); frozen PDFs are stored bytes and stay identical.

## Fixed after the tester
- HIGH: plan upload returned 500 when a different file reused an already-used filename (assets.source_key unique). The key is now `plan-<sha16>-<name>`.
- MEDIUM: the create form now reports partial plan-upload failure honestly.
- Redirect host is re-checked (SSRF edge). Added "Clear" to the plan picker.
- Cleaned test residue: 68 removed TEST_ plan rows that cluttered OWNER-3BHK's history.

## Open (minor, not changed)
- Archiving a flat does not carry its own flat-only plan files to Undo. This is pre-existing MAS1 trash behaviour.
- your-flat `unit_id` is not checked against the family's flats. This is pre-existing PRES1 behaviour.
- 3 tests in test_fm1_media.py flake under the default xdist split; all pass with -n 0.
- "Use as 2D plan" has no inline Undo; the History tab restores it.

## Evidence (this folder)
- meeting_download_1440.jpg, meeting_download_390.jpg, fullscreen_download_1440.jpg
- hub_tour_files_1440.jpg, library_create_with_plans_1440.jpg, flat_type_plan_history_1440.jpg

## Deploy-safety
- No boot steps, no requirements changes, no production pack change. Zero paid AI.
- OWNER-3BHK's 2D plan is still owner_plan_3bhk.jpg.
