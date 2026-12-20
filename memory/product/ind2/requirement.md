# IND2 — InDesign restored + one-tap room hearts (Phase 17)

Phase version: phase-17 (ind2). Plan: /app/memory/product/plan_perfect.md → 17. Evidence: audit1/findings.md F9, F10, F11, F15 and the Owner's screenshots ("See new entries in indesign for no reason"). Builds on the older looks system (`looks.py`, p6 InDesign), CARD1 selections + HeartSheet, PRE3 hub, GAL1 gallery vibes. Product rules: overview.md.

## Goal
InDesign looks the way the Owner loved it: the classic mood-board experience (Designs · Inspiration · Home Vibe · Room by Room · Colours), with real boards as covers and no random reference or raw-pool pictures. Every board, vibe, design and colour gets one ♥. One tap picks a room of *this* flat (or Whole home), and the heart flows into the hub like every other selection. VV flats get full InDesign content too.

## Decisions (CTO)
- **Classic is the main view** for every family. The CARD1 card-grid InDesign is switched off by a setting (`indesign_view = classic`, default) — code kept, reversible by the Owner in Studio → Settings. The "Classic view (staff)" toggle disappears from Present.
- **Covers:** a design's face is its own room render; else its board collage (the board's product images arranged by the existing free collage code, or a palette strip). The modulo pick from the fit reference library (`looks.py:819–825`) is never used as a cover. No two designs on one page share a cover asset; if a duplicate would appear, fall back to the collage.
- **InDesign → Inspiration** shows only curated mood / inspiration boards (the classic content). The raw VV picture pool is no longer mixed in. Pool pictures are not deleted: those with a category are shown in Inspiration → World of Aesthetics under their category aisle; uncategorised ones stay in Studio only.
- **One ♥** on every design, board, vibe and colour palette, replacing Love/Maybe/No as the main control. Tap ♥ → a compact room picker: this flat's rooms (model space order) + Whole home; one tap saves. The last room chosen is remembered per meeting and preselected. Undo toast after save/remove.
- **Earlier reactions kept:** existing Love = shown as ♥ on the same item/room (read, not rewritten); Maybe stays visible as a small "Maybe" tag that staff can turn into ♥; No is hidden from the family view, kept in data.
- **VV flats get content:** a model gets an "InDesign type" (e.g. 3 BHK) auto-guessed from its spaces (bedroom count), shown and editable in the model Studio; resolution flat → model → tower. Model spaces map to looks room types by name/synonym (same matcher as GAL1). "This flat has no flat type yet" no longer appears for a VV flat with a model.
- **Into the hub:** InDesign hearts are saved as CARD1 selections (kinds `design`, `board`, `vibe`, `palette`) with room or Whole home, so they appear in the hub / Choose items, Your picks and Summary for VV and older families. Older families' existing Choose keeps working; their InDesign hearts also land in the hub.
- **Home Vibe** defaults to Whole home; Room by Room defaults to the room on screen; Colours: palette → room.
- **Viewer:** tapping a board opens the large viewer with ±2 prefetch (GAL1 technique).
- **TV** mirrors the InDesign tab, the open board and the heart chip.
- **No prices** anywhere here.
- **Carry-overs:** (a) GAL1 player height → 82vh so it is clearly above 80%; (b) `GAL1_ALLOW_LOOPBACK` is honoured only outside production (ignored when the app runs on the production domain / production env), and added to the production pack as "do not copy"; (c) the TV of a family with nothing to show displays "<Family> · Waiting for the presentation" instead of a blank screen (interpreted).
- **Tests:** no paid AI; fixtures only; non-VV snapshot diff = 0 except the intended InDesign changes.

## Functional requirements
- REQ-2130 [always] Present shall show the classic InDesign (Designs · Inspiration · Home Vibe · Room by Room · Colours) as the main InDesign view.
- REQ-2131 [always] The "Classic view (staff)" toggle shall not appear in Present.
- REQ-2132 [optional] Where the Owner sets InDesign view to "Cards" in Studio → Settings, the system shall show the card-grid InDesign.
- REQ-2133 [always] A design's cover shall be its room render or its board collage.
- REQ-2134 [unwanted] If a cover would repeat an asset already on the same page, then the system shall use the design's board collage instead.
- REQ-2135 [always] InDesign → Inspiration shall show only curated mood / inspiration boards.
- REQ-2136 [always] Categorised pool pictures shall appear in Inspiration → World of Aesthetics under their category (interpreted).
- REQ-2137 [always] Every design, board, vibe and colour palette shall carry one ♥ control.
- REQ-2138 [event] When ♥ is tapped, the system shall show a room picker listing this flat's rooms plus "Whole home".
- REQ-2139 [event] When a room is tapped in the picker, the system shall save the heart for that room in one tap.
- REQ-2140 [unwanted] If saving the heart fails, then the system shall show "Couldn't save — try again" and leave the ♥ unfilled.
- REQ-2141 [always] The picker shall preselect the last room chosen in this meeting.
- REQ-2142 [event] When a heart is saved or removed, the system shall show an Undo toast for 10 seconds.
- REQ-2143 [always] Earlier Love reactions shall show as filled ♥ without being rewritten.
- REQ-2144 [always] Earlier Maybe reactions shall show a "Maybe" tag.
- REQ-2145 [always] A VV flat with a model shall show InDesign content for its model's InDesign type.
- REQ-2146 [always] The model Studio page shall show an editable "InDesign type", auto-guessed from its spaces.
- REQ-2147 [always] InDesign hearts shall appear in the hub, Your picks and Summary under their room or Whole home.
- REQ-2148 [always] Home Vibe hearts shall default to Whole home.
- REQ-2149 [event] When the tablet changes InDesign tab, board or heart, the paired TV shall mirror it within 2 s.
- REQ-2150 [always] InDesign, its viewer and the TV shall show no prices.
- REQ-2151 [always] The GAL1 player shall use at least 82% of the first-screen height at 1024 and 1280.
- REQ-2152 [unwanted] If the app runs in production, then the gallery reader shall refuse loopback addresses regardless of GAL1_ALLOW_LOOPBACK.
- REQ-2153 [state] While a paired TV has nothing to show, the TV shall display "<Family> · Waiting for the presentation" (interpreted).
- REQ-2154 [always] Non-VV families' Your home, Inspiration, Choose, Summary and book shall behave as before apart from the InDesign changes above.

## Quality
Q-1925 Tag: Ind.Taps  Scale: taps from seeing a board to heart saved for a room  Meter: browser script, 5 boards  Must: ≤ 3  Plan: 2
Q-1926 Tag: Ind.Covers  Scale: duplicate cover assets per Designs page  Meter: asset-id count, older family a3edf3a6031c-style fixture + VV fixture  Must: 0  Plan: 0
Q-1927 Tag: Ind.Clean  Scale: raw pool pictures shown in InDesign → Inspiration  Meter: API + DOM count  Must: 0  Plan: 0
Q-1928 Tag: Ind.Kept  Scale: earlier Love/Maybe reactions lost or changed  Meter: before/after DB diff  Must: 0  Plan: 0
Q-1929 Tag: Ind.Hub  Scale: InDesign hearts missing from the hub  Meter: API diff after hearting 6 items  Must: 0  Plan: 0
Q-1930 Tag: Ind.Speed  Scale: ms viewer next warm  Meter: browser timing, 10 steps  Must: ≤ 300  Plan: ≤ 150
Q-1931 Tag: Ind.Look  Scale: stretched / blurry / blank covers at 1024 and TV  Meter: screenshots  Must: 0  Plan: 0
