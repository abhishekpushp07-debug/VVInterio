# TOUR1 journeys

- id: JRN-730
  steps: Owner opens Studio → Films & walkthroughs and finds "Marine · 2 BHK · A home in soft tones".
  expected: The entry shows provider chatgpt.site, "Plays inside VV", 9 view links, and "Plays for 0 flats".
- id: JRN-731
  steps: Owner opens the Marine entry and picks "Guided walk".
  expected: The hosted tour loads inside the VV page with `?view=walk&auto=1`, and the guided walk starts without leaving VV.
- id: JRN-732
  steps: Owner picks each of the other 8 views in turn (360° tour, Free walk, Measured plan, Furniture planner, 3D cutaway, Room gallery, Walkthrough film, Downloads).
  expected: Each loads its own URL inside the frame. No view shows a blank frame without "Open full screen" being offered.
- id: JRN-733
  steps: Owner opens "Atelier · Three Moods · 3 BHK film" and seeks to 2:00.
  expected: The film plays inside VV with a cover frame, and the seek resumes playback within 5 s.
- id: JRN-734
  steps: Compare every flat's resolved films and walkthroughs before and after the phase.
  expected: 0 flats changed. Pearl and the other existing walkthroughs still play where they did.
- id: JRN-735
  steps: Owner links the Marine entry to one tscheck flat type, opens Present for a tscheck flat of that type, then unlinks it.
  expected: While linked, the meeting shows the Marine walkthrough; after unlinking it is gone. The final state is identical to the start.
- id: JRN-736
  steps: Signed out (preview, Experience mode Marine, hosted link set), open /experience/marine.
  expected: The hosted tour shows inside the VV-branded page, with 9 view chips. No requests go to a mediaBase.
- id: JRN-737
  steps: In Studio → Website, clear the Hosted tour link, open /experience/marine, then restore the link.
  expected: The existing calm pending state shows. After restoring, the tour shows again.
- id: JRN-738
  steps: Enter `http://example.com` and then `https://user:pw@example.com` as the Hosted tour link.
  expected: Both are refused with "Use a full https link", and the saved value is unchanged.
- id: JRN-739
  steps: Set Experience mode Off (then restore Marine) and open /experience/marine signed out.
  expected: The normal public 404 shows while Off.
- id: JRN-740
  steps: Designer and signed-out user try to change the Hosted tour link through the API.
  expected: Designer 403, signed-out 401.
- id: JRN-741
  steps: Open the embedded tour page at 360×740 and 390×844.
  expected: 0 overlapping or off-screen controls, and every chip is at least 44 px tall.
- id: JRN-742
  steps: Run the add-only pack twice on a fresh database and once as an upgrade over a database with an Owner edit.
  expected: The first run adds the 2 entries, the second adds 0, and the Owner edit is kept.
