# ID3 — journeys (picture-first InDesign)

Requirement: [requirement.md](requirement.md). Overview: [../overview.md](../overview.md). Plan: [../plan_pictures.md](../plan_pictures.md).
Live designs at ID3 handback: Minimal 24, Modern 24, Luxe 20 (LUX-07, LUX-13, LUX-21, LUX-22 Draft until refilled). Zero paid AI.

- id: JRN-459
  steps: Consultant opens a Green Meadows family (e.g. flat C-1102), starts Present, opens the InDesign chapter.
  expected: Big picture cards with a number badge ("Minimal · 06"), one hero picture each, a swipeable room strip, text limited to name + one line; level tabs show counts (Minimal 24 · Modern 24 · Luxe 20); only the family's own rooms appear, with their sizes.

- id: JRN-460
  steps: Tap a design card.
  expected: Full-screen design viewer opens with rooms as chapters, labelled like "Minimal 01 · Rice Paper · Living"; next/previous and swipe move through rooms; every picture shows its credit.

- id: JRN-467
  steps: In the viewer, mark one picture Heart, another Maybe, another No; close and reopen the family.
  expected: Each picture keeps its Heart / Maybe / No mark after reload; the design's own Love / heart also persists; marks are visible only to staff and that family, never on the public site.

- id: JRN-461
  steps: Compare Minimal 06, 07 and 12.
  expected: Side-by-side columns, room by room, each cell a real picture (no product-grid covers); a room a design has no picture for shows "Pictures coming".

- id: JRN-468
  steps: Try to add a 5th design to compare.
  expected: Refused with a clear message; compare stays at 2–4 designs.

- id: JRN-462
  steps: Choose Minimal 06 for the family from the InDesign chapter.
  expected: Done in ≤4 taps; the selection shows "Minimal 06"; Customise opens and works; a new Selection PDF can be created; previously frozen Selection PDFs download byte-identical.

- id: JRN-463
  steps: Pair the TV, then move through rooms in the design viewer on the consultant's device.
  expected: The TV follows the viewer and shows the current picture large, with design number and room name; no budget, phone, brief, staff notes or member names appear on the TV.

- id: JRN-469
  steps: Present InDesign while the network to the picture source is slow.
  expected: Pictures load progressively (soft blur-up, then sharp); first 12 cards appear within 1.5 s on preview; no broken-image icons; nothing is ever stretched.

- id: JRN-464
  steps: As a public visitor (logged out) open /designs/minimal-06 and a society flat page.
  expected: Picture galleries show only Public-eligible pictures with credits; "Get this look" leads to the enquiry flow; stored image files are served through the gated route (raw storage links stay private); Unsplash pictures are shown hotlinked with photographer credit.

- id: JRN-470
  steps: Open /designs/luxe-07 (a Draft design) and /designs/minimal-99 (does not exist) as a public visitor.
  expected: Neither shows a design; a friendly not-found page appears with a link back to designs; no Draft content leaks.

- id: JRN-465
  steps: Staff open the design matrix and a room cover in the staff InDesign.
  expected: Picture thumbnails are shown, not product grids; room covers use the design's picture with the product grid as a secondary view.

- id: JRN-471
  steps: Staff browse room-first ("all Minimal living rooms") and apply a colour, material and mood filter chip.
  expected: Only matching pictures remain; clearing filters restores the full set; a filter with no matches shows "Pictures coming" style empty state, never raw text blocks.

- id: JRN-472
  steps: Play a design's look film.
  expected: The film is made from the design's real stored room pictures; no Unsplash picture is baked into the video file.

- id: JRN-473
  steps: Owner opens the design analytics view after the journeys above.
  expected: Views and hearts per design and per picture are counted (the hearts from JRN-467 appear); demo data excluded by default.

- id: JRN-466
  steps: Review the Minimal, Modern and Luxe contact sheets after the uplift.
  expected: ≤5% dated or repeated pictures; no hero picture is shared between designs; designs of the same level share at most 1 picture; any picture appears in at most 2 designs.

- id: JRN-474
  steps: Open the 26 boards whose posters were stale.
  expected: Each either shows a re-rendered poster that matches its design's current pictures, or the stale poster is hidden; no Unsplash picture is baked into a stored poster.

- id: JRN-475
  steps: Run the routine test suite and check the AI spend log.
  expected: Zero paid AI calls made during ID3 work and tests (paid retry test stays skipped).
