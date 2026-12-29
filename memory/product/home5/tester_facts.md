# HOME H5 — phone app tester facts (Expo; preview only, TEST-ONLY data)

Phone app only (`/app/mobile`). There were 0 backend changes, 0 web changes and 0 paid AI calls. `/tmp/hj5.stop` stays in place.
- **Expo web preview:** https://vv-interiors--7a7aqah4.expo.preview.emergentagent.com
- **Login:** `owner@vvinterio.test` / `VVstudio#2026`.
- **Fixtures:** see `home1/fixture.json`.
  - A (T-site): meeting `f1471d28b087`.
  - B (OLIVE): meeting `f9c5e77306ec`.
  - C (no link): meeting `12f34a28c431`.
  - No flat: meeting `3d3827392605`.

## How it works on the phone
- **KEY RULE (REQ-3132/3133):** the WebView never opens the site as its top page. It opens a tiny host page that frames the site in an `<iframe id="vvsite">` (built in `src/home/connect.ts` → `hostHtml`).
  - **Origin and schema check:** the host page reads messages only from its own iframe and only from the saved link's origin, with the shape `vv:'home', v:1, type`. The app then checks the origin and the schema again (`readHost` / `readMsg`, the same rules as the web `readMsg`).
  - **Phone → app:** on iOS and Android the host page forwards with `window.ReactNativeWebView.postMessage`. The app sends messages back with `injectJavaScript(window.__vvSend(...))`, and only `capture`, `open` and `theme` are passed into the iframe, addressed to the saved origin.
  - **Expo web preview:** the same host page sits in a same-origin `srcdoc` frame (`data-testid="home-host"`). It posts `{vvhost:1, data}` to the app, which accepts it only from that frame.
- **Chapters (REQ-3129–3131):** Welcome · Staged · Home · (InDesign only while the Owner switch `GET/PATCH /api/home1/settings indesign_in_meeting` is ON) · Inspiration · Jewels · Heart · Summary.
  - The Home chapter shows only when `GET /api/home1/meetings/{sid}` returns a `home` and the meeting has a flat.
  - Keys are unchanged, so the TV follows the chapter as before.
- **Layout (REQ-3132/3134/3135):** the red VV bar, the header and the chapter bar stay.
  - Below them come our room tabs row, a sideways-scrolling `home-room-tabs` (only when `ready.features` has `open-space`).
  - Then comes the action row `home-actions`: Notes (`note2-step-btn`, step `homesite`), Zoom (`home-zoom`), ♥ (`home-heart`, showing "Heart" / "Saved") and Full screen (`home-fullscreen`).
  - The site fills the rest edge to edge (`home-stage`).
  - `theme` is sent with the app's tokens (accent = app VV red `#A2384B`, `fontCss` `/api/home4/fonts.css`).
- **Full screen:** a plain overlay inside the screen, not a Modal, so sheets and Zoom are never nested (REQ-3144). It is closed by `home-fullscreen-close` or by back.
- **Kept alive (REQ-3141):** the stage mounts when the meeting opens. While another chapter is shown it stays mounted but invisible (`chapter-home-standby`), and it is never reloaded. "Open in Home" sends `open` to the kept frame.

## ♥ / Zoom / screenshot
Everything uses the same endpoints as the web:
- `GET/POST /api/home2/{sid}/designs` (multipart `meta` + `picture` [+ `room_id`])
- `DELETE /api/home2/{sid}/designs/{id}` and `POST /api/hrt1/{sid}/undo`
- `POST /api/home2/{sid}/screenshots`
- `PUT/DELETE /api/home4/{sid}/zoom`
- `PUT /api/home4/{sid}/tv-state`
- `POST /api/home4/{sid}/problem` (for Refs)

How each part works:
- **Picture upload:** the picture goes up from a temporary cache file on a phone, deleted right after, or from an in-memory blob on web. Nothing is kept on the phone, and the server stores it in object storage.
- **♥:**
  - One save is in flight at a time, so a double tap saves one.
  - If no reply comes in 6 s: "Couldn't take this design — try again · Ref VV-…" + Retry (`home-heart-error` / `home-heart-retry`).
  - A server failure gives "Couldn't save — Ref VV-…".
  - 409 `which_space` opens "Which space is this for?" (`home-which-space-<id>`), and the answer is remembered per model.
- **Filled ♥:** shows "Saved for <space>". It opens the `home-heart-menu` sheet with Remove (toast Undo, 10 s) and Add note (`home-heart-note-btn`).
- **Not connected:** ♥ opens `home-shot`, which uses the image picker:
  - JPG/PNG/WebP up to 25 MB;
  - HEIC is converted to JPG on phones; in the web preview it is refused with a plain reason;
  - Zoom is hidden.
- **Zoom:** a capture with no save opens the app's ZoomViewer (`home-zoom-viewer`: pinch, double tap, pan, up to 4×). The TV gets the picture held in memory only.
- **Covers:**
  - "Opening Home…" while loading;
  - after 15 s, "Home is taking long to open" + Ref + Retry (`home-slow`, `home-retry`);
  - offline: "No internet — Home needs a connection" (`home-offline`). Other chapters keep working.
- **Heart page:** tiles show `heart-<room>-<i>-home` / `-colours` / `-finishes` (sheet `-finishes-sheet`) / `-open-home`, and the picture opens the viewer. No prices.
- **Summary:** `book2-choices-homes-<room>`.
- **Staff menu (… button):** shows "Home link · read only" (`present-home-link`) from `GET /api/vv/models/{id}/home-link`: link, Connected · N spaces, and space matches. Editing stays on the web. The phone has no model page, so it lives in the meeting staff menu (interpreted).
- **Back:** Zoom, the ♥ sheets, the Finishes sheet, Notes and full screen each register a back level, so Android back (and browser back in the preview) closes the newest layer first, then asks "Leave the meeting?".

## Checks: `python /app/memory/product/home5/home5_expo_check.py [check …] [--w=390|768]`
All 11 checks pass at 390×844 and 768×1024. Screenshots are in `home5/shots/*_{390,768}.png`, plus `JRN-2345_tv_1280.png`.

| Check | JRN | Result |
|---|---|---|
| order | 2335/2336 | Welcome · Staged · Home …; InDesign hidden, switch ON → after Home (switch put back OFF); C and no-flat have no Home |
| tsite | 2337 | chrome on top, tabs row above the action row, the site from the bar to the bottom edge, page overflow 0, site themed (`data-themed` #A2384B), the site's own header/tabs/save hidden, room tab → `open` (site went to #kitchen), tabs scroll sideways |
| olive | 2338 | no tabs of ours, OLIVE's own room dropdown visible, ♥ and Zoom present |
| heart | 2339 | double tap + tap → exactly 1 saved, "Saved for …" ≤ 6 s, menu Remove → Undo → filled again, puja → "Which space?" → Balcony, remembered (match put back to none) |
| errors | 2340 | `?noreply=1`: ♥ and Zoom show messages with Ref + Retry; fail switch: "Couldn't save — Ref VV-…", nothing saved |
| notconnected | 2341 | `?silent=1` on B: no Zoom, screenshot sheet, HEIC refused (web preview), JPG saved under the chosen space |
| zoom_tv_kept | 2342/2345/2346 | paired TV followed in 0.2–0.6 s, TV zoom on while open and off after close, same design after Zoom, Home → Summary → Home keeps the same frame window (marker kept) and design |
| slow_offline_forged | 2347/2348 | forged messages (app window and host page, other origin) ignored, offline message, other chapters work, `/hang` link → 15 s "taking long" + Ref + Retry |
| back | 2349 | profile → Present (in-app); back closes Zoom, then full screen, then Notes, then "Leave the meeting?" |
| heart_page | 2343/2344 | Home tiles with chips, Finishes sheet, viewer, no ₹; Confirm · version N+1 → confirmed, the version holds "Home designs · <room>"; Open in Home → Home shows "Saved for …" |
| app7 | 2350 | APP7 Confirm, notes room chips, 23 Home Jewels rows, IND4 3 Home ♥ rows + World of Vibes (InDesign switch ON for the check, then OFF) |

## Test data
- Every heart a check adds is removed in `finally`. Then `python /app/backend/e1_tests/home_tidy.py` brings A and B back to 6 Home designs.
- Links are changed only through the TEST-ONLY switches, and each is put back by `POST /api/vv/changes/{undo_id}/undo`. The fail switch is set back to false.
- The heart_page check confirms a real version on test family A each run (versions 77–80 were made by these runs).

## Real-device checklist for the Owner (Q-3042), for iPhone and Android in Expo Go
1. Open a Model A meeting → Home. The site shows inside the app, without its own header or tabs, wearing our colours. Our room tabs scroll sideways, and tapping one switches the room.
2. Customise a colour, then tap ♥. Within about 3 s it shows "Saved for <space>". Tap ♥ again → Remove → Undo, then Add note.
3. Tap Zoom: pinch, double tap and pan up to 4×. Close it and check the same design is still there.
4. Go to Full screen, then use Android back (or the button on iPhone) and check it closes. With a sheet open, back must close the sheet first.
5. On OLIVE, tap ♥ and check it saves.
6. On a not-connected site, ♥ → choose a photo:
   - on iPhone, a HEIC photo saves as JPG;
   - a picture over 25 MB is refused.
7. Switch to Summary and back to Home and check the design has not reloaded. Then try airplane mode and check the "No internet" message.
8. Pair a TV and check it follows the phone's room and look changes, and Zoom.
