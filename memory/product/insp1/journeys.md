# INSP1 journeys

- id: JRN-890
  steps: Owner opens World of Aesthetics from the sidebar and taps "Inspiration boards".
  expected: The WoA menu bar stays visible. The Room boards tab shows poster images with a count of 415.
- id: JRN-891
  steps: Filter Room = Kids room, then Style = Japandi, then Level = Minimal.
  expected: Each step narrows the gallery and updates the count. Every shown board matches all chosen filters.
- id: JRN-892
  steps: Search "Pondy" or "Jaipur".
  expected: Boards whose style or title matches are shown.
- id: JRN-893
  steps: Open a board, zoom, then press Next and Previous.
  expected: The full-screen poster shows the style, room, level, palette, story and credits. Next and Previous stay within the filter.
- id: JRN-894
  steps: Heart a board for a tscheck family.
  expected: It appears in that family's WoA favourites.
- id: JRN-895
  steps: Open the Colours tab.
  expected: The old swatch cards show unchanged.
- id: JRN-896
  steps: Open the Home vibe tab.
  expected: It says "Coming soon".
- id: JRN-897
  steps: As Owner and as Designer, look at the sidebar under Design.
  expected: "Board library" is listed and opens /studio/board-library.
- id: JRN-898
  steps: Open Present → Colours for the test family, and open the board library.
  expected: Both are unchanged (415 posters in the meeting).
- id: JRN-899
  steps: Check that no rejected, held or draft board appears in the gallery under any filter.
  expected: 0 such boards.
- id: JRN-900
  steps: Consultant opens Present for the test family and taps Inspiration in the top bar from the Your home chapter, then from Designs.
  expected: The gallery opens inside the meeting, filtered to the family's rooms and style. "Show all" clears the filter. No prices show.
- id: JRN-901
  steps: Inside Present, heart two boards, then open Summary.
  expected: Both boards are in the family's favourites and the Summary.
- id: JRN-902
  steps: With the TV mirror on, open a board in Present.
  expected: The TV shows the board full-screen, with no Move, Report or filter controls.
- id: JRN-903
  steps: Owner opens a tscheck board in the gallery, taps Move to… → Study, then Undo.
  expected: After the move, the board lists under Study, and the history shows old→new, who and when. After Undo, it is back under its original room.
- id: JRN-904
  steps: Owner moves a picture card used in designs.
  expected: The list of places it is used and "Move anyway?" appear. After confirming, only the label changes and the placements are unchanged.
- id: JRN-905
  steps: Consultant taps "Wrong room? Tell the studio" on a board and suggests Kids room.
  expected: The report appears in the Owner's Reported cards. The Owner taps Move, the board moves, and the report closes.
- id: JRN-906
  steps: Designer moves a board. Consultant, Front desk and a signed-out user try the move API.
  expected: The Designer's move succeeds. Consultant and Front desk get 403. Signed-out gets 401.
- id: JRN-907
  steps: Owner opens Board library → Recently moved.
  expected: The moves from this test are listed with Undo.
