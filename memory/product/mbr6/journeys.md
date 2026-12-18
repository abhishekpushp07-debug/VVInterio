# MBR6 journeys

- id: JRN-1160
  steps: Open any approved room board from WoA → Inspiration boards at full size.
  expected: Every picture passes the checklist (right room, Indian apartment incl. window view, no heaters/brick/lofts/people/text/logos/hotel).
- id: JRN-1161
  steps: Open a board that was fixed in MBR6 and its change log.
  expected: The flawed picture is replaced by a reviewed AI photo of the same room and palette; the log shows old/new picture, reason and render ids; Restore is available.
- id: JRN-1162
  steps: Open the Held list.
  expected: Boards that couldn't be made truthful are there with their needs; the 11 earlier held boards are either approved (after tester pass) or still listed with needs.
- id: JRN-1163
  steps: Scan approved room boards via API.
  expected: No picture is on more than 3 approved boards.
- id: JRN-1164
  steps: Check ledger and switches.
  expected: mbr6_image ≤ ₹800; mbr6 OFF; vibe2/vibe3/mbr3–5 OFF and unchanged.
- id: JRN-1165
  steps: Open a frozen selection PDF, the BOOK1 fixture book, and a family Present that uses a changed board.
  expected: Frozen PDF unchanged; Present and book show the new board render; no prices.
- id: JRN-1166
  steps: Open a vibe board whose source room board changed.
  expected: It is hidden until re-checked, or visible with the new source pictures after a tester pass.
