# APP7 — phone app tester facts (CONF2/CONF3 · NOTE2 · IND4 · LIVE3)

Mobile only (`/app/mobile`). 0 backend changes, 0 web changes, 0 paid AI calls. Screens: `/app/memory/product/app7/shots/*_390.jpeg` (390×844, overflow 0 on every shot).
Fixtures: family A `/present/2c711e8374c4` (3 Home ♥ spaces), family C `/present/cc65c57bfc84` (0 boards). Login `owner@vvinterio.test`.

## CONF2/CONF3 — one Confirm control (`ConfirmControl` in `src/p2/heart.tsx`)
- Same component on Heart (`hub-confirm*`) and Summary (`summary-final-confirm*`). Reads `GET /api/card1/{sid}/hub`, confirms with `POST /api/card1/{sid}/confirm` after the review sheet.
- Exactly one state: `Checking…` · `Confirm · version N+1` · `Confirmed · version N` + `Nothing new to confirm` (disabled) · no-flat reason (`-status`) + `Bring the flat` / `Open profile` (`-link-flat`) · error with `Ref VV-…` + `Retry` (`-retry`).
- `confirm_note` (from `confirm_skipped`) is shown instead of the plain "Confirmed" line. A 409 reloads the hub.
- Confirming from Heart moves to Summary (same as web).
- Verified: next-version on fixture A (not pressed — no new version created); no-flat, error+Ref+Retry and nothing-new via mocked hub responses (JRN-2200/2201/2202).

## NOTE2 — notes (`src/p2/notes2.tsx`)
- One shared store per meeting (`useSyncExternalStore`), loaded once from `GET /api/note2/{sid}`; saves `PUT /note2/{sid}/step` and `PUT /note2/{sid}/item`; Undo `POST /note2/{sid}/undo` (10 s toast).
- Header `Notes · N` (`note2-step-btn`) on every step that has a web note step (step map = web `Present.jsx`). Sheet `note2-panel`: numbered points (add / edit / delete / reorder), 30 points × 500 characters, room chips (`note2-room-<id>`) on room-wise steps with Whole home as default; the room in view is set synchronously on room tap (no race). Errors show `Not saved · Retry`.
- Item notes (`…-note`) on hearted items in Heart tiles and the Home ♥ viewer; un-hearting a noted item asks Keep / Delete.
- Summary: `What the family said` (`note2-summary`), step › room, item notes beside their item.
- Estimator: `can_edit` false from the API → read-only list, no Save.
- Verified: Heart step note saved under Dining → appears in Summary (JRN-2203/2205); Home ♥ board item note saved and deleted (JRN-2208). All test notes removed (`steps {}`, `items {}` after the run).

## IND4 — InDesign `Home ♥` + `World of Vibes` (`src/p2/homeboards.tsx`, `src/p2/views.tsx`)
- `Home ♥` tab (`p2-sub-home`) only when the flat has boards (`GET /api/vv/families/{fid}/home-boards?unit_id=`); opens first. Spaces in model order (`hb-space-*`), each a horizontal row (`hb-row-*`); empty spaces hidden.
- Viewer: crumbs `InDesign › Home ♥ › <space> › <board>`, full picture (contain), ♥ saves straight to the board's space (key `hboard:<id>`, no picker), Add note once hearted, Previous / Next within the space (`hb-detail-pos` "Board i of n in <space>"), Zoom, Back. TV gets the same focus patch as web.
- Second tab is the existing Vibe Board renamed `World of Vibes`.
- Verified: family A shows 3 rows (JRN-2206) and the viewer (JRN-2208); family C shows only World of Vibes (JRN-2207). Hearts after the run are the fixture's original three (`10621c0ac82c`, `11d10ce76601`, `9da483ec982b`); board 1 was un-hearted and re-hearted during the test (its heart time changed).

## LIVE3 — Home Jewels + walkthrough bar (`src/p2/jewels.tsx`, `src/p2/meeting.tsx`)
- Rows per category in API order, 0-count rows hidden, one-row category chips (`jewels-cat-*`), `Show all (N)` (`jewels-showall-<cat>`) → grid with crumbs `Home Jewels › <category>`; Back returns to that row.
- Walkthrough: a bar above the WebView (`p2-welcome-walk-bar`) — logo, `project · tower` beside it, `Not loading?` (tries the next source). Nothing overlays the WebView.
- Verified: 23 rows, Show all for Jhoomar / Chandelier → 56 tiles → Back (JRN-2209); bar `uitest IND4 · Aqua` (JRN-2210).

## Not covered / gaps
- Real Confirm press (it would create a version on the fixture), and the Bring-the-flat path, were not run end to end; the states come from mocked hub responses.
- The un-heart Keep / Delete prompt and the 10 s Undo after delete were not screenshotted. The TV mirror was not checked on a real TV.
- The Show all → Back scroll position is restored by scrolling to that row, not to the exact pixel.
- Staff board upload and the PDF cutter stay web-only.
