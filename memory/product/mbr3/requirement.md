# MBR3 — finish held mood boards with AI-made photos

Version: mbr3 (17 Dec 2026). Builds on MBR2 ([../mbr2/requirement.md](../mbr2/requirement.md)).

## Owner's words
- Choice: "AI-made photos (Recommended)"
- Rooms: "Pooja; Kitchen; Kids room; Study; All four together"
- "You are my CTO. You have to take all the decisions."

## Decisions (root, as CTO)
- **Model:** Gemini image generation (Nano Banana) through the Emergent Universal Key. It is fast and photoreal, and VV already uses it. (interpreted)
- **Budget:** a hard cap of ₹1,500 for this phase only. It is counted per call by the existing paid-AI guard, which stops at the cap.
- **Scope of the budget:** every other paid-AI feature stays OFF. Automatic tests can never spend.
- **POC first:** 8 images (2 per room) are reviewed by eye before any bulk run.
- **Credit:** every AI picture is credited "AI-made picture · VV Interio" with licence "VV-owned (AI-generated)". It never pretends to be a real photograph of a VV site.
- **Content:** Indian homes only, in the room the board names, in the board's style and palette. No people, no text, no logos, no idols' faces in close-up, no festival setups.

## Functional requirements
- REQ-1240 [always] The system shall allow paid image calls only for MBR3 jobs, and only while the MBR3 budget is under ₹1,500.
- REQ-1241 [unwanted] If the next call would pass ₹1,500, then the system shall stop the run and record "Budget reached".
- REQ-1242 [always] The system shall keep the paid-AI switches for all other features unchanged (OFF).
- REQ-1243 [always] The system shall block every paid call during automatic tests (QA1 gate).
- REQ-1244 [event] When the POC runs, the system shall make 8 images (2 each for Pooja, Kitchen, Kids room, Study) and record the cost of each.
- REQ-1245 [state] While the POC has fewer than 6 of 8 images passing review by eye, the system shall not start the bulk run.
- REQ-1246 [event] When the bulk run starts, the system shall generate exactly the open needs from the Held tab, Pooja → Kitchen → Kids room → Study, using each board's style, palette and room.
- REQ-1247 [always] The system shall store each AI picture like any library picture, with credit "AI-made picture · VV Interio", source "AI (Gemini)" and licence "VV-owned (AI-generated)".
- REQ-1248 [always] The system shall review every AI picture by eye on contact sheets, recording a reason for each reject.
- REQ-1249 [unwanted] If an AI picture shows the wrong room, people, text, logos, warped objects, non-Indian setting, a close-up idol face or a festival setup, then the system shall reject it.
- REQ-1250 [event] When a held board's needs are met, the system shall render it as a draft and review it in rounds of 60, with a spot check of at most 2 flawed per 60.
- REQ-1251 [event] When a board is approved, the system shall publish it through MB_VISIBLE.
- REQ-1252 [always] The system shall ship new approvals in an add-only pack v9 that keeps production edits.
- REQ-1253 [always] The system shall leave the 354 approved boards, the 163 non-library boards, meetings, frozen PDFs and chosen designs unchanged.
- REQ-1254 [always] The system shall show the phase's running spend and image count on the Held tab.

## Quality
```
Q-1240 Tag: Spend
       Scale: ₹ paid AI spend in this phase
       Meter: ai_calls ledger before/after
       Must: 1500
       Plan: 1000 (estimate)
Q-1241 Tag: POC.Pass
       Scale: POC images passing review by eye out of 8
       Meter: contact sheet
       Must: 6
       Plan: 7
Q-1242 Tag: Boards.Quality
       Scale: flawed boards per 60 approved, on a spot check at full resolution
       Meter: builder review by eye + root spot check
       Must: 2
       Plan: 0
Q-1243 Tag: Pictures.Honesty
       Scale: AI pictures without the "AI-made" credit
       Meter: DB scan
       Must: 0
       Plan: 0
Q-1244 Tag: Rescue.Yield
       Scale: held boards approved
       Meter: DB count
       Must: 0 (never pad)
       Plan: 80 (estimate)
```
