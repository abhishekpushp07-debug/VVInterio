# FIT1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-545
  steps: Open 50 random database-filled option slots across 3 flat types.
  expected: ≥45 show the right room, furniture type and level; wrong types (bunk bed as storage bed, slat wall as coffered ceiling) do not appear; slots with no true match stay as sketches.
- id: JRN-546
  steps: Create a new flat type with a bedroom 10′6″ × 12′2″; check a bedroom elsewhere of 10′4″ × 12′0″ and one of 10′11″ × 12′2″.
  expected: The 10′4″ × 12′0″ room's options and pictures are reused ("rooms like yours"); the 10′11″ one (5″ off) is not.
- id: JRN-547
  steps: Designer opens the fitted-options page of OWNER-3BHK and of 2 other flat types.
  expected: Each room shows its categories with 10 options, sketch, fit spec, picture source; empty slots show Copy prompt + Drop picture; "Rebuild options" works.
- id: JRN-548
  steps: Change a room size of a flat type; wait.
  expected: Options rebuild in the background within 60 s; looks and chosen designs unchanged.
- id: JRN-549  — SUPERSEDED by SIM2 (Dec 15): Designs (all, best fit first, 'Made for your flat' on top, fit badges) · Inspiration (Mood posters + World of Aesthetics) + one 'Only what fits' switch (off by default).
  steps: Start a meeting for the OWNER-3BHK flat → InDesign.
  expected: "Fits my rooms" is on by default; 3 "Made for your flat" designs per level first; then per room the fitted options with fit captions; the small bedroom shows only 4′ bed / loft options.
- id: JRN-550  — SUPERSEDED by SIM2 (Dec 15): Designs (all, best fit first, 'Made for your flat' on top, fit badges) · Inspiration (Mood posters + World of Aesthetics) + one 'Only what fits' switch (off by default).
  steps: Switch to "World of Aesthetics", then "Show all", then back.
  expected: World of Aesthetics shows Poster Studio, Interior Library, free starter library and approved pictures labelled as inspiration; Show all shows the full collection; each switch shows 12 cards in ≤1.5 s.
- id: JRN-551
  steps: Open an option with no passing picture.
  expected: A clean to-scale sketch card, never an empty box.
- id: JRN-552
  steps: Start a guest meeting with no room sizes → InDesign.
  expected: Opens on "Show all"; staff-only hint "Add room sizes to see what fits".
- id: JRN-553
  steps: With a paired TV, switch toggles and open an option.
  expected: TV follows; shows picture and caption, no prices or staff notes.
- id: JRN-554
  steps: Choose a "Made for your flat" design → Customise → Review → Selection PDF.
  expected: Same flow as today; PDF downloads; existing frozen PDFs and chosen designs unchanged.
- id: JRN-555
  steps: Check the AI log before/after FIT1.
  expected: 0 paid AI calls.
