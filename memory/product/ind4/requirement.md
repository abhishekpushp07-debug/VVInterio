# IND4 · InDesign = "Home ♥" (custom boards per space) + "World of Vibes" (Owner, 26 Dec 2026)

Version: ind4-v1. Context: [overview.md](../overview.md) F-104. SUPERSEDES IND3's shape (one InDesign = name + hero + room pictures, shown as "Made for your flat" on top of the Vibe Board tab). IND3 was never deployed. Reuses: PAT1 layout (spaces vertical, pictures horizontal per space; `backend/pat1.py`, `pages/vv/patterns.jsx`), the shared PDF processor/cutter used in HJ4 and the library (`hj4` PDF path, OCR, review grid), the Vibe Board viewer (VB1/VB2), COPY1.

Owner, in his words: "Jab main InDesign par jaun, do tabs hon. 1) Home ♥ — wo boards jo main backend se upload karunga; flat ke saare spaces jo maine banaye, space-wise; har space mein 10–20 boards horizontal — bilkul Pattern jaisa: spaces vertical, us space ki pictures horizontal. 2) World of Vibes. 3) Backend mein naya section 'Upload custom InDesigns': space chuno, PDF do; wahi powerful PDF cutter book se pictures nikaal kar board banaye. 4) Board par click karne par wahi size mein khule jaise aaj vibe boards khulte hain (100% nahi), poori picture dikhe taaki client apne space ko us vibe mein imagine kar sake; heart button aur vibe boards ki baaki functionality bhi."

## Goal
In the meeting the consultant opens InDesign on the family's flat and first sees "Home ♥": every space of that flat in a vertical list, each with its own row of uploaded boards, opening exactly like a vibe board with heart and the other vibe-board tools; "World of Vibes" holds today's Vibe Board.

## Functional requirements
InDesign chapter
- REQ-2900 [always] The system shall show two tabs in the InDesign chapter: "Home ♥" and "World of Vibes".
- REQ-2901 [state] While the family's flat has at least one custom board, the system shall open the chapter on "Home ♥".
- REQ-2902 [state] While the flat has no custom boards, the system shall hide "Home ♥" and open "World of Vibes", identical to today's Vibe Board tab.
- REQ-2903 [always] The system shall show "World of Vibes" as today's Vibe Board (all looks, filters, search, Show All, viewer) with no change other than the tab name.
- REQ-2904 [always] The system shall lay out "Home ♥" like the Pattern chapter: the flat's spaces in vertical order (the model's space order), each space a horizontal row of its boards in the uploaded order.
- REQ-2905 [unwanted] If a space has no boards, then the system shall leave that space out of "Home ♥".

Viewer and board tools
- REQ-2906 [event] When a board is tapped, the system shall open it in the same viewer, at the same size, as a Vibe Board opens today (not 100% full screen), with the whole picture visible (no crop).
- REQ-2907 [always] The system shall give each board the Vibe Board viewer's tools: ♥ heart, NOTE2 item note, previous / next within the same space, zoom, the existing full-screen button and ‹ Back, and TV follow. (interpreted: "other functionalities of vibe boards")
- REQ-2908 [always] The system shall file a board heart under its own space, and carry it into Heart, Summary, Confirm (frozen version), the version PDF (as that room's look, preferred as the room's hero) and the TV.
- REQ-2909 [state] While a vibe-board tool needs data a custom board does not have (e.g. tagged products), the system shall hide that tool for the board instead of showing it empty.

Upload custom InDesigns (staff)
- REQ-2910 [always] The system shall add an "Upload custom InDesigns" section on the VV flat (model) page, listing the flat's spaces with each space's boards and a count "n / 20".
- REQ-2911 [event] When an Owner or Designer chooses a space and gives a PDF, the system shall run the shared PDF cutter (page render, picture cutting, OCR for scanned pages) and show a review grid of the cut pictures and the whole pages.
- REQ-2912 [event] When the reviewer ticks pictures/pages and taps Add, the system shall add each ticked one as a board in that space, stored in object storage, in page order.
- REQ-2913 [always] The system shall also accept JPG, PNG and WebP pictures directly (several at once, ≤25 MB each), exact duplicates skipped.
- REQ-2914 [unwanted] If adding would make a space exceed 20 boards, then the system shall add up to 20 and say "20 boards is the limit for a space — N not added".
- REQ-2915 [always] The system shall let staff name, re-order (drag or arrows), replace, move to another space, hide and delete-to-archive a board, each with Undo.
- REQ-2916 [state] While the signed-in role is Front desk or Estimator, the system shall show the section read-only.
- REQ-2917 [always] The system shall make 0 paid AI calls in the cutter unless the existing "Read with AI" button is tapped (existing pdf2 guard and cap).

Copy to another flat
- REQ-2918 [always] The system shall include custom boards in Copy to another flat, matching spaces by name, reusing the same files, with preview, Skip / Replace / Add alongside, the 20-per-space limit (extras skipped and listed) and 30-day Undo.

IND3 shape
- REQ-2919 [always] The system shall remove IND3's "InDesigns for this flat" section and the "Made for your flat" block; any IND3 room picture on a non-test flat shall be kept by turning it into a board of its space.
- REQ-2920 [always] The system shall never change Patterns, Vibe Boards, packages, hearts of other kinds, versions or books when building this.

## Quality requirements
Q-2900  Tag: IND4.Speed
        Scale: s from opening InDesign to the first space row's boards visible (flat with 8 spaces × 20 boards)
        Meter: browser timing at 1280, 3 trials (thumbnails, not originals)
        Must: 2.5 (estimate)
        Plan: 1.2
Q-2901  Tag: IND4.Viewer
        Scale: px difference between the custom-board viewer box and the Vibe Board viewer box at 1280 and 1920
        Meter: browser bounding boxes, same screen
        Must: 0
        Plan: 0
Q-2902  Tag: IND4.WholePicture
        Scale: % of the board picture visible in the viewer
        Meter: browser (natural size vs rendered, object-fit contain)
        Must: 100 %
        Plan: 100 %
Q-2903  Tag: IND4.Cutter
        Scale: s from PDF upload (20 pages, ~30 MB) to the review grid
        Meter: timed on preview
        Must: 120 (estimate)
        Plan: 60
Q-2904  Tag: Trust.NoLoss
        Scale: Patterns, Vibe Boards, packages, other hearts, versions, books changed
        Meter: before/after snapshot
        Must: 0
        Plan: 0
