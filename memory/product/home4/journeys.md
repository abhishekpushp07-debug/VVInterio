# HOME · Phase H4 journeys

Delivers JRN-2279 from the master journeys ([../hlink1/journeys.md](../hlink1/journeys.md)) and closes JRN-2277. Fixtures: [../home3/tester_facts.md](../home3/tester_facts.md).

## H3 closure
- JRN-2302 · steps: on a test-only model, confirm a family with Home designs and make its PDF; delete the model's Home link; then Undo · expected: the version record and PDF bytes are identical after the delete and after the Undo.
- JRN-2303 · steps: build the design book for the Model B family holding the real OLIVE capture, and view the room page PNG · expected: the OLIVE picture is the room hero, whole and sharp; chips and finishes match the capture.

## TV and speed
- JRN-2304 · steps: pair a TV, open Home, change the space, look and a colour on the presenter 10 times · expected: each time the TV shows the same design within 2 s (must ≤3 s); no ♥, notes, hints or staff controls on the TV.
- JRN-2305 · steps: drop the TV's connection for 10 s, then restore it · expected: the TV reconnects and shows the presenter's latest Home design.
- JRN-2306 · steps: on Home, customise colours, go to Summary, come back to Home · expected: Home shows at once (≤1 s) with the customised colours still on screen; no reload.
- JRN-2307 · steps: open a meeting with a Home link, wait on Welcome for 5 s, then tap Home · expected: the site is already loaded.

## Presenter polish
- JRN-2308 · steps: on Home, tap Notes → add "Wardrobe handles in brass" while on the site's Master bedroom · expected: the note files under the matched flat space; "Notes · 1"; it shows on the Heart page and in the Summary.
- JRN-2309 · steps: Copy → from Model B to a test model, choose Home link → preview → Replace → Undo · expected: the target gets the same link and space matches; Undo restores the target's previous state; source unchanged.
- JRN-2310 · steps: Owner opens the Model B page · expected: "Most hearted looks" lists look names with counts, no family names; Designer sees it, Consultant does not get it from the API (403).
- JRN-2311 · steps: open the model page Home link box · expected: a small preview tile of the site plus "Open site" opening it in a new tab.
- JRN-2312 · steps: point a test model at a test-only URL that sends X-Frame-Options: DENY, then open its meeting · expected: staff see "This site can't open inside the meeting — ask ChatGPT to allow it"; the family/TV view has no Home.
- JRN-2313 · steps: set the browser offline on Home · expected: "No internet — Home needs a connection"; Summary and other cached chapters still open.
- JRN-2314 · steps: open a not-connected test site's meeting · expected: staff see "Not connected — ♥ will ask for a screenshot"; the TV doesn't.
- JRN-2315 · steps: a family with a 40-character name at 1024 on Home · expected: the name shows in full (two lines allowed); frame ≥600 px.
- JRN-2316 · steps: keyboard only: Tab to ♥, full screen and Notes; Esc closes sheets; reduced motion on · expected: all reachable with visible focus; labels read correctly; no animations with reduced motion.
- JRN-2317 · steps: screenshots at 390 / 768 / 1024 / 1280 / 1920 for T-site and OLIVE · expected: 0 overlaps, cuts or double scrolls; frame ≥600 px at 1024.
- JRN-2318 · steps: trigger a frame timeout, a capture failure and a save failure · expected: each shows a Ref; each Ref is findable in the Studio Error log.

## Owner feedback: whole page + horizontal tabs (do first)
- JRN-2319 · steps: open Home at 390, 768, 1024, 1280 and 1920 · expected: the site runs edge to edge and fills the height below one slim bar (≤52 px); no window card, border or margins; other meeting chrome folded; scrolling down moves through the site like a page; leaving Home brings the normal meeting chrome back.
- JRN-2320 · steps: open OLIVE Home at 1024 × 768 (tablet) and 1280 · expected: the frame is ≥771 px wide, so OLIVE shows its horizontal room tabs, not the "Room" dropdown.
- JRN-2321 · steps: model page → Copy instruction · expected: the copied text includes point 6 (horizontal tabs when framed, never the dropdown) and matches the master spec exactly.

## Owner feedback #2: Zoom
- JRN-2322 · steps: on connected OLIVE / T-site Home, customise a colour, tap Zoom · expected: the viewer opens on exactly the design on screen at fit-to-screen; pinch, wheel, ± and double tap zoom up to 4×; drag pans.
- JRN-2323 · steps: close the viewer with X, then reopen it and close with Esc · expected: back on the same design in the site, customised colours kept; nothing added to the Heart page; no file stored.
- JRN-2324 · steps: T-site in no-reply mode → Zoom · expected: after 6 s "Couldn't open zoom — try again" + Retry.
- JRN-2325 · steps: open a not-connected site's Home · expected: no Zoom button; Full screen still there.
- JRN-2326 · steps: with a paired TV, open Zoom on the presenter, then close it · expected: the TV shows the same big picture within 2 s, and returns to the site when closed.
- JRN-2327 · steps: Zoom at 390, 1024 and 1280 · expected: the Zoom button sits in the slim bar without pushing ♥ or Full screen off-screen (icon-only at 390); no overlap with the site.

## Owner feedback #3: Staged, inside the module, our theme
superseded: JRN-2319 (chrome folding part only) and JRN-2321 (point 6 text) are replaced by the journeys below.
- JRN-2328 · steps: open any meeting with Home · expected: the chapter tabs read "… Staged … Home …"; "Your home" appears nowhere on the web; deep link ?chapter=<old key> still opens Staged.
- JRN-2329 · steps: switch between Staged, Home, Heart and Summary at 390 / 1024 / 1280 · expected: Home shows the same top bar, chapter tabs and family header as the others, with Home highlighted among the tabs; below them the site runs edge to edge to the bottom; no "Chapters" menu replacing the tabs.
- JRN-2330 · steps: T-site with features (open-space, theme, no-chrome) → Home · expected: our horizontal room tabs show in Home's sub-bar in our theme; tapping one switches the site's room within 1 s; the active tab follows the site; the site shows no brand header or room tabs of its own; its buttons and panels use our colours and fonts; pictures and palette colours unchanged.
- JRN-2331 · steps: T-site without features (and today's OLIVE) → Home · expected: no room tabs of ours; the site's own room navigation works; ♥, Zoom, Notes and Full screen sit in the sub-bar.
- JRN-2332 · steps: Owner opens the Olive tower / Model B Home link box · expected: "Connected · 6 spaces · Update available — tabs & theme" with Copy update; the clipboard holds the exact update text; Copy instruction holds the full text from the master spec.
- JRN-2333 · steps: paired TV on Home with the featured T-site · expected: the TV shows our chrome, read-only room tabs and the themed site; following, zoom and reconnect still work.
- JRN-2334 · steps: re-run the H4 ♥ / Zoom / TV / kept-frame checks on the new layout · expected: all pass; no overlap; frame fills the height under the chrome at every size.
