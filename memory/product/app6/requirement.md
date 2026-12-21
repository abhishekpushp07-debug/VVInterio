# APP6: Phone/tablet parity for LIVE2 + HJ4 (Phase 42)

Phase version: phase-42 (app6). Plan: plan_vibe.md → 42. Builds on APP5 (app5/requirement.md). Mirrors live2/requirement.md and hj4/requirement.md. Builder: e1_expo_frontend_dev, `/app/mobile/` only.

## Decisions (CTO)
- **Logo:**
  - The VV Interio logo comes from the public brand endpoints:
    - `/api/public/brand/logo/dark`;
    - `/api/public/brand/mark`;
    - `/api/public/brand/favicon/*`.
  - Where it shows:
    - the full logo on sign-in, the staff home and the meeting Welcome;
    - the mark in the app header and the meeting header.
  - It always sits on a dark badge and is never stretched.
  - The app icon and splash use the mark, for the next native build. (interpreted)
- **Session:**
  - Only a real 401 signs out. Network errors and 5xx show "Connection lost · Retry".
  - Sign in is double-tap safe.
  - The app's API base stays as APP5 configured it (the app has no page origin). It must not hard-code b2bpe.com; it uses the configured backend URL.
- **Meeting navigation:**
  - The Inspiration section tabs stay sticky.
  - Back + breadcrumb on every drill-down: Inspiration room/category, Vibe Board Show All/detail, Home Jewels category/grid.
  - Viewers have a top-left "‹ Back".
  - The Android hardware back / iOS swipe-back closes one level. At a chapter's top level it asks "Leave the meeting?" (Stay / Leave), and Leave lands on the family profile.
- **Home Jewels upload (Owner, Designer):**
  - Studio → Home Jewels → Upload from the camera or the photo library, with multi-select.
  - Each picture gets a category (required, pre-guessed by the server), tag chips, a palette, and the quality and duplicate messages exactly as on the web.
  - My uploads: edit, Undo and Restore.
  - PDF upload works through the document picker, with the same review grid and "Add N to Home Jewels".
  - The switch is respected: when it is OFF, the tab is hidden.
  - Front desk has no tab.
- **Tests:**
  - Use the HJ4 per-run uitest key mechanism (see hj4/tester_facts.md), so uploads go to the fake store only.
  - One run at a time. Clean up by exact id. 0 paid AI calls.

## Functional requirements
- REQ-2660 [always] The app shall show the VV Interio logo on sign-in, the staff home and the meeting Welcome, and the mark in the headers.
- REQ-2661 [unwanted] If a request fails with a network error or 5xx, then the app shall keep the user signed in and show "Connection lost · Retry".
- REQ-2662 [event] When staff press hardware back in a meeting drill-down, the app shall close one level.
- REQ-2663 [event] When back is pressed at a chapter's top level, the app shall ask "Leave the meeting?", and Leave shall open the family profile.
- REQ-2664 [event] When the Owner uploads pictures from the camera or the library with a category, the app shall add them as approved Home Jewels.
- REQ-2665 [event] When the Owner uploads a PDF, the app shall show the review grid and add the ticked pictures.

## Quality
```
Q-2660  Tag: APP6.Parity
        Scale: LIVE2/HJ4 web journeys reproducible on the phone/tablet
        Meter: walk-through at 390 and 820
        Must: 100%
        Plan: 100%
Q-2661  Tag: APP6.Fit
        Scale: clipped or overflowing elements at 390/820
        Meter: screenshots
        Must: 0
        Plan: 0
Q-2662  Tag: APP6.Kept
        Scale: APP5 journeys broken
        Meter: regression walk-through
        Must: 0
        Plan: 0
```
