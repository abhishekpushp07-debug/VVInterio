# HRT1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: any earlier journey asserting the visible label "Choose items" (PRE3/PRE5 hub heading, chapter bar "Items", TV chapter "Choose items", "Back to Choose items"). The new expected label is "Heart". Older families' Customise journeys stay valid inside "Items & swaps".

- JRN-1641 · steps: open a VV meeting and an older-family meeting on tablet, TV and a 390 px phone · expected: the chapter reads "Heart" (♥) everywhere; no "Choose items" text; old /present/<sid>?chapter=customise links open Heart.
- JRN-1642 · steps: on a VV flat, heart one of each: design, board, vibe, palette, gallery vibe, pattern, product, picture, specific, WoA item, WoA board; open Heart · expected: every one appears under its room (or Whole home); rooms in model order; Whole home last.
- JRN-1643 · steps: VV room with no pattern picked and a default set; another with none · expected: "Default" and "Not chosen" rows; room header "<m> to choose"; top line "<N> hearts · <M> to choose" matches.
- JRN-1644 · steps: tap "Choose" on a Not-chosen product row · expected: Inspiration opens at that room and category in 1 tap; "Back to Heart" returns to the same room/scroll.
- JRN-1645 · steps: remove a heart, then Undo · expected: gone, then restored exactly (same room, same item).
- JRN-1646 · steps: move a board from Living room to Master bedroom; Undo · expected: shows under Master bedroom; Undo puts it back.
- JRN-1647 · steps: move a pattern into a room that already has a pattern · expected: "Replace <old> in <room>?"; Cancel keeps both rooms as they were; Replace moves it and the old one leaves.
- JRN-1648 · steps: make a heart action fail (backend refuses) · expected: "Couldn't save — try again"; nothing changes.
- JRN-1649 · steps: open an older family with earlier insp_hearts, favourites, swaps and extras · expected: Heart shows layout rooms with the earlier hearts tagged "Earlier pick" (no Default/Not chosen rows); favourites offer "Manage in Items & swaps".
- JRN-1650 · steps: open "Items & swaps" on the older family, do a swap, Undo it · expected: the existing Customise chapter works exactly as before (swaps, extras, favourites, Undo, stale banner).
- JRN-1651 · steps: snapshot 3 older families' sels, Summary, quote/estimate totals and book pages before and after the phase · expected: 0 differences.
- JRN-1652 · steps: tap a pick in Heart, press → · expected: large viewer, steps within that room, ≤ 200 ms warm; no prices.
- JRN-1653 · steps: with a TV paired, open Heart, scroll to Master bedroom, open a pick; then open Items & swaps on an older family · expected: TV shows the Heart hub, follows the room and item within 2 s; on Items & swaps the TV shows the existing Customise view.
- JRN-1654 · steps: two families on the same model each heart different items · expected: each Heart shows only its own hearts.
- JRN-1655 · steps: VV staff Confirm from Heart/Summary · expected: a new immutable version as before; the share serves the latest confirmed.
- JRN-1656 · steps: VV meeting on a 390 px phone · expected: the red meeting bar is ≤ 56 px; Heart readable, no clipped headers.
- JRN-1657 · steps: Heart with 0 hearts · expected: "No hearts yet — tap ♥ on anything you love" (VV still lists Default/Not chosen rows).
