# Mobile iteration 3 — APP3 (Phase 12b): Present 2.0 parity + Site camera

## Built
- Present chapters (`app/(staff)/present/[sid].tsx`): Welcome · Your home · InDesign · Inspiration · Choose items · Summary (keys welcome/flat/indesign/inspiration/customise/review, same as web Stage.jsx). The chapter and sub-tab are saved to `PATCH /api/present/{sid}`.
- `src/p2/meeting.tsx`:
  - Welcome: `GET /present2/{sid}/welcome`, resolved walkthrough, Auto walk / Gallery. VV-hosted walkthroughs open in the in-app WebView; external links open the system browser. If loading fails it shows "Walkthrough unavailable — continue".
  - Your home: `GET /present2/{sid}/home`, with sizes in ft-in and metres, plans, and Gallery.
  - Choose items hub: `GET /card1/{sid}/hub` shows each space's Look, Pattern and categories. Options deep-links to Inspiration for that space and category. The Confirm sheet lists missing items, then "Confirm anyway" or "Keep choosing". It has a version badge ("vN confirmed" or "Changed since vN") and a PDF book via `/card1/{sid}/versions/{n}`. On error it shows "Try again".
  - Summary: `/card1/{sid}/selections` gives Your picks; the version book list comes from the hub.
- `src/p2/views.tsx`: InDesign sub-tabs (Designs, Inspiration, Home Vibe, Room by Room, Colours) via `/card1/{sid}/cards/{tab}`. Inspiration has Pattern, Specific, Inspirational and WoA, plus space chips, progress, categories, hearted-only, auto-advance and source labels.
- `src/p2/cards.tsx`: universal cards, the full-screen ZoomViewer, and the HeartSheet with web CARD1 rules. Rules: current room on, "Also use in…", whole home, category when needed, one pattern per space, "Replaced · Undo" for 10 s, and "Use as room look".
- `app/(staff)/camera.tsx`: Site camera for Owner and Designer only. Flow: project → tower → model → space → Patterns, an existing category, or a new category. New categories use `POST /vv/models/{mid}/spaces/{sid}/categories`. Camera or gallery multi-select, then JPEG at most 3000 px. Upload is one file per request to `POST /vv/models/{mid}/spaces/{sid}/patterns` or `POST /vv/categories/{cid}/products` (field `files`). Failed photos stay listed for Retry. A server reply of "Already in …" counts as done, so there are no duplicates. Other refusals, such as "Sofa already has 100 products", show as failed with their reason. Other roles: the Menu entry is hidden and the direct route shows "Not available for your role", with no backend call.
- WebFrame (native and web) gained an `onError` prop.

## Fixes found during testing
- A camera refusal for a full category was first treated as a duplicate (it matched /already/). Duplicates now need "Already in". `added === 0` with no refusal also counts as failed.
- The web Switch thumb was green; it is now set to white.
- Hub and Summary showed an empty state on a transient fetch failure. They now show the error and "Try again".

## Test data touched
- Present 985f82a71102 (R): Living + Dining hearts were added, then removed. A Living pattern was replaced, then undone. Back to v1 confirmed, Living pattern picked.
- PRE5 C 8cad907dadec: confirmed through the app, so it now has a **v1** version book.
- uitest COPY1, Aqua / Model A / Living room: a new category "uitest Cam shelf" now holds 2 site-camera JPEGs (items 11f408ae72d8, 89ce0f094ce2). Checked in the DB: exactly 2, no duplicates after Retry.

## Known / deferred
- Designs sub-tab for R shows the backend message "This flat has no flat type yet". That is the server's reply, not a mobile bug.
- Hub tiles at tablet width leave odd cells half-width (2-column grid).
- Not yet run on a real phone: camera permission, HEIC conversion, PDF share sheet, pinch feel. See /app/memory/product/app3/real_phone_checklist.md.
- No dependencies installed in this iteration. yarn.lock synced for the existing font packages.

## Fix round 1 (iteration_112: 8 passed / 2 failed)
- Back to Choose items: origin {space, cat} saved on Options; ChooseHub gets focus + onScrollTo and scrolls once to hubY + spaceY. Verified on PRE5 C 8cad907dadec, Kitchen · Hob Options → Back: Kitchen header lands at y=121 (just under the chapter bar) at 390 and 768.
- Grid: every hub card is 358 px wide at 390 and 363 px at 768, lone cards included. Screens in /app/memory/mobile/app3_fix1_screens/.
- No versions confirmed, no hearts changed.
