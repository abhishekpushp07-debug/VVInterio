# MBR2 journeys

- id: JRN-750
  steps: Owner opens Studio → Board library → Held.
  expected: The tab lists the held boards (243 at the start) with code, style, room focus, "Still needs" counts, and a per-style summary at the top.
- id: JRN-751
  steps: Owner opens a held board's row.
  expected: Each need reads as count + kind, for example "1 hero photo · Kids room · Japandi". No row says only "held".
- id: JRN-752
  steps: Owner looks for the 3 failed renders.
  expected: They are listed with a plain-words error.
- id: JRN-753
  steps: Owner opens a re-rendered former edge-cut reject.
  expected: The photos sit fully inside the poster frame, and the board is a fresh draft awaiting review.
- id: JRN-754
  steps: Open the credits of any newly approved board.
  expected: Every slot names author, source (Pixabay / Unsplash / Openverse / Wikimedia / VV) and licence. No Pinterest or Google source appears anywhere.
- id: JRN-755
  steps: In Present → Colours / Mood posters for the test family.
  expected: The approved count = 210 + newly approved. No held, rejected or unreviewed board code appears.
- id: JRN-756
  steps: Count hero photo reuse across all approved boards.
  expected: No hero photo is used in more than 3 boards.
- id: JRN-757
  steps: Designer tries to approve a rescued board; signed-out user calls the held list API.
  expected: Designer 403; signed-out 401.
- id: JRN-758
  steps: Run pack v7 on a fresh database twice, and as an upgrade over v6 with an Owner edit.
  expected: The first run adds the new approvals only, the second adds 0, and the Owner edit is kept.
- id: JRN-759
  steps: Compare the 210 approved and the 163 non-library boards before and after, and check ai_calls.
  expected: 0 changed; ai_calls unchanged.
