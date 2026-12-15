# SIM2 — journeys

Requirement: [requirement.md](requirement.md).

superseded: [JRN-549, JRN-550] — the FIT1 3-way toggle ("Fits my rooms" default / World of Aesthetics / Show all) is replaced by: all designs best-fit first + "Only what fits" switch (off) + "Inspiration" tab. Fit captions, sketches and "Made for your flat" stay.

- id: JRN-641
  steps: Societies → a society → a tower → flat 303 → "Present" → "New family" (no name) .
  expected: Meeting opens on flat 303 at Welcome in ≤6 taps; chapter bar shows Welcome · Your home · Designs · Colours · Choose items · Summary.
- id: JRN-642
  steps: "Present" on a flat → "Choose family" → search an existing family → pick.
  expected: Meeting opens for that family on that flat.
- id: JRN-643
  steps: Save a brand-new flat, immediately tap "Present" → Designs.
  expected: "Getting designs ready…" shows, then designs appear without a reload (≤30 s).
- id: JRN-644
  steps: Open "Your home" on a flat with tower + own uploads and a hidden tower walkthrough.
  expected: Rooms + sizes, own then tower videos, plan with "Download plan" (stays in the meeting), walkthrough only if not hidden.
- id: JRN-645
  steps: In "Your home" change Bedroom 2 size; then open the flat in Societies.
  expected: The meeting uses the new size; the master flat is unchanged.
- id: JRN-646
  steps: OWNER-3BHK meeting → Designs.
  expected: ALL designs listed; "Made for your flat" first; every card has "Fits your home" or "Changes needed in <room>"; no "Changes needed" card ranked above a "Fits your home" card.
- id: JRN-647
  steps: Open a design with "Changes needed in Bedroom 2".
  expected: Room by room, fitting pieces first; Bedroom 2 shows "Doesn't fit your Bedroom 2 — we use <smaller piece>" (e.g. 4′ bed with loft).
- id: JRN-648
  steps: Turn on "Only what fits"; then off.
  expected: On → only "Fits your home" designs and fitting pieces; off (default) → all again.
- id: JRN-649
  steps: Designs → "Inspiration" tab.
  expected: World of Aesthetics + Mood posters shown as inspiration, labelled as such.
- id: JRN-650
  steps: Heart two designs → Summary.
  expected: Hearts kept and shown.
- id: JRN-651
  steps: Colours chapter.
  expected: Mood-board colours per room (PRES2) in a simple layout.
- id: JRN-652
  steps: Choose a design → Choose items → a room → a piece → switch an item off, "+ Add" a library item.
  expected: Room → piece → options; changes kept in Summary.
- id: JRN-653
  steps: Summary → "Confirm & download PDF".
  expected: Review without prices; PDF downloads; no ₹ on meeting, TV or PDF.
- id: JRN-654
  steps: Look at each chapter's buttons; open "⋯".
  expected: ≤3 main buttons per chapter; staff tools (notes, pricing, advanced, TV pairing) inside "⋯".
- id: JRN-655
  steps: Pair a TV; move through chapters and open a design.
  expected: TV follows; no prices or staff notes.
- id: JRN-656
  steps: Home → "Start meeting" (known flat) and a guest meeting with no sizes.
  expected: Both open in the new chapter bar; guest shows all designs with staff-only hint "Add room sizes to see what fits".
- id: JRN-657
  steps: Run JRN-641, 646, 652 at 390 px, 1024 px and TV 1920 px.
  expected: Usable; touch targets ≥44 px; no overflow; no green chrome.
- id: JRN-658
  steps: DOM scan of all chapters.
  expected: None of "flat type", "layout", "matrix", "looks", "package", "available" visible.
- id: JRN-659
  steps: Before/after diff; AI log; re-run PRES1–4, FM1, FM1b, FM2, SIM1 checks.
  expected: No master / chosen-design / frozen-PDF change; 0 paid AI; FM2b still hidden/off; checks pass (except superseded JRN-549/550).
