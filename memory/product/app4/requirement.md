# APP4a — Phone/tablet parity for phases 13–21 (Phase 23, part a)

Phase version: phase-23a (app4). Plan: /app/memory/product/plan_perfect.md → 23. Builds on APP3 (Expo staff app in `/app/mobile/`, see ../app3/requirement.md) and the web phases FIX1, VVC1, VVC2, GAL1, IND2, INSP5, HRT1, BOOK2, HJ2. Part b, a short follow-up after HJ3, adds the Home Jewels store and the Room complete moment. Product rules: overview.md.

## Goal
Staff can do on a phone or tablet everything the web now does for customers and meetings. They can find a Veena Vatika customer, open their profile and present the right flat. The meeting flow is the same as the web: the gallery player and plans, the classic InDesign with one-tap room hearts, big Inspiration cards that open instantly, the Heart chapter, and the Summary with a draft or confirmed book shared through the phone. It stays fast, calm and easy to tap.

## Decisions (CTO)
- **Who builds:** e1_expo_frontend_dev, in `/app/mobile/` only, using the existing `/api` endpoints the web uses (vv customers, vvc2, gal1/present2 gallery+plans, ind2/card1, insp5 media `?w=`, hrt1, book2, pre5).
  - No backend change. A missing endpoint is reported, not invented.
  - The web builder is working on the backend at the same time, so don't touch `/app/backend` or `/app/frontend`.
- **Customers (VVC1/VVC2):**
  - A "Customers" tab for VV staff roles, with search by name, phone or flat; tower and stage filters; and paging.
  - Add customer, with the duplicate-phone notice and "Open".
  - Profile: members, stage, notes, contact log, flats, attachments (view/open), meetings, hearts by room, book versions with the in-app PDF view/share, and Next step.
  - Connect a flat: tower → flat.
  - "Present" asks which flat when the customer has several, then opens the meeting for that flat. "End meeting" returns to the profile.
  - Roles as on the web: Designer and Estimator are view-only with masked phones, and Estimator has no Towers tab.
- **Your home (GAL1):**
  - The full-screen one-photo player with swipe and the label "<Room> · n/N". It prefetches ±3 via `expo-image` prefetch.
  - Tapping a photo opens the heart sheet with its room prefilled.
  - 2D plan pages (server-rendered images) with pinch-zoom and page next/prev.
  - 3D: the GLB in a lazy WebView orbit viewer with Reset. If the WebView can't load it, show "3D plan available on the tablet/TV".
  - Without imported photos, keep the APP3 behaviour.
- **InDesign (IND2):**
  - Classic tabs Designs · Inspiration · Home Vibe · Room by Room · Colours.
  - One ♥ on every design, board, vibe and palette, opening a room picker bottom sheet (this flat's rooms + Whole home, last or own room preselected).
  - Undo toast. Earlier Love shown as ♥, and Maybe as a tag.
- **Inspiration (INSP5):**
  - Phone: Pattern 1 column; Specific, Inspirational and WoA 2 columns.
  - Tablet: Pattern 2 columns; the others 3–4 columns.
  - `?w=480/960` card copies. The viewer has swipe, pinch and ±3 prefetch.
  - WoA aisles in the server order with sticky chips.
- **Heart (HRT1):**
  - The chapter is labelled "Heart" everywhere.
  - The hub shows rooms + Whole home, counts, Default/Not chosen (VV), "Earlier pick" tags, Choose/Change deep links with "Back to Heart", remove and move with Undo, and the Replace prompt.
  - Older families: the hub with an "Items & swaps — open on the tablet" note (interpreted); the existing Customise is not rebuilt on phone.
- **Summary + book (BOOK2):**
  - "Your choices" by room, and Preview book (page reader with swipe, Draft mark).
  - "Download draft PDF" / confirmed book through the system share sheet.
  - Book options (staff).
  - Staff Confirm with the missing-items sheet and the "This version will leave out" notice.
- **Same rules as the web:** chapter order, roles, no prices anywhere in Present/book/share, and families only see their own data.
- **Touch and layout:**
  - Targets ≥ 44 pt and safe areas. No text clipping; images never stretched.
  - Phone and tablet layouts. The meeting header stays slim on the phone (≤ 110 pt plus the VV bar ≤ 56 pt).
- **Kept:** the APP3 site camera, Marine walkthrough and everything else already in the app keep working.
- **Real-phone checklist:** extend `/app/memory/product/app3/real_phone_checklist.md` with the new native-only checks: share-sheet PDF, pinch-zoom on plans, 3D WebView, swipe feel and prefetch speed on a real device.

## Functional requirements
- REQ-2285 [always] The app shall show a Customers tab to VV staff roles with search by name, phone or flat.
- REQ-2286 [event] When staff add a customer with a phone that already exists, the app shall show the existing family with "Open".
- REQ-2287 [always] The customer profile shall show members, stage, notes, contact log, flats, attachments, meetings, hearts, book versions and Next step.
- REQ-2288 [event] When "Present" is tapped for a customer with several flats, the app shall ask which flat.
- REQ-2289 [event] When "End meeting" is tapped in a VV meeting, the app shall return to the customer profile.
- REQ-2290 [always] Designer and Estimator shall see customers view-only with masked phones.
- REQ-2291 [always] Your home shall show the full-screen gallery player with "<Room> · n/N" and swipe.
- REQ-2292 [event] When a gallery photo is tapped, the app shall open the heart sheet with that photo's room prefilled.
- REQ-2293 [always] Your home shall show the 2D plan pages with pinch-zoom.
- REQ-2294 [always] Your home shall show the 3D plan in an orbit viewer with Reset.
- REQ-2295 [unwanted] If the 3D viewer can't load, then the app shall show "3D plan available on the tablet/TV".
- REQ-2296 [always] InDesign shall show the classic tabs with one ♥ on every design, board, vibe and palette.
- REQ-2297 [event] When ♥ is tapped in InDesign, the app shall open the room picker with this flat's rooms plus Whole home.
- REQ-2298 [always] On a phone, Pattern cards shall use 1 column and Specific, Inspirational and WoA cards 2 columns.
- REQ-2299 [always] Every viewer shall prefetch 3 items on each side.
- REQ-2300 [always] The chapter shall be labelled "Heart".
- REQ-2301 [event] When a heart is removed or moved in Heart, the app shall show an Undo toast.
- REQ-2302 [state] While the family is an older family, Heart shall show "Items & swaps — open on the tablet" (interpreted).
- REQ-2303 [always] Summary shall show "Your choices" by room with "Preview book".
- REQ-2304 [state] While no version is confirmed, every book page in the app shall carry the Draft mark.
- REQ-2305 [event] When "Download draft PDF" or "Download book" is tapped, the app shall open the system share sheet with the PDF.
- REQ-2306 [unwanted] If the PDF can't be built or fetched, then the app shall show "Couldn't build the book — try again".
- REQ-2307 [always] The app shall show no prices in Present, book or share.
- REQ-2308 [always] Every tap target shall be at least 44 pt.
- REQ-2309 [always] The APP3 site camera and Marine walkthrough shall keep working.

## Quality
Q-1967 Tag: App.Speed  Scale: ms worst warm swipe step in gallery / Inspiration viewers (Expo web preview)  Meter: timing, 3 runs × 10  Must: ≤ 250  Plan: ≤ 150
Q-1968 Tag: App.Open  Scale: s from tapping Present on a profile to Welcome painted  Meter: timing, 3 runs  Must: ≤ 3  Plan: ≤ 1.5
Q-1969 Tag: App.Touch  Scale: tap targets < 44 pt on the new screens  Meter: layout audit  Must: 0  Plan: 0
Q-1970 Tag: App.Look  Scale: clipped text, stretched images, overlapping bars at 390×844 and 1024×768  Meter: screenshots  Must: 0  Plan: 0
Q-1971 Tag: App.Price  Scale: ₹ / price words on Present, book, share screens  Meter: DOM grep  Must: 0  Plan: 0
Q-1972 Tag: App.Kept  Scale: APP3 journeys broken  Meter: re-run APP3 checks  Must: 0  Plan: 0
