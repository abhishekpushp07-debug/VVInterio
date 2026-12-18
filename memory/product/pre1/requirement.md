# PRE1 — Welcome, Your home, InDesign shell

Version: pre1 (20 Dec 2026). Phase 6 of [../plan_present2.md](../plan_present2.md). Builds on MOD1 pack resolver (`GET /api/vv/flats/{id}/pack`: walkthrough, gallery, plans, spaces from flat → model → tower → project), EXP6/SYNC1 (VV-hosted Marine media, in-app Experience viewer), and the existing Present (`frontend/src/pages/p5/Present.jsx`, `Stage.jsx`).

## Goal
The meeting opens on the family's tower walkthrough playing by itself, then shows their own flat through its gallery and real details, and gathers every design choice under one "InDesign" chapter with five sub-tabs.

## Owner's words (18 Dec)
- "Welcome … should not be connected to the project. It should be connected to the tower. There should be a place where the project name should be shown, and the walkthrough link … in the tower … has to be played on the welcome screen … If there is no tower, then simply a walkthrough of our tower."
- "Your Home has all the details of the flat … only of that particular flat … you should only show the gallery section of that walkthrough … in Welcome the main screen will be auto walk … in Your Home it will start with gallery."
- "Rename the tab Designs to In Design." "Colours … should also be a sub-tab of InDesign only." Five sub-tabs: Designs, Inspiration, Home Vibe, Room by Room, Colours.

## Decisions (root, as CTO)
- Chapter order: **Welcome · Your home · InDesign · Inspiration · Choose items · Summary** (Colours no longer a chapter).
- Welcome: big project name + tower name, walkthrough playing in **Auto walk**. Source = the flat's resolved walkthrough (flat → model → tower → project). If it is a VV-hosted Experience collection (e.g. Marine), the in-app viewer opens in auto walk; if it is an external link, open it with the auto-walk deep link; if none, VV's own Experience Centre walkthrough. Independent homes: their own link, else VV's.
- Your home: only this flat — code, tower, floor, flat type, spaces with sizes (ft-in and m), 2D/3D plans, and the same walkthrough opened on **Gallery**. Nothing from other flats.
- InDesign sub-tabs in this order: Designs · Inspiration · Home Vibe · Room by Room · Colours — existing content moved, not rebuilt (selection behaviour comes in Phase 7).
- Old meetings that were on "Colours" reopen on InDesign → Colours; saved chapter keys stay compatible.
- TV mirrors the current chapter and sub-tab (walkthrough mode too). Controls hidden on TV.
- Small extra (SYNC1 follow-up): Owner can edit a sync source's manifest URL in Asset sync.
- Aesthetic: calm, full-bleed, minimal text, toggles; no red here (red is only the Veena Vatika studio module). No prices.

## Functional requirements
- REQ-1800 [always] Present shall show chapters Welcome, Your home, InDesign, Inspiration, Choose items, Summary in that order.
- REQ-1801 [event] When Welcome opens, the system shall show the project and tower names and play the flat's resolved walkthrough in Auto walk.
- REQ-1802 [state] While no walkthrough resolves for the flat, Welcome shall play VV's Experience Centre walkthrough.
- REQ-1803 [event] When Your home opens, the system shall show only this flat's details (code, tower, floor, flat type, spaces with sizes, plans) and open the walkthrough on Gallery.
- REQ-1804 [always] InDesign shall have sub-tabs Designs, Inspiration, Home Vibe, Room by Room, Colours with today's content.
- REQ-1805 [event] When a meeting saved on the old Colours chapter is reopened, it shall open on InDesign → Colours.
- REQ-1806 [always] The TV shall mirror the current chapter, sub-tab and walkthrough mode without staff controls.
- REQ-1807 [unwanted] If the walkthrough media fails to load, then the system shall fall back to the stored hosted link, else show "Walkthrough unavailable — continue" without blocking the meeting.
- REQ-1808 [event] When the Owner edits a sync source's manifest URL, the system shall validate (https) and save it.
- REQ-1809 [always] Shares, books, selections, families and existing Present data shall keep working unchanged; no prices anywhere.

## Quality
```
Q-1800 Tag: Welcome.Speed
       Scale: seconds from opening Welcome to the walkthrough moving
       Meter: browser timing, 3 trials
       Must: 4
       Plan: 2 (estimate)
Q-1801 Tag: Chapter.Speed
       Scale: ms to switch chapter or sub-tab
       Meter: browser timing
       Must: 400
       Plan: 200
Q-1802 Tag: Truth.Flat
       Scale: details shown in Your home that belong to another flat
       Meter: tester check on 3 flats with different models
       Must: 0
       Plan: 0
```
