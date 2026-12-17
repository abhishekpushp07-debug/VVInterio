# APP1 journeys

- id: JRN-790
  steps: Consultant opens the app, signs in with consultant@vvinterio.test, then closes and reopens the app.
  expected: The Families list shows and the session is kept.
- id: JRN-791
  steps: Sign in with a wrong password.
  expected: "Email or password is not right". There is no hint about which one is wrong.
- id: JRN-792
  steps: Search the Families list for "C-1102" and then for a family name.
  expected: Matching families show. Tapping one opens its profile.
- id: JRN-793
  steps: Consultant opens a family profile.
  expected: Home/rooms, Measurements, Documents, Timeline, Deal, Payments and the Quotation summary show, with the same totals as the web.
- id: JRN-794
  steps: Designer and Front desk open the same family.
  expected: No ₹ figures, receipt numbers or quotation appear anywhere.
- id: JRN-795
  steps: Consultant adds a measurement on a tscheck family for 2 rooms in ft-in, with 1 photo.
  expected: The measurement is saved and appears on the web family profile with the photo.
- id: JRN-796
  steps: Consultant adds a meeting note.
  expected: The note appears on the family Timeline, on both app and web.
- id: JRN-797
  steps: Consultant taps Present and moves through the six chapters, then Designs → Room by room with Spacing on.
  expected: All six chapters open. Status words show. No prices appear anywhere.
- id: JRN-798
  steps: Open Films & walkthroughs for a flat linked to Pearl, and play the Atelier film from the library.
  expected: The walkthrough loads in the in-app web view. The film plays and seeks.
- id: JRN-799
  steps: Tap "Share with the family".
  expected: A share link is created (the same one the web shows) and the WhatsApp hand-off opens with the link.
- id: JRN-800
  steps: Turn off the network while editing a measurement and tap Save.
  expected: "You're offline — changes are not saved" shows, and the typed values stay.
- id: JRN-801
  steps: Check every screen at 360×740.
  expected: 0 controls under 44 px or overlapping, and no green UI chrome.
