# GAL2 — Full-screen gallery everywhere + no raw errors (Phase 25)

Phase version: phase-25 (gal2). Evidence: Owner on production (b2bpe.com), 20 Dec: "In your home tab gallery is still being shown in quarter of screen… clicking on it should not open a new tab… next and previous pic in our presentation module itself". Confirm errors ("I am not able to confirm… there is an error").

**Owner's screenshots (production, 20 Dec):**
- (1) /vv/meet/… for Olive 116: Your home shows the external "Olive Interiors" site embedded in a right-hand card, about a quarter of the screen, with 2D/3D tabs underneath (Olive_360_Plan.pdf).
- (2) Shankar Kumar family · Olive 116, Heart → Confirm: the sheet says "3 still to choose" (Master bedroom: Side table, Dresser, Study table). Pressing "Confirm anyway" gives the toast "Something went wrong. Quote the reference to support", a generic 500 with no reference code visible.

Code facts (explore, 20 Dec):
- The own player shows only when a model has imported `gallery_items` (`HomeDetails.jsx:23`). Otherwise the old `<Walkthrough>` embed shows (`HomeDetails.jsx:27-33`).
- Nothing auto-imports; only the manual "Import from link" does.
- Production models were never imported, so production shows the embed.
- `pre5` confirm lets PDF/storage failures become raw 500s.

## Goal
Every model with a walkthrough or gallery link shows our own full-screen player in Present and on the TV, on production too, without the Owner having to remember "Import from link". If photos truly can't be read, the fallback is still full screen and never opens a new tab. Confirm and the book never show a raw error. They show a clear message with a short reference code, and staff can retry.

## Decisions (CTO)
- **Auto-import:**
  - When a model's gallery or walkthrough link is saved, or the first time Present opens a model that has a link but no `gallery_items`, the server imports in the background (GAL1 `collect`/`apply_read`: dedupe by sha256, adapter storage, room mapping).
  - At most one import per model at a time. After 3 failures, retry no sooner than every 6 h.
  - Studio shows the status per model: "Photos imported · 9", "Importing…" or "Couldn't read photos from this link — add photos manually".
  - Manual Import/Refresh stays as is.
- **While importing**, Present shows a full-screen calm placeholder ("Getting the photos ready…") and switches to the player by itself when the import finishes. A poll of at most 1 per 3 s, for at most 60 s.
- **Fallback when there are no photos at all:**
  - The embed renders full-width and at least 82vh, the same frame as the player.
  - It is sandboxed with `allow-scripts allow-same-origin` and no `allow-popups` / `allow-top-navigation`, so a click inside it can never open a new tab or leave the app.
  - A small note for staff only: "Photos not imported — Studio → Gallery".
- **Size:** the player is ≥ 82vh at ≥ 768 px (GAL1/IND2 rule) and full height on the TV.
- **Immersive stage (Owner, 20 Dec: "walkthrough runs on the full screen… the gallery should play the same way"):**
  - Your home opens with the gallery as a full-bleed stage (100vw, the whole viewport below the chapter bar), with no card frame or side panel.
  - The label and heart are overlays; details and plans sit below on scroll.
  - A "Full screen" button (F key) uses the browser Fullscreen API, with arrows, swipe and thumbnails; Esc exits; the heart sheet works inside fullscreen.
  - The embed fallback gets the same stage. The TV is always edge to edge.
  - It is laid out like the Welcome walkthrough.
- **Errors (Confirm, book build, draft PDF):**
  - Every exception in these routes becomes a structured error: "Couldn't confirm — <plain reason>. Ref <code>" or "Couldn't build the book — try again. Ref <code>". The 8-character ref is logged with the stack trace.
  - Known causes get plain words:
    - missing model/rooms → "This flat has no model yet — add one in Studio";
    - storage → "Saving the PDF failed — try again";
    - a too-large image → that image is skipped and listed.
  - A PDF image that fails to load is skipped, and the page still renders.
  - The CORS handler keeps working on these errors.
- **Older (non-VV) families pressing Confirm** (if the button exists for them): explained in plain words, never a raw "Confirm is for Veena Vatika flats". SEL1 (Phase 26) gives every family Confirm.
- **Production note** (after_deploy): after publishing, each real model imports itself the first time it is presented or its link is saved. The Owner can also press "Import from link".
- **Tests:** local fake sites only (GAL1). No outside calls. Inject failures for storage and PDF.

## Functional requirements
- REQ-2341 [event] When a model's gallery or walkthrough link is saved, the system shall import its photos in the background.
- REQ-2342 [event] When Present opens a model that has a link but no imported photos, the system shall start the background import once.
- REQ-2343 [state] While the import runs, Your home shall show "Getting the photos ready…" full screen.
- REQ-2344 [event] When the import finishes, Your home shall switch to the full-screen player without a reload.
- REQ-2345 [unwanted] If an import fails 3 times, then the system shall wait at least 6 hours before trying again.
- REQ-2346 [always] Studio shall show each model's import status.
- REQ-2347 [state] While a model has no photos, the fallback embed shall fill the player frame of at least 82vh.
- REQ-2348 [always] The fallback embed shall never open a new tab or navigate away from the app.
- REQ-2349 [always] The player shall be at least 82vh tall at 768 px and wider.
- REQ-2350 [unwanted] If Confirm fails, then the system shall show "Couldn't confirm — <reason>. Ref <code>".
- REQ-2351 [unwanted] If building the book or draft PDF fails, then the system shall show "Couldn't build the book — try again. Ref <code>".
- REQ-2352 [unwanted] If a book image fails to load, then the PDF shall skip that image and still render the page.
- REQ-2353 [unwanted] If a flat has no model, then Confirm shall say "This flat has no model yet — add one in Studio".
- REQ-2354 [always] Every error ref shall be written to the log with its stack trace.

## Quality
Q-1981 Tag: Gal2.Auto  Scale: models with a link that still show the embed after their first Present (+60 s)  Meter: fixture with 3 linked, unimported models  Must: 0  Plan: 0
Q-1982 Tag: Gal2.Tab  Scale: new tabs or top navigations opened from Your home  Meter: browser context page count, clicks across player + fallback  Must: 0  Plan: 0
Q-1983 Tag: Gal2.Size  Scale: % of first-screen height used by player/fallback at 1024 & 1280  Meter: DOM  Must: ≥ 80  Plan: ≥ 82
Q-1984 Tag: Gal2.Err  Scale: raw 500s / unexplained errors from confirm, book, draft PDF under 6 injected faults  Meter: API + UI  Must: 0  Plan: 0
