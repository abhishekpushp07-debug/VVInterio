# HOME · Phase H4 — TV and presenter polish

Phase version: home4-v1 · Programme: [../plan_home.md](../plan_home.md) (H4 pockets 1–25) · Master spec: [../hlink1/requirement.md](../hlink1/requirement.md) · H3 delivered (iteration_100 report: 9 passed; coverage gaps carried below).

## Goal
- The paired TV follows the Home design the presenter is on.
- Home feels instant and never reloads between chapters.
- Notes work on the Home step.
- Home links copy between models.
- The Owner can see which looks families heart most.
- The presenter screen is polished at every size.

## In scope
REQ-3069 and REQ-3070 from the master spec, plus the new items below.

## H3 closure (first pockets)
- REQ-3092 [always] The system shall keep an already-confirmed version and its PDF byte-identical when the model's Home link is deleted, and again after Undo. A test on a test-only model must prove this. (JRN-2277 gap)
- REQ-3093 [always] The design book shall render the real OLIVE capture as the room hero, sharp and uncropped. The builder renders it to PNG for review. (gap)

## New in H4
- REQ-3094 [event] When the presenter's Home site sends `state`, the system shall open the same `link` on the paired TV (via `open`, else by loading the link) within 2 s.
- REQ-3095 [unwanted] If the TV loses its connection, then the system shall reconnect and show the presenter's latest Home design. (interpreted)
- REQ-3096 [always] The system shall keep the Home frame alive across chapter switches in one meeting: no reload, and the design on screen is kept.
- REQ-3097 [always] The system shall preload the Home site in the background when a meeting with a Home link opens. (Q-3032)
- REQ-3098 [always] The system shall show the NOTE2 "Notes · N" control on the Home step; a note made there files under the current site space's matched flat space. (interpreted)
- REQ-3099 [always] The system shall let COPY1 copy a model's own Home link and its space matches to another model, with preview, Skip/Replace and Undo for 30 days.
- REQ-3100 [always] The system shall show the Owner, on the model page (and tower page), "Most hearted looks": the top 10 look names with heart counts across families. Counts only, no family names. (Spark, interpreted)
- REQ-3101 [always] The system shall show a small preview tile of the site on the model/tower Home link box with "Open site". (interpreted)
- REQ-3102 [unwanted] If a site refuses to be framed, then the system shall show "This site can't open inside the meeting — ask ChatGPT to allow it" to staff only, and hide Home from the family view. (interpreted)
- REQ-3103 [state] While the presenter is offline, the system shall show "No internet — Home needs a connection" on the Home stage, and other chapters keep working.
- REQ-3104 [state] While a site is not connected, the system shall show staff a small hint "Not connected — ♥ will ask for a screenshot" on the Home stage, hidden on the TV.
- REQ-3105 [always] The system shall show a long family name in the folded 1024 bar on Home in full, on two lines if needed, without pushing the frame below 600 px.
- REQ-3106 [always] The system shall give the Home ♥, full screen and notes controls keyboard focus, Esc handling, accessible labels and reduced-motion behaviour.
- REQ-3107 [always] The system shall record Home errors (frame timeout, capture failure, save failure) with Refs in the Studio Error log.

## Owner feedback 29 Dec (TOP PRIORITY, do first)
"Player is very small; it should feel like the whole page, not a window. I will scroll the page downwards. The space selection is in a bracket (a dropdown); it should be horizontal tabs."
- REQ-3108 [always] The system shall show Home as a whole page, not a window, at every size:
  - the site runs edge to edge across the full width, with no card, border, rounded window, padding or margins
  - it fills the full height below one slim bar of about 44–52 px
  - the slim bar holds chapter switch, title, ♥, notes and full screen
  - the meeting's other chrome (chapter rail/tabs, family header rows) folds away while Home is open and comes back on leaving Home
  - scrolling down scrolls the site naturally, as if it were the page
- REQ-3109 [always] The system shall make the frame at least 771 px wide wherever the screen allows (tablet/laptop), so the site shows its own horizontal room tabs. (The OLIVE site switches to a "Room" dropdown at ≤770 px.)
- REQ-3110 [always] The system shall add point 6 to the VV Connect instruction: when framed, always show the rooms as horizontal tabs in one row at every width, scrolling sideways on small screens, and never the "Room" dropdown. The master spec text has been updated, and it must stay one constant.
- REQ-3111 [state] While a connected site's frame is 770 px or narrower and the site still shows its dropdown (the Owner has not applied point 6 yet), the system shall show nothing extra over the site. (interpreted: phones get horizontal tabs once the Owner pastes point 6)
- Must not break: ♥ never overlaps site controls; Q-3039 sizes; TV view; Esc/full screen; frame ≥600 px at 1024 is superseded by "fills the height below the slim bar".

## Owner feedback 29 Dec #2: "Zoom button dalna hoga taki bada karke dekh sake" (PRIORITY, after the whole-page pocket)
- REQ-3112 [state] While a connected site is on Home, the system shall show a "Zoom" button in the slim bar next to ♥.
- REQ-3113 [event] When Zoom is tapped, the system shall `capture` the design on screen and open the picture in the shared full-screen viewer, with pinch, wheel, ± buttons, double tap and drag to pan, starting at fit-to-screen.
- REQ-3114 [event] When the viewer is closed (X / Esc / back), the system shall return to the same design in the site, unchanged.
- REQ-3115 [unwanted] If capture fails within 6 s, then the system shall show "Couldn't open zoom — try again" with Retry.
- REQ-3116 [state] While a site is not connected, the system shall hide Zoom. (interpreted)
- REQ-3117 [event] When the presenter opens or closes Zoom, the system shall open or close the same big picture on the paired TV. (interpreted; zoom level need not sync)
- REQ-3118 [always] The system shall not store anything when Zoom is used: no heart, no file kept. A temporary in-memory picture is fine.
- Note: the site's pictures are about 712 px wide (its own source), so very deep zoom looks soft. Allow up to 4×. Sharper zoom would need bigger pictures from the Owner's site.

## Owner feedback 29 Dec #3 (PRIORITY): "Rename Your home to Staged. Home takes you to a new website, it isn't inside the presentation. The theme must be our presentation module's, and Home must work inside the module like the other tabs."
This supersedes the chrome-folding part of REQ-3108, and REQ-3110/3111 (point 6 about horizontal site tabs).
- REQ-3119 [always] The system shall label the existing "Your home" chapter "Staged" everywhere on the web (chapter tabs, TV, Studio/Live setup chapter lists, deep links, profile/summary mentions). Its key and behaviour stay unchanged. (Phone app follows in H5.)
- REQ-3120 [always] The system shall show the Home chapter with exactly the same meeting chrome as every other chapter: the same top bar, the same chapter tabs with Home among them, the same family header. No folding, and no "Chapters" menu replacing the tabs.
- REQ-3121 [always] The system shall show the site below that chrome edge to edge, filling the remaining height, with no card, border or margin.
- REQ-3122 [always] The system shall place ♥, Zoom, Notes and Full screen in Home's own sub-bar, styled like the other chapters' sub-tab bars (e.g. the old InDesign Home ♥ / World of Vibes tab bar).
- REQ-3123 [state] While the site reports `open-space`, the system shall show OUR horizontal room tabs in that sub-bar, in our theme. It builds them from `ready.spaces`, marks the active one from `state.space`, sends `{type:'open', space}` on tap, and scrolls sideways on phones.
- REQ-3124 [state] While the site does not report `open-space`, the system shall show no room tabs of its own, and the site's own room navigation stays. (Today's OLIVE until the Owner pastes the update.)
- REQ-3125 [event] When a site reports `theme`, the system shall send `{type:'theme', theme}` with our presentation's real tokens: paper, surface, ink, muted, line, accent, accentText, radius, and our text and heading font names. It also sends `fontCss`, a CORS-enabled stylesheet our backend serves for those fonts.
- REQ-3126 [state] While the site reports `no-chrome`, the system shall rely on the site to hide its own top bar and room tabs. The site's brand header must not show inside Home.
- REQ-3127 [always] The system shall, on the model/tower Home link box, show "Connected · N spaces" plus, when a connected site lacks any of `open-space`, `theme` or `no-chrome`, "Update available — tabs & theme" with **Copy update**. Copy update copies the exact update text in the master spec; Copy instruction copies the full instruction. Both texts are constants.
- REQ-3128 [always] The system shall show the same Home look on the TV: our chrome in TV style, our room tabs as read-only, and the themed site.
- Must not break: capture/♥, Zoom, TV follow, the kept frame/preload, notes, Q-3039 sizes, and frozen versions/books.

## Quality
- Q-3037 Tag: TV.Speed.Home · Scale: seconds from a presenter design change to the TV showing it · Meter: browser check with a paired TV, 10 changes, median · Must: 3 · Plan: 2
- Q-3038 Tag: Home.Speed.Return · Scale: seconds to show Home again after visiting another chapter · Meter: browser check, 5 trials · Must: 1 · Plan: 0.3 (no reload)
- Q-3039 Tag: Home.Look.Sizes · Scale: layout faults (overlap, cut, double scroll, frame < 600 px at 1024) at 390 / 768 / 1024 / 1280 / 1920 · Meter: screenshots · Must: 0 · Plan: 0
