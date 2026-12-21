# APP5: Phone/tablet parity for web phases 25–38 (Phase 39)

Phase version: phase-39 (app5). Plan: plan_vibe.md → 39. Builds on APP4a/b (the Expo staff app in `/app/mobile/`; see ../app4/requirement.md and app4b.md). It follows the web phases GAL2, SEL1, VB1, NOTE1, DRM1, VB2/VBL1, HJ3 (evening Home Jewels), MEET3, INSP6, VVC3 and LIVE1. Product rules: overview.md.

## Goal
On a phone or tablet, staff run today's meeting exactly as the web does. They can then open the family's profile to see confirmed selections and money. It stays fast, calm and easy to tap.

## Decisions (CTO)
- **Who builds:** e1_expo_frontend_dev, in `/app/mobile/` only, using the same `/api` endpoints the web uses.
  - No backend or web change. A missing endpoint is reported, not invented.
  - Labels and copy match the web.
- **Your home (GAL2):** the immersive full-screen gallery with auto-imported photos and calm fallbacks. Errors show a Ref.
- **Room plan (SEL1):** Heart and Summary read the one room plan. Hearted products win, the vibe fills the rest, then the defaults.
- **Vibe Board (VB1/VB2/VBL1):**
  - The InDesign → Vibe Board header shows "N vibes".
  - Style rows show grouped "N looks" cards. Colour, room and style filters, plus search ("burgundy" lights the colour chip).
  - Show All lists every look: 2 columns on a phone, 4 on a tablet, paged, with every card's picture loaded.
  - The detail view has a look switcher, rooms & products, ♥, and "Use this vibe" (Whole home or a room).
- **Home Jewels chapter:** approved jewels only, by category with the web's labels (e.g. "Bookends & Showpieces"), each with a ♥.
- **Summary (NOTE1, DRM1, MEET3):**
  - Your choices by room.
  - The "Products from the vibe" section with Keep toggles (default ON, OFF = "Rejected").
  - Notes per room and numbered Remarks.
  - "Upload your dream" through the camera or the photo library.
  - The glowing **Final confirmation** button. Confirm in Heart does the same and never needs a selection.
  - While the server switch "PDF in meeting" is OFF, there is no book, no PDF and no versions list in the meeting. When it is ON, follow the APP4 behaviour.
- **Inspiration (INSP6):**
  - The Specific section uses the same sticky horizontal chip bar as WoA.
  - The False ceiling content follows the server (swap ON).
  - WoA has category search with synonyms, and the main items come first.
- **Families of Veena Vatika (VVC3):**
  - The renamed list and profile.
  - The profile has the web's section order and folds on a phone.
  - Confirmed selections: Create PDF, then Download/Share through the share sheet, plus Make again.
  - Deal & payments: view, add a payment, and open a receipt in the app.
  - Agreement: open the PDF, and upload a signed copy through the document picker.
  - Measurement, documents and the timeline are view-only on the phone. (interpreted)
  - Role gates are the same as on the web.
- **Missing pictures (LIVE1):**
  - Customer-facing screens show the calm blank tile, never "missing" text.
  - Staff screens show "Picture missing". Owner and Designer get "Re-upload" through the photo library, with an Undo toast.
  - Live setup and imports stay web-only. The Owner home shows the note "Live setup is on the web". (interpreted)
- **Amounts** never appear in meeting screens.

## Golden rules
- APP4 behaviour stays as it is unless a web phase replaced it.
- Use exact-ID fixtures only (see the tester_facts of meet3, vbl1, insp6, vvc3 and live1). Restore everything the tests touch. 0 paid AI calls.
- Light: list virtualisation, `?w=480/960` copies, prefetch ±3.

## Functional requirements
- REQ-2600 [always] The mobile meeting shall offer Welcome, Your home, InDesign (Vibe Board), Inspiration, Home Jewels, Heart and Summary, the same as the web.
- REQ-2601 [event] When staff tap Confirm in Heart or Final confirmation in Summary, the app shall freeze version vN, even with nothing selected.
- REQ-2602 [event] When staff switch a vibe product's Keep OFF, the app shall show "Rejected" and enable Final confirmation for vN+1.
- REQ-2603 [state] While "PDF in meeting" is OFF, the mobile meeting shall show no book, PDF or versions controls.
- REQ-2604 [always] Vibe Board Show All shall list every look, with a loaded picture on each card.
- REQ-2605 [event] When staff tap Create PDF on a confirmed version in the profile, the app shall show "PDF ready" and open the PDF in the app or the share sheet.
- REQ-2606 [event] When an Owner or Consultant adds a payment on the VV family profile, the app shall save it to the same family record and show its receipt.
- REQ-2607 [unwanted] If a picture is missing, then customer-facing screens shall show a calm blank tile, and staff screens shall show "Picture missing".
- REQ-2608 [event] When staff type in the WoA category search, the app shall show the matching categories with the main items first.

## Quality
```
Q-2600  Tag: APP5.Speed
        Scale: ms for a chapter switch / Show All page turn on a mid-range phone (Expo web preview as proxy)
        Meter: timing in the Expo preview
        Must: ≤400 ms / ≤200 ms
        Plan: ≤250 ms / ≤120 ms
Q-2601  Tag: APP5.Parity
        Scale: web MEET3/VBL1/INSP6/VVC3 journeys reproducible on mobile
        Meter: tester walk-through at 390 and 820 (tablet)
        Must: 100%
        Plan: 100%
Q-2602  Tag: APP5.Fit
        Scale: clipped or overflowing elements at 390 and 820
        Meter: screenshots
        Must: 0
        Plan: 0
Q-2603  Tag: APP5.Kept
        Scale: APP4 journeys broken
        Meter: regression walk-through
        Must: 0
        Plan: 0
```
