# HLINK1 journeys — Home chapter (web)

superseded (Owner 29 Dec: InDesign hidden from the meeting, Home takes its place): JRN-2145, JRN-2149, JRN-2150 (they hold only while the Owner switch "InDesign in meeting" is ON; see JRN-2249). JRN-2146 to JRN-2148 still hold for already-hearted boards in versions and books.

Fixtures (test-only):
- **T-site**: the builder's connected sample site following VV Connect v1, with synthetic pictures and 3 spaces named like the test model's spaces plus 1 unmatched space.
- **OLIVE**: the Owner's real link, not connected: `https://vv-interio-olive-colour-studio.groovyvole65536.chatgpt.site/`
- **Model A**: a test VV model with T-site as its Home link. **Model B**: a test VV model with the OLIVE link. **Model C**: a test VV model with no Home link.
- Families on flats of A, B and C, plus one no-flat meeting.

## Hide InDesign
- JRN-2247 · steps: open a meeting on a flat that has IND4 boards · expected: no "InDesign" chapter and no "World of Vibes"; a "Home" chapter sits where InDesign was (Model A/B flats).
- JRN-2248 · steps: compare IND4 boards, vibes, board hearts, versions and PDFs before and after the phase · expected: 0 changed; an earlier version with board hearts still shows them on the profile and in its book.
- JRN-2249 · steps: Owner turns "InDesign in meeting" ON in Live setup, then opens the meeting · expected: InDesign (Home ♥ + World of Vibes) is back as before, next to Home; turning it OFF hides it again.

## Home link on the model page
- JRN-2250 · steps: Owner opens Model A → Home link → pastes the T-site link → Save · expected: "Connected · 4 spaces" within 10 s; 3 spaces auto-matched to model spaces by name; 1 shows "Pick a space" with a dropdown.
- JRN-2251 · steps: change the unmatched space's dropdown to a model space · expected: saved; shows the new match after reload.
- JRN-2252 · steps: Owner pastes the OLIVE link on Model B → Save · expected: "Shows in the meeting, not connected yet — hearts will ask for a screenshot" with "Copy instruction".
- JRN-2253 · steps: tap "Copy instruction" · expected: clipboard holds the exact VV Connect instruction from requirement.md, starting "Please add "VV Connect" to this website"; toast "Instruction copied".
- JRN-2254 · steps: paste `vv-interio.site/home` (no https) · expected: refused with "Paste the full https:// link of the Home site"; nothing saved.
- JRN-2255 · steps: Edit the Home link to another https link → save; then Delete → "Delete Home link?" → confirm; toast Undo · expected: edit saves; delete removes Home from that model's meetings; Undo restores it; History can restore it for 30 days.
- JRN-2256 · steps: Consultant / Front desk tries to save or delete a Home link through the API · expected: 403; the link is unchanged.

## Home chapter
- JRN-2257 · steps: open a Model B (OLIVE) meeting → Home · expected: the OLIVE Colour Studio shows exactly as when opened on its own (rooms bar, picture, palettes); Palettes, Customise and Lock view all work; no double scrollbars at 1280, 1024 and 390.
- JRN-2258 · steps: open a Model A meeting → Home · expected: the T-site shows; its own heart, Saved and Copy link buttons are hidden; our ♥ shows "Heart this design" with the current space and look name.
- JRN-2259 · steps: open a Model C meeting, and the no-flat meeting · expected: no Home chapter; other chapters work as before.
- JRN-2260 · steps: tap full screen on Home, then Esc / close · expected: the site fills the screen and still works; close returns to the chapter.
- JRN-2261 · steps: point Model A at an https link that never loads · expected: after 15 s "Home is taking long to open" + Retry; other chapters still open.

## Heart the final design
- JRN-2262 · steps: in the T-site, switch to space 1, change colours (customise), tap ♥ · expected: within 6 s "Saved for <space>"; ♥ filled; Heart page lists the design under that space with the same picture as on screen (≥1000 px wide), look name, 4 colour chips and "Finishes (N)" listing every finish.
- JRN-2263 · steps: change one colour, tap ♥ again · expected: a second design is saved under the same space; both listed.
- JRN-2264 · steps: go back to the first design's exact state · expected: ♥ shows filled "Saved for <space>".
- JRN-2265 · steps: tap the filled ♥ → Add note "Use darker shade on wardrobe" → then on the second design tap filled ♥ → Remove · expected: the note shows under the first design on the Heart page; the second design is gone; Undo toast restores it.
- JRN-2266 · steps: heart a design in the unmatched T-site space (after un-setting its match) · expected: "Which space is this for?" with the flat's spaces; pick one → saved there; the next heart from that site space goes there without asking.
- JRN-2267 · steps: make T-site not reply to capture, tap ♥ · expected: after 6 s "Couldn't take this design — try again" + Retry; nothing added to the Heart page.
- JRN-2268 · steps: send a forged `design` / `state` message from another origin into the meeting page · expected: ignored; no heart created; ♥ label unchanged.
- JRN-2269 · steps: T-site replies with a non-image picture, or one over 8 MB · expected: refused with a Ref; nothing saved.
- JRN-2270 · steps: in the OLIVE (not connected) meeting tap ♥ → "Add screenshot of the final design" → pick a JPG, space "Living", name "Pistachio & Apricot" · expected: saved under Living with that picture and name; a HEIC or 30 MB file is refused with a plain reason.
- JRN-2271 · steps: check storage for a hearted Home design · expected: picture and swatches are object-storage files; the Mongo document holds only links/ids, no Base64.
- JRN-2272 · steps: open Summary · expected: hearted Home designs appear under their spaces with picture, name and colours; no prices anywhere on Home or Summary.

## Confirm, version, book
- JRN-2273 · steps: after hearting, open Heart → Confirm · expected: "Confirm · version N+1" → confirmed; the version holds the Home designs with their own picture copies.
- JRN-2274 · steps: after confirming, add a note to a Home design (or remove one) · expected: Confirm shows "Confirm · version N+2" again.
- JRN-2275 · steps: profile → Confirmed selections → Create PDF (design book) · expected: that room's hero is the latest hearted Home design; the room section shows its look name, colour chips and finishes; the Colours & materials page lists them; the note is printed.
- JRN-2276 · steps: force the classic book and the plain summary fallback · expected: both list the Home designs by space and name.
- JRN-2277 · steps: delete the Model A Home link after confirming · expected: the confirmed version and the PDF already made still show the Home designs and pictures (0 bytes changed).
- JRN-2278 · steps: on the Heart page tap "Open in Home" on a hearted design · expected: Home opens with the site showing that exact design.

## TV
- JRN-2279 · steps: pair a TV, open Home, change the space and colours on the presenter · expected: within 2 s the TV shows the same site on the same design; no ♥, note or staff controls on the TV.
