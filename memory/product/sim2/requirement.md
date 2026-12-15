# SIM2 — Simple Present

Version: sim2 (Dec 2026). Plan: [../plan_simple.md](../plan_simple.md) (Owner's words + CTO design + 25 pockets). Builds on SIM1 (done, independently tested iteration_29: 12/12). Journeys: [journeys.md](journeys.md).

## Goal
From any flat, staff tap "Present" and walk a family through a short, plain meeting. It shows ALL designs, best-fit first, and says plainly what does and doesn't fit each room. No jargon, few buttons, no prices.

## Functional requirements
### Starting
- REQ-970 [always] The system shall show a "Present" button on every flat in the SIM1 tower screen and flat screen.
- REQ-971 [event] When staff tap "Present", the system shall offer "Choose family" (search existing) or "New family" (name optional) and open the meeting on that flat.
- REQ-972 [unwanted] If the flat's designs are still being prepared, then the system shall open the meeting anyway and show "Getting designs ready…" on Designs until they appear, without a reload.
- REQ-973 [always] The system shall keep the existing "Start meeting" (home) and guest meeting working.
### Chapters
- REQ-974 [always] The system shall show one chapter bar: Welcome · Your home · Designs · Colours · Choose items · Summary.
- REQ-975 [always] The system shall show in "Your home" the rooms and sizes, plans (2D / 3D, with "Download plan"), videos and the walkthrough resolved flat → tower → society (SIM1 / FM1 / FM1b).
- REQ-976 [event] When staff edit rooms or sizes in "Your home", the system shall save them to this family's copy only; the master flat is never changed.
- REQ-977 [always] The system shall show in "Designs" ALL designs, sorted best-fit first ("Made for your flat" designs at the top).
- REQ-978 [always] The system shall show a badge on every design card: "Fits your home" or "Changes needed in <room>".
- REQ-979 [event] When staff open a design, the system shall show it room by room, pieces that fit first.
- REQ-980 [always] The system shall show, for a piece that doesn't fit, one plain line "Doesn't fit your <room> — we use <smaller piece>" (or "— no <piece> in this room" when nothing fits).
- REQ-981 [always] The system shall offer one switch "Only what fits", off by default (show all).
- REQ-982 [always] The system shall keep World of Aesthetics and Mood posters as one secondary "Inspiration" tab inside Designs.
- REQ-983 [always] The system shall keep hearts (likes) on designs and pictures.
- REQ-984 [always] The system shall show in "Colours" the PRES2 mood-board colours per room in a simpler layout.
- REQ-985 [always] The system shall show "Choose items" (PRES3 Customise) as room → piece → options with on/off and "+ Add".
- REQ-986 [always] The system shall show "Summary" as the Review (no prices) with "Confirm & download PDF".
### Feel
- REQ-987 [always] The system shall put staff-only tools (notes, pricing link, advanced, TV pairing) in a "⋯" menu, leaving at most 3 main buttons per chapter. (interpreted)
- REQ-988 [always] The system shall have touch targets of at least 44 px and work on phone, tablet and TV layouts in the LG kit (light, no green chrome).
- REQ-989 [always] The system shall make a paired TV follow the chapter and the open design, showing no prices or staff notes.
- REQ-990 [always] The system shall use plain English labels; the words "flat type", "layout", "matrix", "looks", "package", "available" do not appear in the meeting.
- REQ-991 [always] The system shall make no paid AI call, keep FM2b hidden/off, keep chosen designs, frozen PDFs and PRES1–4 / FIT1 / FM1 / FM1b / FM2 / SIM1 behaviour working except the superseded FIT1 toggle.

## Quality
```
Q-970  Tag: Ease.Start     Scale: taps from Societies to a meeting open on flat 303     Meter: e2e   Must: ≤6   Plan: ≤4
Q-971  Tag: Speed.Chapter  Scale: ms from chapter tap to content shown (p90, 10 taps)   Meter: e2e timing   Must: ≤1500   Plan: ≤1000
Q-972  Tag: Fit.Truth      Scale: design badges that disagree with the fit engine, over 30 designs on 2 flats   Meter: API vs UI   Must: 0   Plan: 0
Q-973  Tag: Fit.Order      Scale: designs with "Changes needed" ranked above a "Fits your home" one   Meter: DOM order   Must: 0   Plan: 0
Q-974  Tag: Plain          Scale: banned words visible in the meeting (REQ-990 list) + price symbols (₹) on meeting / TV / PDF   Meter: DOM scan + PDF text   Must: 0   Plan: 0
Q-975  Tag: Data.Safe      Scale: master flats / chosen designs / frozen PDFs changed by meetings   Meter: before/after diff   Must: 0   Plan: 0
Q-976  Tag: Look           Scale: blank, stretched or broken image cards in the first 12 Designs cards (OWNER-3BHK)   Meter: screenshot review   Must: ≤1   Plan: 0
Q-977  Tag: Device         Scale: layouts with overflow / unreachable controls at 390 px, 1024 px, 1920 px TV   Meter: screenshots   Must: 0   Plan: 0
```
