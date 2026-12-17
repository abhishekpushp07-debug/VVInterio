# FOL2 journeys

- id: JRN-860
  steps: Consultant taps Add note on a tscheck follow-up card, picks "Called – no answer" and saves.
  expected: The card shows "Called – no answer · <consultant> · <time IST>". History (1). The family Timeline has a "Follow-up: Called – no answer" line.
- id: JRN-861
  steps: Owner opens the same panel.
  expected: The same note and history are visible, so the desk is in sync.
- id: JRN-862
  steps: Consultant adds "Call back on…" with Friday's date.
  expected: The card leaves its group and appears under "Waiting for call-back" with the Friday date.
- id: JRN-863
  steps: Shift the call-back date to today (fixture) and reload.
  expected: The card shows in "Call back today" at the top of the panel.
- id: JRN-864
  steps: Save a blank note, a 300-character note, and a past call-back date.
  expected: Each is refused with a plain message, and nothing is saved.
- id: JRN-865
  steps: Estimator, Designer and Front desk call the note API; a signed-out user calls it too. Designer opens the family Timeline.
  expected: 403 for the three roles, 401 signed out. Designer sees no "Follow-up:" lines.
