# HRT1 — "Heart": one hub of every heart, for every family (Phase 19)

Phase version: phase-19 (hrt1). Plan: /app/memory/product/plan_perfect.md → 19. Evidence: audit1 F15. The Owner asked to rename "Choose items" to "Heart" and to collect every selection there, including InDesign moods/vibes. Builds on PRE3/PRE5 hub (`present2/ChooseHub.jsx`, `pre5.hub_data`, `card1.state`), IND2 hearts, GAL1 gallery vibes, INSP5 image engine/SafeImg, and the older Customise chapter (`pages/p6/CustomiseChapter.jsx`, `selection.py`, `projects.sels.<unit>`). Product rules: overview.md.

## Goal
The chapter is called **Heart** everywhere. Opening it shows, room by room plus Whole home, everything the family has hearted from every source, with clear "Default / Not chosen" status, deep links to change a pick, Undo, and move-to-room. It works the same way for Veena Vatika flats and for older families. Older families' Customise data and everything that depends on it (Summary, quotes and estimates, books, shares) stays exactly as it is.

## Decisions (CTO)
- **Rename only the label.** The chapter key stays `customise`, so links, TV, history and tests keep working. The label "Heart" (short "Heart", ♥ icon) is used on the tablet chapter bar, TV chapter list, phone bar, page heading, the `vvc2` "furthest chapter" label, "Back to Heart" buttons and the Favourites "Customise" wording. Book/PDF sections keep "Your selections".
- **One hub view for every family** (`HeartHub`), extending ChooseHub:
  - Sections in model/room order, then Whole home.
  - Per room:
    - Looks: design, board, vibe, palette, gallery vibe and WoA board.
    - Pattern: chosen, Default or Not chosen.
    - Products by category: chosen, Default or Not chosen.
    - Inspiration picks: picture, poster, specific, starter and WoA items.
    - A Home Jewels slot. It stays hidden until Phase 22 provides jewels.
  - **VV flats** use the model pack for the rooms, defaults and missing items, as today.
  - **Older families** have no pack. Their rooms come from the flat's layout rooms, and only hearts are listed: no Default or Not-chosen rows (interpreted).
- **Older families keep Customise untouched.** In Heart, the hub sits on top and a sub-tab "Items & swaps" opens the existing CustomiseChapter exactly as today: swaps, extras, off, notes, favourites, Undo and the stale banner. The two are never written together. `projects.sels.*` is never migrated, rewritten or deleted.
- **Legacy rows** (`legacy:` insp_hearts, `legacy-fav:` favourites) show with an "Earlier pick" tag and are read-only in the hub. A favourites row offers "Manage in Items & swaps".
- **Actions on native hearts:**
  - **Remove** with a 10 s Undo, restoring the exact earlier row.
  - **Move to another room** (picker of this flat's rooms plus Whole home), with Undo. The CARD1 rules apply in the target room: if the target already has a pattern or a same-category product and "Allow several" is off, the move asks "Replace <old> in <room>?".
- **Counts:**
  - each room header: "<n> ♥" and, for VV, "<m> to choose" (missing pattern or products);
  - the top line: "<N> hearts · <M> to choose".
- **Deep links:** "Choose" on a Not-chosen row and "Change" on a chosen row open Inspiration at that room and category. "Back to Heart" returns to the same room and scroll position.
- **Viewer:** tapping any pick opens the large viewer on the shared engine, stepping within that room.
- **Confirm:** unchanged. VV keeps its staff Confirm and versions. Older families keep their existing Summary/review flow (interpreted).
- **TV:** shows the Heart hub for every family while the hub is open, mirroring the room in view and the open item. While "Items & swaps" is open, the older family's TV shows the existing TvCustomise. No prices.
- **Isolation:** a family's hub only ever reads its own session, family and unit. No prices on Heart, its viewer or the TV.
- **Carry-overs:**
  - On a 390 px phone the VV red "Back to profile" bar is ≤ 56 px, so pictures start ≤ 170 px from the top. Tablet and desktop are unchanged.
  - The INSP5 browser check that assumes 4 Specific columns from a sparse first row is the tester's job; no app change.

## Functional requirements
- REQ-2176 [always] The chapter formerly labelled "Choose items" shall be labelled "Heart" on the tablet chapter bar.
- REQ-2177 [always] The TV chapter list shall label it "Heart".
- REQ-2178 [always] The phone chapter bar shall label it "Heart".
- REQ-2179 [always] The page heading and every "Back to …" button for this chapter shall read "Heart" / "Back to Heart".
- REQ-2180 [always] The chapter key `customise` and existing links to it shall keep working.
- REQ-2181 [always] Heart shall show one section per room in model/room order, followed by Whole home.
- REQ-2182 [always] Each room section shall list hearted looks: designs, boards, vibes, palettes, gallery vibes and WoA boards.
- REQ-2183 [always] Each VV room section shall show its Pattern as chosen, "Default" or "Not chosen".
- REQ-2184 [always] Each VV room section shall show each product category as chosen, "Default" or "Not chosen".
- REQ-2185 [always] Each room section shall list hearted Inspiration picks: pictures, posters, specific items, starters and WoA items.
- REQ-2186 [state] While a family is an older (non-VV) family, Heart shall build its rooms from the flat's layout rooms (interpreted).
- REQ-2187 [state] While a family is an older family, Heart shall show an "Items & swaps" sub-tab opening the existing Customise chapter unchanged.
- REQ-2188 [always] Older families' `sels.*` data shall never be rewritten by Heart.
- REQ-2189 [always] Legacy rows shall show an "Earlier pick" tag.
- REQ-2190 [always] Each room header shall show "<n> ♥".
- REQ-2191 [always] Each VV room header shall show "<m> to choose" when it has missing items.
- REQ-2192 [always] The top of Heart shall show "<N> hearts · <M> to choose".
- REQ-2193 [event] When "Choose" or "Change" is tapped on a row, the system shall open Inspiration at that room and category.
- REQ-2194 [event] When "Back to Heart" is tapped, the system shall return to the same room and scroll position.
- REQ-2195 [event] When a native heart is removed, the system shall show an Undo toast for 10 seconds.
- REQ-2196 [event] When Undo is tapped, the system shall restore the exact earlier heart.
- REQ-2197 [event] When a native heart is moved to another room, the system shall show it under that room with an Undo toast.
- REQ-2198 [unwanted] If a move would break the one-pattern or one-product-per-category rule, then the system shall ask "Replace <old> in <room>?" before moving.
- REQ-2199 [unwanted] If a heart action fails, then the system shall show "Couldn't save — try again" and keep the earlier state.
- REQ-2200 [event] When a pick is tapped, the system shall open the large viewer stepping within that room.
- REQ-2201 [event] When the tablet scrolls Heart or opens a pick, the paired TV shall mirror the room and item within 2 s.
- REQ-2202 [always] Heart, its viewer and the TV shall show no prices.
- REQ-2203 [always] VV Confirm and versions shall work as before.
- REQ-2204 [always] Older families' Summary, quotes/estimates, books and shares shall produce the same output as before.
- REQ-2206 [state] While a family has no hearts, Heart shall show "No hearts yet — tap ♥ on anything you love" (interpreted).
- REQ-2205 [always] On a 390 px phone the VV meeting bar shall be at most 56 px tall.

## Quality
Q-1939 Tag: Heart.Complete  Scale: hearted items (any source) missing from Heart  Meter: API — heart 1 of each kind (design, board, vibe, palette, gallery_vibe, pattern, product, picture, poster, specific, starter, WoA item, WoA board) then diff  Must: 0  Plan: 0
Q-1940 Tag: Heart.Kept  Scale: changes to older families' sels.* / Summary / quote totals / book pages  Meter: before/after snapshot of 3 older families + uitest fixtures  Must: 0  Plan: 0
Q-1941 Tag: Heart.Speed  Scale: ms from tapping the Heart chapter to all room sections painted (warm, 40 hearts)  Meter: browser timing, 3 runs  Must: ≤ 1500  Plan: ≤ 700
Q-1942 Tag: Heart.Find  Scale: taps from a "Not chosen" row to the right Inspiration room+category  Meter: browser script  Must: ≤ 2  Plan: 1
Q-1943 Tag: Heart.Privacy  Scale: hearts from another family/unit visible  Meter: API with 2 families sharing a model  Must: 0  Plan: 0
Q-1944 Tag: Heart.Words  Scale: user-facing "Choose items" strings left on tablet/TV/phone  Meter: DOM + source grep of user-visible strings  Must: 0  Plan: 0
Q-1945 Tag: Heart.Look  Scale: broken/stretched thumbnails, clipped headers at 1024/1280/390/TV  Meter: screenshots  Must: 0  Plan: 0
