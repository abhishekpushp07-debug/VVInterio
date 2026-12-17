# FOL2 — notes on follow-up cards

Version: fol2 (17 Dec 2026). Builds on FOL1 ([../fol1/requirement.md](../fol1/requirement.md)).

## Owner's words
"Follow-up Notes: Let consultants note 'called, no answer, call Friday' on each follow-up card so the desk stays in sync"

## Decisions (root, as CTO)
- Quick chips cover the common outcomes, with free text for anything else. A call-back date is optional. (interpreted)
- A card with a call-back date leaves its group until that date. On that date (IST) it shows in a new "Call back today" group. (interpreted)
- Notes are sales information. Owner and Consultants see them on the card. They also appear on the family Timeline, visible to money roles only.

## Functional requirements
- REQ-1230 [event] When an Owner or Consultant taps "Add note" on a follow-up card, the system shall offer chips "Called – no answer", "Spoke – thinking", "Asked for changes", "Call back on…", plus a free-text box (max 280 chars).
- REQ-1231 [event] When "Call back on…" is picked, the system shall require a date (today or later, IST) and store it with the note.
- REQ-1232 [always] The system shall show the latest note on the card as "<note> · <who> · <when IST>" and a "History (n)" toggle listing all notes, newest first.
- REQ-1233 [state] While a card's call-back date is in the future, the system shall keep it out of the other follow-up groups and show it under "Waiting for call-back" (collapsed).
- REQ-1234 [event] When the call-back date arrives (IST), the system shall show the card in a "Call back today" group at the top.
- REQ-1235 [always] The system shall add each note to the family Timeline as "Follow-up: <note>", visible to money roles only.
- REQ-1236 [unwanted] If a note is blank, longer than 280 chars, or a call-back date is in the past, then the system shall refuse it with a plain message.
- REQ-1237 [unwanted] If an Estimator, Designer, Front desk user or signed-out user calls the follow-up note API, then the system shall refuse with 403 (signed-out 401).
- REQ-1238 [always] The system shall keep existing follow-up, quotation, family contracts and the mobile app unchanged (additive only).
