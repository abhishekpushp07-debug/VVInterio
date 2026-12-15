# FM1 — Films & walkthroughs hub · report (Dec 15 2026)

Independent test: /app/test_reports/iteration_52.json — backend 18/18 FM1 (tests/test_fm1_media.py) + 23/23 PRES1 regression, frontend all requested flows pass at 1440 / 390 / TV. Minor notes fixed afterwards (below); FM1 suite re-run 18/18.

## Built
- One media library: PRES1 YouTube films (unchanged) + new `tours` (Walkthrough / 360 tour / Video) from any https link. Provider detection: YouTube, Vimeo, chatgpt.site, Matterport, Kuula, Google Drive, Other. Title from og:title / <title>. Cover from og:image, or a Chromium screenshot when the preview renderer is present.
- Embed check on save and on "Check link": X-Frame-Options, CSP frame-ancestors, frame-busting script (actual top/parent.location escapes) → "Plays inside VV" / "This site blocks playing inside other apps — it will open full screen". Trusted players (Matterport / Vimeo / Drive / Kuula share links) are not marked broken by bot walls (401/403/429). Only public hosts are fetched.
- "Films & walkthroughs" panel (`components/fm1/MediaPanel.jsx`) on: flat-type detail (Flat-type library), the add-flats step (for the picked flat type + a per-new-flat override), every flat row in Masters (sheet, single-flat override). It lists every item with a tick per level (Minimal / Modern / Luxe / General) and "Plays for N flats". Pasting a link + Save adds it to the library and links it in one step (3 taps).
- Most-specific-wins (flat → flat type → tower → project) for walkthroughs (`fm1.tours_for_unit`), the same rule as PRES1 films.
- Meeting → Your flat: "Walk through your home". The tour plays in a VV glass frame, full width, no address bar, no new tab. Level tabs appear when more than one level is linked. Room chips switch the tour in the same player. Full screen keeps the same iframe (the tour keeps its place) and shows a VV "Back to meeting" control. "Show on TV" / "Take off TV" shows the note "TV shows its own copy — move it there". Blocked tours, and tours not loaded after 12 s, show a glass "Open full screen" card. Nothing is rendered when a flat has no walkthrough.
- TV: full-screen tour with title (and room), built from the library id only.
- iframe: sandbox="allow-scripts allow-same-origin", allow="fullscreen; gyroscope; accelerometer; xr-spatial-tracking; autoplay", referrerpolicy=no-referrer. The frame address is only the tour's own link; family data never goes in it.
- Hub page /films-walkthroughs (nav "Films & walkthroughs"):
  - Library with title edit, room links (Living → ?room=1 is stored as a full link), Check link and Archive.
  - "Broken links" tab: daily check started by the first staff visit after 24 h (no boot step, no scheduler), plus "Check all now".
  - "Opens & minutes" tab: opens and minutes per walkthrough and video; the player reports every 30 s while visible.
- Real example: the Owner's tour "VV Interio - Pearl" (chatgpt.site, Plays inside VV, cover captured) is linked General to OWNER-3BHK and plays for 6 flats. Measured: first frame 1.17 s from opening Your flat.

## Evidence (this folder)
- yourflat_1440.jpg
- yourflat_390.jpg
- fullscreen_1440.jpg
- tv_tour_1920.jpg
- flat_type_panel_1440.jpg
- hub_1440.jpg

## Deploy-safety
- No boot step changes. No requirements changes. No production pack change.
- New collections: `tours`, `tour_links`, `fm1_meta`.
- PRES1 `films` / `film_links` keep their shape; FM1 only adds the optional fields `watch_seconds` and `health`.
- `yarn build` passes; /api/health and /api/openapi.json return 200. Zero paid AI.

## Deviations / notes
- A site that blocks embedding cannot be shown inside any app. The full-screen VV view then shows a glass card explaining this, rather than opening a new tab.
- The Owner's tour link exists in preview only. In production the Owner pastes it on OWNER-3BHK (3 taps); it is not shipped in the production pack, to keep boot unchanged.
- Auto-cover screenshots need the preview Chromium. In production, covers come from og:image, otherwise an icon is shown.
- Open counts are counted each time the player mounts, so switching level tabs counts again.
- Pre-existing, unrelated failure: tests/test_vv_phase10a_films.py::test_x1005 (look-film MP4 outdated check).
- MB23 stays as drafts: 332 boards, hidden, never in meetings.

## Update: Owner's tour facts (Dec 15, after root inspection)
- iframe: sandbox="allow-scripts allow-same-origin" with no allow-popups / allow-top-navigation; allow="fullscreen; gyroscope; accelerometer; xr-spatial-tracking; autoplay".
  - Verified: clicking the tour's own "PDF" plan link inside VV opens nothing. Pages stayed at 1 and our URL was unchanged. Our Plans section covers the 2D plan.
- Room chips auto-detected for chatgpt.site tours, on save and on "Check link" when no rooms are set. They come from the tour's `rooms=[…]` JSON in the page or its same-site scripts, mapped to ?room=1..N (1-based, matching the tour's `parseInt(params.get('room'))`).
  - Owner's tour: 13 rooms detected (Living, Dining, Grand, Bedroom 1, Lobby, Kitchen, Common bath, Bedroom 2, Juliet, Bath 2, Bedroom 3, South, Bath 3).
  - If nothing is found, staff add room links by hand.
- Real screenshots:
  - Meeting: meeting_tour_1440.jpg, meeting_room_chip_kitchen_1440.jpg (iframe → ?room=6), meeting_tour_390.jpg, meeting_tour_fullscreen_390.jpg.
  - TV: tv_tour_living_1920.jpg (Show on TV with room Living → ?room=1).
  - Views inside VV full screen: view_pano_1440.jpg, view_walk_1440.jpg, view_plan_1440.jpg, view_model_1440.jpg, view_video_1440.jpg, view_gallery_1440.jpg.
- "Back to meeting" returns to the scroll position the page had when Full screen was pressed.
