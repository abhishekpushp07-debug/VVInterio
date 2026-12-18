# APP3 — Phone app catch-up for Present 2.0 (Phase 12b)

Phase version: phase-12b (app3). Plan: /app/memory/product/plan_present2.md → "Phase 12" items 12.1–12.10 and 12.22. Builds on APP1/APP2a (Expo staff app in `/app/mobile/`; see ../app2/requirement.md) and the web Present 2.0: PRE1 chapters, CARD1 card + heart, PRE3 Pattern/Specific, PRE4 Inspirational/WoA, PRE5 Choose items + Confirm + book, plus MOD1/PAT1/PROD1 (model spaces, patterns, products). Product rules: overview.md.

## Goal
Staff can run the full Present 2.0 meeting on a phone or tablet exactly as on the web, and Owner/Designer can photograph a site straight into a model's space as a pattern or a product in a category. The app is fast, calm and easy to tap.

## Decisions (CTO)
- **Who builds:** e1_expo_frontend_dev, in `/app/mobile/` only, using the existing `/api` endpoints that the web uses (PRE1–PRE5, CARD1, MOD1, PAT1, PROD1). No backend behaviour change; a missing endpoint is reported, not invented.
- **Backend:** the app uses the preview backend (`EXPO_PUBLIC_BACKEND_URL`) for development and testing.
- **Same rules as the web:**
  - chapter order, selection rules, roles;
  - no prices anywhere in Present, book or share;
  - no family names or flat codes on TV/share surfaces.
- **Present chapters:** Welcome · Your home · InDesign · Inspiration · Choose items · Summary.
  - InDesign sub-tabs: Designs · Inspiration · Home Vibe · Room by Room · Colours.
  - Inspiration toggle bar: Pattern · Specific · Inspirational · World of Aesthetics.
- **Walkthroughs:**
  - Welcome plays the resolved walkthrough in Auto walk.
  - Your home opens it in Gallery mode.
  - VV-hosted walkthroughs open in an in-app web view; external links open the system browser.
  - Failures show "Walkthrough unavailable — continue".
- **Heart and viewer:**
  - The universal card and heart sheet appear as a bottom sheet: current room on, "Also use in…", Whole home, a category picker for Inspirational/WoA, and "Replaced · Undo".
  - The full-screen viewer has swipe and pinch-zoom.
- **Choose items:** the hub with Options deep links and a "Back to Choose items" pill. Staff Confirm uses the missing-items sheet. "Download book (PDF)" opens or shares the version PDF through the phone's share sheet.
- **Site camera (Owner/Designer):**
  - Pick project → tower → model → space → "Pattern" or a product category (or new category name) → take or choose photos → upload.
  - Photos are converted to JPEG on the device. Upload goes through the PAT1/PROD1 upload endpoints and appears in the web Studio immediately.
  - Consultant / Front desk / Estimator don't see it.
- **Touch and layout:** targets ≥ 44 pt, phone and tablet layouts (two columns on tablet), safe areas, no text clipping, large images never stretched.
- **Real-phone checklist** (`/app/memory/product/app3/real_phone_checklist.md`, about 15 items): the Owner ticks these on a real Android phone, including the Marine walkthrough joystick, Help, film seek and rotation.

## Functional requirements
- REQ-1991 [always] The app's Present shall show the chapters Welcome · Your home · InDesign · Inspiration · Choose items · Summary.
- REQ-1992 [event] When Welcome opens, the app shall play the flat's resolved walkthrough (flat → model → tower → project) in Auto walk.
- REQ-1993 [event] When Your home opens, the app shall show only this flat's code, tower, floor, spaces with sizes (ft-in and m), plans and the walkthrough in Gallery mode.
- REQ-1994 [unwanted] If a walkthrough fails to load, then the app shall show "Walkthrough unavailable — continue".
- REQ-1995 [always] InDesign shall show the sub-tabs Designs · Inspiration · Home Vibe · Room by Room · Colours with CARD1 cards.
- REQ-1996 [event] When staff tap a card image, the app shall open a full-screen viewer with swipe and pinch-zoom.
- REQ-1997 [event] When staff tap ♥, the app shall open the heart bottom sheet with the current room on, "Also use in…", and "Whole home" where allowed.
- REQ-1998 [always] The app shall apply the web selection rules (one pattern per space, one product per category unless "allow several") with "Replaced · Undo".
- REQ-1999 [always] Inspiration shall show Pattern · Specific · Inspirational · World of Aesthetics, with space chips, progress, category rows and lazy loading as on the web.
- REQ-2000 [optional] Where an Inspirational or WoA item has no category, the heart sheet shall require a category before Save.
- REQ-2001 [always] Choose items shall show the hub per space (Look, Pattern, categories, Default / Not chosen) with "<n> to choose".
- REQ-2002 [event] When staff tap "Options", the app shall open the exact Pattern/Specific spot with "Back to Choose items".
- REQ-2003 [event] When staff tap "Confirm", the app shall show the missing-items sheet and create the version via the existing endpoint.
- REQ-2004 [event] When a version exists, the app shall offer "Download book (PDF)" through the phone's share sheet.
- REQ-2005 [always] Hearts made on the phone shall show on the web, the paired TV and the book exactly like web hearts.
- REQ-2006 [event] When an Owner or Designer opens "Site camera", the app shall let them pick project → tower → model → space → Pattern or product category, then capture or choose photos.
- REQ-2007 [event] When photos are uploaded, the app shall convert them to JPEG and show "<n> added to <space> · <category or Patterns>".
- REQ-2008 [unwanted] If an upload fails, then the app shall keep the photo with "Retry" and change nothing else.
- REQ-2009 [unwanted] If a Consultant, Front desk or Estimator signs in, then the app shall hide Site camera and Confirm-only actions as on the web.
- REQ-2010 [always] The app shall never show a price in Present, the book or the share.
- REQ-2011 [always] Every tap target shall be ≥ 44 pt and layouts shall fit phone (390 pt) and tablet (≥ 768 pt) without clipping or sideways scroll.
- REQ-2012 [event] When APP3 finishes, `/app/memory/product/app3/real_phone_checklist.md` shall list about 15 Owner checks for a real Android phone.

## Quality
Q-1882 Tag: App.Speed  Scale: ms from chapter tap to first content on a mid-range phone profile (Expo web preview, throttled 4G)  Meter: timing, 5 trials  Must: ≤ 1500  Plan: ≤ 700
Q-1883 Tag: App.Images  Scale: stretched / blurry / clipped images in cards and viewer  Meter: screenshots at 390 and 768 pt, 10 items  Must: 0  Plan: 0
Q-1884 Tag: App.Parity  Scale: web journeys of PRE1–PRE5 that can't be done on the phone  Meter: journey checklist  Must: 0  Plan: 0
Q-1885 Tag: App.Touch  Scale: targets < 44 pt or overlapping controls  Meter: screenshots  Must: 0  Plan: 0
Q-1886 Tag: App.Safety  Scale: prices, other families' data or secrets visible in the app  Meter: DOM/API scan on fixtures  Must: 0  Plan: 0
Q-1887 Tag: Camera.Speed  Scale: seconds from Upload to "added" for a 4 MB photo  Meter: timing, 3 trials  Must: ≤ 10  Plan: ≤ 4
Q-1888 Tag: App.Clarity  Scale: minutes for staff to run a full meeting Welcome → Confirm on the phone unaided  Meter: human  Must: ≤ 15  Plan: ≤ 8
