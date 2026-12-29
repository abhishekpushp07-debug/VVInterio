# HOME H4 — tester facts (preview only, TEST-ONLY data)

Fixture: `/app/memory/product/home1/fixture.json`.
- **A**: T-site test model `dd6f41d8d983`, meeting `ca7…` (see the fixture).
- **B**: real OLIVE test model `68065e2b30f5`, family `0edd55225a76`.
- **C**: no link.
- Owner login `owner@vvinterio.test`. Designer and Consultant accounts are in `/app/memory/test_credentials.md`.
- Test families are kept at 6 Home designs each (run `python e1_tests/home_tidy.py` after browser checks). Family B always keeps its newest real OLIVE capture.

## What H4 built (all web; Expo untouched)

### H3 closure
- **REQ-3092**: deleting a Home link and then Undo leaves the confirmed version and its PDF byte-identical (both are checked).
- **REQ-3093**: the OLIVE room page uses a real capture, "Wine & Dusty Rose" (4 colours, 7 finishes). The picture is whole at its native 712 px. All finishes print, up to 8, then "+N more". Review picture: `olive_room.png`.

### Layout (Owner feedback #1 → #3)
- Home sits inside the meeting's own chrome: red bar, glass chapter header with Home among the tabs.
- The site runs edge to edge from under the chrome to the bottom of the screen. The page never scrolls.
- **Home sub-bar, ≥1024**: one row. Our room tabs come first (only when the site reports `open-space`; otherwise the title shows), then Notes, Zoom, ♥, Full screen.
- **Home sub-bar, <1024**: a full-width, sideways-scrolling tab row, then a compact icon row. ♥ shows "Saved" or "Heart". Labels appear only at ≥1280.
- **Chapter header**: one row at 1024–1279 on every chapter (icon + label tabs).
- **Frame heights** (W×H → height):

| Size | Frame height |
|---|---|
| 390×844 | 566 (T-site with tab row: 522) |
| 768×1024 | 716 (T-site: about 672) |
| 1024×768 | 574 |
| 1280×800 | 600 |
| 1920×1080 | 880 |

### Staged
- REQ-3119: chapter key `flat` now reads "Staged".
- Book pages keep "Your home" as the plan section title (CTO decision).

### VV Connect update
- **The site's side**: the site's `ready.features` may include `open-space`, `theme` and `no-chrome`. The Connected check saves them.
- **Update notice**: the model/tower box shows "Update available — tabs & theme" plus **Copy update** when any of the three is missing (OLIVE today).
- **Theme**: we send `{type:'theme', theme}` with our tokens. The accent is the VV red read from `.vv`. `fontCss` is `/api/home4/fonts.css`, served with CORS.
- **Room tabs**: tapping one sends `{type:'open', space}`.
- **T-site**: supports all three features. `?features=0` gives the old v1 site.

### TV (REQ-3094/3095/3128)
- The presenter's `state` is sent to `PUT /api/home4/{sid}/tv-state`, which accepts same-origin links only and keeps the latest one.
- The TV shows our TV bar, read-only room tabs and the themed site. It follows by `open` or by loading the link.
- No ♥, Notes, Zoom or staff controls on the TV.

### Kept frame + preload (REQ-3096/3097)
- The frame mounts when the meeting opens and is hidden, never unmounted, across chapters. One frame per meeting.
- "Open in Home" posts `open` to the kept frame instead of reloading it.

### Zoom (REQ-3112–3118)
- Sends a `capture` with no save and opens the shared viewer (± to 2×, up to 4×). Closing keeps the design.
- After 6 s with no reply: "Couldn't open zoom — try again · Ref …" plus Retry.
- Hidden when the site is not connected.
- For the TV, the picture is held in memory only (`PUT/DELETE /api/home4/{sid}/zoom`, TV reads `GET /api/public/tv/home-zoom?token=`). Nothing is stored.

### Other requirements
- **REQ-3098 Notes on Home**: step key `homesite` ("Home"). A note is filed under the matched flat space of the current site space, and shows on the Heart page room and in the Summary.
- **REQ-3099 COPY1**: tick "Home link + space matches". Copies model → model (spaces matched by name). Preview shows add / replace / skip. Batch Undo restores the target exactly.
- **REQ-3100 Most hearted looks**: `GET /api/home4/{models|towers}/{id}/top-looks`. Owner/Designer only (Consultant gets 403). Top 10, counts only, with a `test_only` flag for test sites.
- **REQ-3101 Preview**: preview tile plus "Open site" in a new tab.
- **REQ-3102 Frame refused**: the Connected check reads X-Frame-Options and CSP frame-ancestors.
  - Staff see "This site can't open inside the meeting — ask ChatGPT to allow it" on the model page and on the Home stage.
  - The TV gets no Home.
  - TEST-ONLY page that refuses frames: `/api/home1/tsite/deny`.
- **REQ-3103 Offline**: "No internet — Home needs a connection", then the site reopens when the connection is back.
- **REQ-3104**: staff-only hint "Not connected — ♥ will ask for a screenshot".
- **REQ-3106 Accessibility**: focus rings and reduced motion. Tab order: room tabs → Notes → Zoom → ♥ → Full screen.
- **REQ-3107 Refs**: frame timeout, capture failure and Zoom failure each get a Ref (`POST /api/home4/{sid}/problem`) that is findable in the Studio Error log. Save failure Refs come from H2.

## Tests (run serially with `-n 0`)

### Backend
- `test_tscheck_home4.py`: 10/10.
- home1 + home2 + home4 together: 48 passed.
- home3 + PDFX: 14 passed.
- COPY1 (3 files): 16 passed, 1 skipped.
- TV/live: live1/2/3 + p5_tv_fixes + meas1_tv, 17 passed.
- NOTE2 + NOTE2_api: 7 passed.

### Browser: `python e1_tests/home4_browser_check.py [name …] [--w=1024]`
| Check | What it covers |
|---|---|
| fullpage | 5 sizes × T-site and OLIVE |
| tv_follow | median about 0.3 s; reconnect |
| kept_frame | back to Home in about 0.07 s, design kept |
| home_notes | Notes on the Home step |
| model_page | preview, Open site, top looks, Copy update/instruction match the spec, Consultant can't see top looks |
| blocked | the frame-refusing site |
| zoom | Zoom at 390, 1024, 1280 |
| zoom_fail_and_hidden | no reply; not-connected site |
| offline_and_hint | offline message; not-connected hint |
| keyboard_and_motion | focus order, focus rings, reduced motion |
| refs | Refs in the Error log |
| old_site | `?features=0` path |
| header_1024 | one header row on 7 chapters at 1024 |

- home1 and home2 browser checks were updated for the new layout: our room tabs, header chapter tabs, and designs made on test-switch links are removed after the run.

### Known, not Home
- Going offline on Summary raises "Network Error" unhandled rejections from existing Summary fetches. The preview host's dev overlay shows them; the app keeps working.

## Pictures in `home4/`
- `inside_olive_{390,1024,1280}.png`, `inside_tsite_themed_{390,1024,1280}.png`
- `qa_{olive,tsite}_{390,768,1024,1280,1920}.png`
- `header_1024_{home,summary}.png`
- `tv_home_1920.png`, `tv_zoom_1920.png`, `zoom_viewer_{390,1024,1280}.png`
- `model_home_box.png`, `olive_room.png`, `olive_details.png`
- `fullpage_*` are from the superseded whole-page layout (feedback #1).
