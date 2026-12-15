# ENG0 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-533
  steps: Owner opens the ENG0 proof sheet for the chosen 3BHK flat type.
  expected: Every room lists its applicable categories (Bedrooms: Beds, Storage, False ceiling; Living: Sofa, Storage, False ceiling; Kitchen: Kitchen; Dining: Storage, False ceiling), each with 10 option slots.
- id: JRN-534
  steps: Open the Beds category of the small (~10×12) bedroom.
  expected: 10 options, none larger than fits (no king bed if it breaks walkways); each shows its fit spec in words and a to-scale top-view sketch with 2′ side / 2′6″ foot walkways visible.
- id: JRN-535
  steps: Open any option's sketch for a room without door / window data.
  expected: The sketch prints the assumed door and window positions.
- id: JRN-536
  steps: Look at the 10 options of one category.
  expected: They spread across Minimal, Modern and Luxe and visibly different types.
- id: JRN-537
  steps: Open a slot filled from the database.
  expected: It shows the picture, its card tags and the match reason; the picture's size band is not larger than the room.
- id: JRN-538
  steps: Open an empty slot.
  expected: Ready prompt, reference sketch, "Copy prompt" button and "Drop picture here" box; a "Try in ChatGPT" list shows 10 prompts.
- id: JRN-539
  steps: Drop a PNG into an empty slot; drop a PDF with 2 pictures into another; drop a .docx.
  expected: PNG and both PDF pictures are stored as VV originals, get picture cards and a judge score; the .docx is refused with a clear message.
- id: JRN-540
  steps: Open the automatic pictures section.
  expected: Each AI picture shows its model, method (sketch vs grey-box) and judge scores; failed ones show reasons.
- id: JRN-541
  steps: Open the totals.
  expected: Slots filled by database, AI made / passed per model + method, ₹ spent (≤ 1,500), projected ₹ per flat type, time taken.
- id: JRN-542
  steps: Check the paid-AI switches after the proof; check the meeting, TV and public pages for the proof pictures.
  expected: "ENG0 proof" switch is OFF; no proof picture appears in the meeting, TV or public pages.
- id: JRN-543
  steps: Compare looks, chosen designs, frozen PDF hashes and existing picture statuses before and after.
  expected: No change.
- id: JRN-544
  steps: Consultant opens the proof sheet URL.
  expected: "Only the owner can open this page."
