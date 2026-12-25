# NOTE2 · Notes at every step of the presentation (Owner, 24 Dec 2026)

Version: note2-v1. Context: [overview.md](../overview.md) F-100. Builds on NOTE1 (`backend/note1.py`, `db.sum_notes`, numbered points per room / whole home / remarks in the Summary, 10 s Undo, Estimator read-only, never on TV) and CONF2 (sel_sig: any change re-enables Confirm).

Owner: "Presentation module me har step par notes chahiye, kyunki kuch bhi select karte time bhi note maangte hain — InDesign, Pattern, Spaces, Products, Home Jewels aur everywhere else jahan logical ho."

## Goal
Wherever the consultant is in the meeting, they can jot what the family says — for the step, and for the exact item they are choosing — in two taps, and every note lands in the Summary, the confirmed version, the PDF and the family profile.

## Functional requirements
Step notes
- REQ-2790 [always] The system shall show a "Notes" control on every presentation step: Your home / Spaces, InDesign, Pattern, Inspiration (Inspirational and World of Aesthetics), Products (WoA items / Customise), Vibe board, Home Jewels, Heart and Summary. (interpreted: "everywhere logical")
- REQ-2791 [event] When "Notes" is tapped, the system shall open a light panel with that step's numbered points (add, edit, delete, reorder) without leaving the step.
- REQ-2792 [state] While the step works room-wise (Spaces, Products, Inspiration, Home Jewels), the system shall file a new note under the room currently selected, with "Whole home" as the other choice.
- REQ-2793 [always] The system shall show the count of points on the Notes control (e.g. "Notes · 3").

Item notes
- REQ-2794 [event] When an item is hearted or selected (InDesign look, pattern, picture, WoA item, product, vibe look, Home Jewel), the system shall offer "Add note" on that item (card and full-screen viewer).
- REQ-2795 [always] The system shall show a small note mark on any item that has a note, and its text in ⓘ / viewer.
- REQ-2796 [event] When a hearted item with a note is un-hearted, the system shall keep the note and ask "Keep the note on this item?" with Keep / Delete. (interpreted)

Where notes appear
- REQ-2797 [always] The system shall list all notes in the Summary grouped by step, then room, with item notes beside their item, alongside the existing NOTE1 room notes and Remarks.
- REQ-2798 [event] When a version is confirmed, the system shall freeze every step note and item note into that version.
- REQ-2799 [event] When any note is added, edited or deleted after a confirmation, the system shall enable Confirm for version N+1.
- REQ-2800 [always] The system shall print the frozen notes in the version's PDF (step notes in a "Notes" section per step; item notes under the item).
- REQ-2801 [always] The system shall show each confirmed version's notes in the family profile under Confirmed selections, and the live notes in the profile Overview.
- REQ-2802 [always] The system shall never show notes on the TV, share links, public pages or the microsite.
- REQ-2803 [state] While the signed-in role is Estimator, the system shall show notes read-only.
- REQ-2804 [unwanted] If saving a note fails, then the system shall keep the typed text in the panel and show "Not saved · Retry".
- REQ-2805 [always] The system shall keep existing NOTE1 notes, Remarks and legacy sel.remarks exactly as they are and show them in the same places as before.

## Quality requirements
Q-2790  Tag: Notes.Speed
        Scale: taps from any step to a saved note point
        Meter: browser walkthrough of each step
        Must: 3
        Plan: 2
Q-2791  Tag: Notes.Fit
        Scale: px of the Notes control/panel overlapping the walkthrough embed, item images' hearts/ⓘ, or the sticky tabs; horizontal overflow at 390 and 1280
        Meter: browser bounding boxes
        Must: 0
        Plan: 0
Q-2792  Tag: Notes.Privacy
        Scale: notes visible on TV / share / public / microsite
        Meter: browser + API crawl
        Must: 0
        Plan: 0
Q-2793  Tag: Trust.NoLoss
        Scale: existing NOTE1 notes, remarks, hearts, versions, PDFs changed by the phase
        Meter: before/after snapshot
        Must: 0
        Plan: 0
Q-2794  Tag: Notes.Limits
        Scale: max characters per point / points per step-room
        Meter: API test
        Must: 500 / 30
        Plan: 500 / 30
