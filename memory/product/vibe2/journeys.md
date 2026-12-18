# VIBE2 journeys

- id: JRN-1120
  steps: Owner opens Studio → InDesign → Home vibe after VIBE2.
  expected: The count is higher than 43; the Luxe filter shows more than 1 board; every listed board has a render and passed review.
- id: JRN-1121
  steps: Open three new vibe posters (one per level) full screen.
  expected: Right room under each label; Balcony rows are apartment balconies/terraces; no people, faces, readable text, logos, deities, hotels, cafés, villas or pools; no repeated photo.
- id: JRN-1122
  steps: Open credits on a new poster that uses a free picture and one that uses an AI picture.
  expected: Free picture shows author, source and licence; AI picture shows "AI-made for VV Interio".
- id: JRN-1123
  steps: Check the paid-AI ledger and switches.
  expected: vibe2_image spend ≤ ₹1,500; `vibe2` OFF; mbr3/mbr4/mbr5 OFF; MBR shared-cap spend still ₹1,983.52.
- id: JRN-1124
  steps: Run the backend test suite.
  expected: No ai_calls rows added by tests.
- id: JRN-1125
  steps: Check MB-099's vibe board, the BOOK1 fixture book and a frozen selection PDF.
  expected: Unchanged (unless a review rejected a picture, which is logged with reason).
- id: JRN-1126
  steps: Open the Needs more rooms list.
  expected: Fewer boards than 380, each still naming its missing rooms.
- id: JRN-1127
  steps: Open Present → Inspiration → Inspirational for a test family.
  expected: Newly approved pictures can appear; AI-made ones carry the AI-made label; no prices.
