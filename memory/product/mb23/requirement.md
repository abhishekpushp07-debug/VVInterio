# MB23 — Board picture supply + Board library to 300 posters

Version: mb23 (Dec 15 2026). Overview: [../overview.md](../overview.md) · Plan: [../plan_pictures.md](../plan_pictures.md) (MB2 + MB3) · Engine: [../mb1/](../mb1/) · Shown in the meeting via PRES2 (Mood posters + Mood boards = colours).

## Owner's words
"Moodboard, please go to 300." Free first — no paid AI.

## Today
80 finished Poster Studio boards (Minimal 27, Modern 29, Luxe 24); 8 templates (MB1). Board elements (cut-outs, materials, decor) almost none (~5%).

## Goal
At least 300 approved, beautiful, varied poster boards across 40 styles and 10 room focuses, each linked to InDesign designs and levels, made only from free-licence and VV pictures with credits, flowing straight into the meeting's Mood posters and Mood boards colours.

## Functional requirements
### Supply (MB2)
- REQ-873 [always] The system shall cut out products as transparent PNGs with the local background-removal model from Interior Library items and approved pictures, keeping their licence and credit.
- REQ-874 [always] The system shall build a named material library (wood, stone, fabric, metal, paint) from CC0 sources (ambientCG, Poly Haven) and editorial tiles.
- REQ-875 [always] The system shall collect for each of 40 styles at least 12 room photos, 8 cut-outs and 8 materials, plus lighting and decor accents, from approved pictures and free-licence libraries (Pixabay, Openverse, Wikimedia, Unsplash where storable), preferring Indian context.
- REQ-876 [always] The system shall show a coverage dashboard per style and a "Needs images" queue.
- REQ-877 [always] The system shall reuse one hero photo in at most 3 boards.
### Library ×300 (MB3)
- REQ-878 [always] The system shall compose boards for 40 styles × 10 room focuses (incl. Pooja, Foyer, Kids) using the MB1 templates, numbered MB-001…
- REQ-879 [always] The system shall give each board its level, colour family, mood words, a short story, its named palette and links to matching InDesign designs.
- REQ-880 [always] The system shall include Indian touches where the style allows (brass, jaali, teak, cane).
- REQ-881 [always] The system shall run render QA (overflow, empty slot, low-res, duplicate) and a visual review of 60 random boards, fixing flaws before approval.
- REQ-882 [always] The system shall pre-approve boards that pass QA so they appear in the meeting's Mood posters and Mood boards colours.
- REQ-883 [always] The system shall keep every element's licence and credit on the board's credit line.
- REQ-884 [always] The system shall ship approved boards to production in the add-only picture pack.
### All
- REQ-885 [always] The system shall make no paid AI call, leave the 80 existing boards, meeting behaviour, frozen PDFs and chosen designs unchanged, and keep the LG kit / no-green UI rule (board palettes may contain any colour).

## Quality
```
Q-784  Tag: Count        Scale: approved poster boards   Meter: DB count   Must: ≥300   Plan: ≥320
Q-785  Tag: Flaws        Scale: % boards with a visible flaw in a random review of 60   Meter: CTO/builder review sheet   Must: ≤3   Plan: ≤1
Q-786  Tag: Variety      Scale: styles with ≥5 boards; hero photos used in >3 boards   Meter: script   Must: 40 / 0   Plan: 40 / 0
Q-787  Tag: Supply       Scale: styles meeting 12 rooms / 8 cut-outs / 8 materials   Meter: coverage dashboard   Must: ≥30 of 40   Plan: 40
Q-788  Tag: Rights       Scale: elements without licence + credit   Meter: audit   Must: 0   Plan: 0
Q-789  Tag: Links        Scale: boards with no level or no linked design   Meter: script   Must: 0 level-less; ≤10% unlinked   Plan: 0
Q-790  Tag: Safety       Scale: paid AI calls; changes to existing boards / frozen PDFs / chosen designs   Meter: AI log + diff   Must: 0   Plan: 0
```
