# Cycle 10.5 — Journeys (navigation, demo data, clickable images)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid (old URLs keep working). Demo data loaded unless stated.
Superseded: sidebar labels "Projects (societies)" and "Family selections" → "Societies" and "Families" (routes unchanged).

## Navigation
- JRN-393 · steps: Owner signs in · expected: sidebar groups Today · Sell · Design · Societies & flats · Studio setup · Data & growth; Consultant sees no Studio setup / Data & growth owner-only entries.
- JRN-394 · steps: Studio home → Societies → Green Meadows → Tower C → Add flat · expected: ≤3 clicks to the add-flat form; breadcrumbs shown.
- JRN-395 · steps: + New → New society → fill name, city → save → Add tower (floors 12, 4 per floor) → preview → Generate flats · expected: 48 flats created; society listed.
- JRN-396 · steps: Ctrl/⌘-K → type "C-1102" · expected: Green Meadows C-1102 result ≤0.5 s; Enter opens the flat profile.
- JRN-397 · steps: Studio home "Start here" → each of 8 links · expected: each opens the right screen.
- JRN-398 · steps: Take the demo tour → Next through all steps · expected: 10 steps, progress bar, each step lands on a working screen with demo data; Back works.
- JRN-399 · steps: open an old URL (/projects, /masters) · expected: still works under the new labels.

## Demo data
- JRN-400 · steps: Societies list · expected: 6 societies (Aranya Heights, Green Meadows + 4 DEMO); no tscheck-* entries.
- JRN-401 · steps: open a DEMO society flat → InDesign · expected: active Minimal/Modern/Luxe looks exist for its flat type.
- JRN-402 · steps: Families · expected: 12 DEMO families across stages; one Confirmed family's v2 Selection PDF opens.
- JRN-403 · steps: Leads + Front desk + Calendar · expected: 20 DEMO leads in every stage; this week's visits visible; one no-show.
- JRN-404 · steps: signed out → Find my flat on a DEMO society · expected: public flat page with looks.
- JRN-405 · steps: Owner report with Include demo off/on · expected: demo excluded / included.
- JRN-406 · steps: Remove demo data → confirm · expected: counts shown; demo records gone from lists; Load demo data restores them without duplicates.
- JRN-407 · steps: template message on a DEMO lead · expected: outbox only, marked DEMO.

## Every image opens something
- JRN-408 · steps: public /inspiration → tap a board image · expected: full-screen viewer with caption + "AI concept — VV Interio"; next/prev; "Get this look for my flat".
- JRN-409 · steps: open /inspiration/<slug> · expected: collage, palette, materials, rooms, Get this look actions.
- JRN-410 · steps: public flat page → tap a look card image · expected: look gallery room by room; film button still works.
- JRN-411 · steps: Present → Mood boards → tap a swatch and a product in board detail · expected: viewer; product shows Open item / Heart / Use in my flat.
- JRN-412 · steps: Present paired to TV → open viewer · expected: TV shows the same image, no private data.
- JRN-413 · steps: editorial collage (staff) → tap any tile · expected: viewer with the board's images as the set.
- JRN-414 · steps: DOM audit of every screen in the findings list · expected: every image is clickable and opens the viewer or its target.
- JRN-415 · steps: phone 360 px: swipe + pinch-zoom; desktop: arrows + Esc · expected: work; image never upscaled beyond native size.
