# MBR4 journeys

- id: JRN-880
  steps: Open a newly rendered board.
  expected: The footer reads "MB-xxx" once.
- id: JRN-881
  steps: Look at MB-287 on the Held or Review tab.
  expected: It renders, and the failed renders list is empty.
- id: JRN-882
  steps: Open the Held tab.
  expected: The spend shows ₹x of ₹1,500 (x ≤ 1,500) and fewer held boards than 69.
- id: JRN-883
  steps: Check newly approved boards by eye.
  expected: The main photo is the named room, the title fits the room, and kids boards show children's rooms. Every AI slot is credited "AI-made picture · VV Interio".
- id: JRN-884
  steps: Open the meeting posters for the test family.
  expected: The count is 385 + newly approved, all approved.
- id: JRN-885
  steps: Check the paid switches and the test ledger.
  expected: mbr3/mbr4 are OFF, and tests made 0 paid calls.
