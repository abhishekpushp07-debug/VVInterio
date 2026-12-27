# APP7 · Phone app parity: Confirm, Notes, InDesign tabs, Home Jewels rows (Owner, 28 Dec 2026)

Version: app7-v1. Context: [overview.md](../overview.md) F-106. Mirrors web phases into the Expo app (`/app/mobile`), same backend, no backend changes: CONF2 + CONF3 (Confirm control), NOTE2 (notes everywhere), IND4 (InDesign = Home ♥ / World of Vibes), LIVE3 (Home Jewels rows + Show all, walkthrough bar). Web docs: [conf2](../conf2/requirement.md), [conf3](../conf3/requirement.md), [note2](../note2/requirement.md), [ind4](../ind4/requirement.md), [live3](../live3/requirement.md).

Owner: "Phone App Parity: Give the phone app the new Confirm, notes, InDesign tabs and Home Jewels rows from the web."

## Goal
A consultant running a meeting from the phone app gets the same Confirm, Notes, InDesign and Home Jewels behaviour as on the web, reading and writing the same data.

## Functional requirements
Confirm (CONF2/CONF3)
- REQ-2980 [always] The phone app shall show one shared Confirm control on Heart and Summary that always shows exactly one of: "Checking…", "Confirm · version N+1", "Confirmed · version N · Nothing new to confirm", the no-flat reason with "Bring the flat" / "Open profile", or an error with Ref + Retry.
- REQ-2981 [event] When Confirm succeeds, the phone app shall show "Confirmed · version N" and move to Summary, as the web does.
- REQ-2982 [unwanted] If Confirm or the hub fails, then the phone app shall show the plain message with Ref + Retry and change no selection.

Notes (NOTE2)
- REQ-2983 [always] The phone app shall show "Notes · N" on every meeting step the web shows it on, opening a bottom sheet with numbered points (add, edit, delete, reorder), room chips + Whole home defaulting to the room in view, limits 30 points × 500 characters, "Not saved · Retry", 10 s Undo.
- REQ-2984 [always] The phone app shall offer "Add note" on hearted items (card and viewer), show the note mark and text, and ask Keep / Delete when a noted item is un-hearted.
- REQ-2985 [always] The phone app shall show "What the family said" in Summary grouped step › room with item notes beside items; Estimator read-only; never on the TV.

InDesign (IND4)
- REQ-2986 [always] The phone app shall show the InDesign chapter with tabs "Home ♥" and "World of Vibes"; Home ♥ only when the flat has boards, opened first.
- REQ-2987 [always] The phone app shall lay out Home ♥ as the flat's spaces vertically (model order), each a horizontal row of its boards; spaces with 0 boards hidden.
- REQ-2988 [event] When a board is tapped, the phone app shall open it in the same viewer it uses for Vibe Boards, whole picture visible, with ♥ (saves straight to the board's space), Add note, previous/next within the space, zoom and Back; the TV follows.
- REQ-2989 [always] The phone app shall show World of Vibes as its existing Vibe Board view, renamed.

Home Jewels + walkthrough bar (LIVE3)
- REQ-2990 [always] The phone app shall show Home Jewels as one horizontal row per category with "Show all (N)" → a grid with breadcrumb "Home Jewels › <Category>" and Back returning to the same scroll; chips show that category as one row; 0-count rows hidden; order as the API returns.
- REQ-2991 [state] While a walkthrough is showing, the phone app shall show the logo with "project · tower" beside it (never on top) in a bar above the walkthrough, with nothing of the app over the walkthrough.

General
- REQ-2992 [always] The phone app shall keep every other screen, and the measure screen's ft-in boxes, working as today.
- REQ-2993 [always] The phone app shall make 0 backend changes and 0 paid AI calls. Staff upload of custom boards and the PDF cutter stay web-only. (interpreted)

## Quality requirements
Q-2980  Tag: App7.Fit
        Scale: px of app UI over the walkthrough / hearts / ⓘ; horizontal overflow on a 390×844 screen
        Meter: Expo web preview screenshots + bounding boxes
        Must: 0
        Plan: 0
Q-2981  Tag: App7.Parity
        Scale: REQ-2980..2991 behaviours that match the web on the same fixture
        Meter: side-by-side run on the same fixture meeting
        Must: 100 %
        Plan: 100 %
Q-2982  Tag: Trust.NoLoss
        Scale: real hearts/notes/versions changed by testing
        Meter: before/after snapshot
        Must: 0
        Plan: 0
