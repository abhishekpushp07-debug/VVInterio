# HOME · Phase H5 journeys (phone app)

Fixtures: same as web, [../home4/tester_facts.md](../home4/tester_facts.md). Model A = T-site (switch `?features=0` for old v1); Model B = real OLIVE; Model C = no link; no-flat meeting. Expo web preview: `https://vv-interiors--7a7aqah4.expo.preview.emergentagent.com`.

- JRN-2335 · steps: open a Model A meeting in the app · expected: chapters read Welcome · Staged · Home · …; no InDesign; Owner switch ON (web) → InDesign appears after Home; OFF hides it.
- JRN-2336 · steps: open a Model C meeting and the no-flat meeting · expected: no Home chapter.
- JRN-2337 · steps: Home on featured T-site at 390 × 844 · expected: our chrome on top; a room tabs row that scrolls sideways; an action row (Notes, Zoom, ♥, Full screen); the site fills the rest edge to edge; the site shows no own header/tabs and wears our theme; tapping a room tab switches the site.
- JRN-2338 · steps: Home on OLIVE (not yet featured) · expected: no tabs of ours; the site's own navigation works; ♥ and Zoom present.
- JRN-2339 · steps: customise on T-site → ♥ · expected: "Saved for <space>" ≤6 s; a quick double tap saves one; filled ♥ offers Remove (Undo) and Add note; an unmatched space asks "Which space is this for?" once.
- JRN-2340 · steps: T-site no-reply → ♥ and → Zoom; server-fail switch → ♥ · expected: the 6 s messages with Retry; "Couldn't save — Ref …"; nothing saved.
- JRN-2341 · steps: a not-connected test site → ♥ · expected: "Add screenshot of the final design" with the image picker; a JPG saves; HEIC or >25 MB is handled with a plain reason; no Zoom button.
- JRN-2342 · steps: Zoom on T-site, pinch / double tap, close · expected: the viewer shows the on-screen design up to 4×; on close the site still shows the same design; nothing stored.
- JRN-2343 · steps: Heart page and Summary in the app after hearting · expected: Home designs listed under their spaces with picture (zoom), look name, chips, Finishes (N), Open in Home; no prices.
- JRN-2344 · steps: after hearting, Confirm in the app · expected: "Confirm · version N+1" → confirmed; the web profile shows the version's Home designs.
- JRN-2345 · steps: pair a TV, change the design on the phone, open/close Zoom · expected: the TV follows within 2 s and mirrors Zoom.
- JRN-2346 · steps: Home → Summary → Home · expected: same design kept; no reload.
- JRN-2347 · steps: a never-loading link; airplane mode · expected: "Home is taking long to open" + Retry after 15 s; "No internet — Home needs a connection"; other chapters work.
- JRN-2348 · steps: forged message from another origin into the host page · expected: ignored.
- JRN-2349 · steps: Android back with a sheet or Zoom open · expected: closes that first, then leaves Home.
- JRN-2350 · steps: re-run the APP7 phone checks (Confirm, notes, Home Jewels rows) · expected: unchanged and passing.
