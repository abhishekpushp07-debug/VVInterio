# MBR2 — held mood boards rescue

Version: mbr2 (17 Dec 2026). Builds on MB23R ([../mb23r/requirement.md](../mb23r/requirement.md)) and MB23 ([../mb23/requirement.md](../mb23/requirement.md)).

## Goal
The Owner sees each of the 243 held boards, the 3 failed renders and the 40 edge-cut rejects, with exactly what each still needs. The app then fills those gaps from free-licence pictures, re-renders, and publishes only boards that pass review by eye. Quality comes before count.

## Owner's words
"Held Boards Rescue: Show the 243 held mood boards with the photos each still needs, - fill it from internet pinterest google"

## Decision (root, as CTO)
Pinterest and Google Images give no reuse licence. Pictures taken from them could expose VV to takedowns or copyright claims on client-facing posters. So filling uses only the free-licence sources already used in FM4: Pixabay, Unsplash, Openverse and Wikimedia (CC0, CC BY, CC BY-SA, Pixabay, Unsplash licences), plus VV's own photos. Each picture keeps its author, source and licence. (interpreted)

## Functional requirements
- REQ-1120 [always] The system shall show a "Held" tab in Studio → Board library listing every held board with its code, style, room focus and a "Still needs" list.
- REQ-1121 [always] The system shall state each need as a count and a kind, for example "1 hero photo · Kids room · Japandi" or "2 material tiles · teak".
- REQ-1122 [always] The system shall show a per-style summary of open needs at the top of the Held tab.
- REQ-1123 [always] The system shall list the 3 failed renders with their render error in plain words.
- REQ-1124 [always] The system shall fix the poster template that cut photos at the right edge.
- REQ-1125 [event] When the template is fixed, the system shall re-render the 40 edge-cut rejects as fresh drafts for review.
- REQ-1126 [always] The system shall source candidate pictures only from Pixabay, Unsplash, Openverse, Wikimedia and VV's own library.
- REQ-1127 [unwanted] If a candidate lacks an author, source or licence, then the system shall discard it.
- REQ-1128 [unwanted] If a candidate shows a wrong room, logo, watermark, commercial scene, temple or festival setup, then the system shall reject it with a reason.
- REQ-1129 [always] The system shall review candidates by eye in contact-sheet rounds, recording a reason for each reject.
- REQ-1130 [always] The system shall use one hero photo in at most 3 boards.
- REQ-1131 [event] When a held board's needs are all met, the system shall render it as a draft for review.
- REQ-1132 [always] The system shall review rescued drafts in rounds of 60 with the M1.1 process.
- REQ-1133 [event] When a rescued board is approved, the system shall show it in meetings through the existing MB_VISIBLE gate.
- REQ-1134 [state] While a board is held, rejected or unreviewed, the system shall keep it out of every meeting, colours and Inspiration surface.
- REQ-1135 [always] The system shall ship newly approved boards in an add-only pack v7 that keeps production edits.
- REQ-1136 [always] The system shall leave the 210 approved boards, the 163 non-library boards, meetings, frozen PDFs and chosen designs unchanged.
- REQ-1137 [always] The system shall make no paid AI call.

## Quality
```
Q-1120 Tag: Boards.Quality
       Scale: flawed boards per 60 approved, on an independent spot check at full resolution
       Meter: human-eye review by builder + root spot check
       Must: 2
       Plan: 0
Q-1121 Tag: Pictures.Rights
       Scale: approved-board slots without author + source + licence
       Meter: DB scan
       Must: 0
       Plan: 0
Q-1122 Tag: Pictures.Fit
       Scale: approved pictures showing the wrong room or a commercial / temple scene
       Meter: contact-sheet review
       Must: 0
       Plan: 0
Q-1123 Tag: Rescue.Yield
       Scale: newly approved boards
       Meter: DB count
       Must: 0 (never pad)
       Plan: 60 (estimate)
Q-1124 Tag: Spend
       Scale: ₹ paid AI spend during the phase
       Meter: ai_calls before/after
       Must: 0
       Plan: 0
```
