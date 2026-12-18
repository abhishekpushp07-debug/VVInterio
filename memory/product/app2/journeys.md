# APP2a journeys

superseded: [] — APP1's six-chapter Present journey is extended with Inspiration, not removed; chapter order now matches REQ-1500.

- id: JRN-1100
  steps: Consultant signs in on the phone app, opens a test family, taps Present.
  expected: Chapters read Welcome · Your home · Designs · Inspiration · Colours · Choose items · Summary.
- id: JRN-1101
  steps: Tap Inspiration → Specific for a flat that has Specific pictures from its project, tower and flat.
  expected: Pictures grouped by room then category; each shows its provenance ("From this flat", "From tower …", "From project …"); no prices.
- id: JRN-1102
  steps: Tap Inspirational, switch All / Boards / Pictures, filter Room = Kitchen.
  expected: Only kitchen items show; cards say generic sources like "From another VV home", never another flat's name; first 6 thumbnails visible within 3 s.
- id: JRN-1103
  steps: Tap World of Aesthetics, filter a room, open a board.
  expected: Inspiration boards for that room; viewer opens full screen with swipe and pinch-zoom; MB-099 shows "See the whole home", MB-206 does not.
- id: JRN-1104
  steps: Heart one Specific picture, one pool picture and one board in the app; open the same family's Summary on the web.
  expected: All three hearts appear in the web Summary/book on the right room page or "Inspirations you loved".
- id: JRN-1105
  steps: Heart an item while offline (or with the save request failing).
  expected: "Couldn't save — try again" shows; the heart stays empty; nothing is saved.
- id: JRN-1106
  steps: Open Summary.
  expected: "Your beautiful home as imagined" book opens on the cover; swipe moves pages; page dots update; List view toggle works; no ₹ anywhere.
- id: JRN-1107
  steps: Make the book request fail, then let it succeed and tap Try again.
  expected: "Your book is taking a moment" with "Try again" and "See the list"; after retry the book shows.
- id: JRN-1108
  steps: Tap "Share the book", then "Download PDF".
  expected: A share link is created and a WhatsApp link with it opens; the PDF opens in the viewer/share sheet (real-phone hand-off is human-checked).
- id: JRN-1109
  steps: In Present → Designs open a Luxe design, then a Minimal design.
  expected: The Luxe design shows a "Home vibe" card; tapping it opens the tall poster full screen with scroll, zoom and credits; a design with no approved match shows no Home vibe card.
- id: JRN-1110
  steps: Designer opens Site photos → a project → tower → flat, takes/picks 3 photos, sets category Wardrobe, room Master bedroom, uploads.
  expected: "3 photos added to <flat>" shows; the 3 appear in the flat's Specific list, and on the web flat page, with category and room set.
- id: JRN-1111
  steps: Designer adds 2 photos to a tower.
  expected: They appear in that tower's flats' Specific tab with "From tower …".
- id: JRN-1112
  steps: Upload 5 photos with the network failing midway, then tap Retry.
  expected: Unsent photos are kept with Retry; after retry exactly 5 photos exist for that place — none lost, none duplicated.
- id: JRN-1113
  steps: Pick a HEIC/large photo from the gallery and upload.
  expected: Upload succeeds as JPEG with long edge ≤ 3000 px; no "save it as JPG" refusal. (interpreted)
- id: JRN-1114
  steps: Consultant and Front desk open Site photos.
  expected: Read-only with "Only Owner or Designer can add photos"; no add button.
- id: JRN-1118
  steps: Estimator and Publisher open the app menu.
  expected: No Site photos entry; no error banner anywhere. (interpreted)
- id: JRN-1115
  steps: Refuse camera permission when adding a site photo.
  expected: The gallery is offered with a note on how to allow the camera.
- id: JRN-1116
  steps: Designer and Front desk walk Present, Inspiration, book, Home vibe and a family page.
  expected: No money figure or ₹ anywhere for them; Consultant's family page still shows money as in APP1.
- id: JRN-1117
  steps: Check the web Present, Specific panels and book after the mobile work.
  expected: Web behaviour unchanged; all controls ≥ 44×44 px at 360×740 in the app.
