# PRES4 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-574
  steps: Run a full meeting for P-101 (Welcome → Review → Confirm) with a paired TV.
  expected: No price, range, budget, "Show prices" toggle or AI price explanation anywhere on the tablet or TV; payloads contain no price fields.
- id: JRN-575
  steps: Owner turns "Allow prices in meetings" ON, opens a meeting as Owner and as Consultant; then turns it OFF.
  expected: Owner sees "Show prices" (OFF at start); Consultant does not; with the setting OFF nobody sees it.
- id: JRN-576
  steps: Confirm a new Selection PDF for P-101, for mirrored P-102 and for C-1102.
  expected: P-101 cover shows the Owner's 2D plan; P-102 cover shows it mirrored; C-1102 (no plan) keeps today's cover with no gap; no price text in any of them.
- id: JRN-577
  steps: Download 3 older frozen PDFs.
  expected: Byte-identical to before; still downloadable.
- id: JRN-578
  steps: Consultant opens the family → Pricing.
  expected: Price of the current selection with on/off, added and custom items ("Rate to be added"), range and AI explanation as today.
- id: JRN-579
  steps: Press "Copy price message".
  expected: A short WhatsApp-ready text with the range and key inclusions is copied.
- id: JRN-580
  steps: Designer and Publisher open Pricing.
  expected: "Only sales staff can see prices".
- id: JRN-581
  steps: Look for any link from the meeting or TV to Pricing; re-run FIT1 / PRES1–3 checks.
  expected: None; earlier phases still pass.
