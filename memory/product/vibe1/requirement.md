# VIBE1 — Home vibe boards: the whole home in one style

Version: vibe1 (18 Dec 2026). Builds on the approved room boards (MB23R to MBR5), the poster composer and INSP1's gallery (Home vibe tab, Present Inspiration button).

## Owner's words
- "Inspiration board means the whole vibe, like the beds, living rooms, basically the whole vibe that inspires."
- Choice: "Yes, room boards plus Home vibe boards"

## Decisions (root, as CTO)
- **What a board is:** one Home vibe board per style that has enough approved pictures. It is a tall poster with:
  - a hero living-room photo;
  - rows for Master bedroom, Kids room, Kitchen and Dining (plus Study, Pooja or Balcony if available), each with 1 to 2 photos and a small room label;
  - a materials strip, the 5-colour palette, the style name, mood words and a short story.
- **Photo sources:** only pictures already approved and credited in that style. No new AI spend. Credits are carried over exactly.
- **Missing rooms:** a style with fewer than 4 rooms covered gets no board. It shows as "Needs more rooms" on a Vibe coverage list. Nothing is padded.
- **Review:** every Home vibe board is reviewed by eye at full resolution before approval. It must have the right room under each label, no repeated photo, and nothing cut at the edge.

## Functional requirements
- REQ-1310 [always] The system shall compose one Home vibe board per style that has approved pictures for at least 4 rooms, including Living.
- REQ-1311 [always] The system shall label each room row with its room name.
- REQ-1312 [always] The system shall use only approved, credited pictures of that style and carry their credits.
- REQ-1313 [always] The system shall use each picture at most once per Home vibe board.
- REQ-1314 [state] While a style covers fewer than 4 rooms, the system shall list it as "Needs more rooms" with the missing rooms, and make no board for it.
- REQ-1315 [always] The system shall review each Home vibe board by eye at full resolution and record a reason for each reject.
- REQ-1316 [event] When a Home vibe board is approved, the system shall show it on World of Aesthetics → Inspiration boards → Home vibe, and in Present's Inspiration as "Your home in this style".
- REQ-1317 [always] The system shall let Owner and Designer use "Move to…" and staff use "Report" on Home vibe boards, as on room boards.
- REQ-1318 [always] The system shall ship approved Home vibe boards in an add-only pack.
- REQ-1319 [always] The system shall make no paid AI call and leave room boards unchanged.

## Changed 18 Dec (Owner): Home vibe boards live inside InDesign
Owner's words: "Home vibe boards ko indesign ke andar rkhna" ("keep the Home vibe boards inside InDesign")

Decisions (root, as CTO). These replace REQ-1310, REQ-1314 and REQ-1316 where they conflict:
- **One board per design:** every live InDesign design (Minimal 24 · Modern 24 · Luxe 20) gets ONE Home vibe board. The board is built from that design's own room pictures first, so families see the whole home of the design they are choosing. If a room has none, it falls back to approved pictures of the same style.
- **Where it appears:**
  - Inside InDesign: the Studio InDesign design page, Present → Designs, and the design detail or compare views. Each shows a "Home vibe" view next to the room pictures.
  - World of Aesthetics → Inspiration boards → Home vibe stays as a second place to browse them.

- REQ-1320 [always] The system shall compose one Home vibe board per live InDesign design. It shall use the design's own room pictures first and approved same-style pictures only for rooms the design lacks.
- REQ-1321 [state] While a design covers fewer than 4 rooms (including Living) after the fallback, the system shall list it as "Needs more rooms" and make no board.
- REQ-1322 [always] The system shall show the approved Home vibe board inside each InDesign design: Studio InDesign page, Present → Designs design detail, and compare. It shall appear as a "Home vibe" view with full-screen open, and on TV it shall show without staff controls.
- REQ-1323 [always] The system shall also list approved Home vibe boards on World of Aesthetics → Inspiration boards → Home vibe, filterable by level and style.
- REQ-1324 [always] The system shall show no prices on Home vibe boards and leave design choices, selection PDFs and room boards unchanged.

## Changed again 18 Dec (Owner): a Home vibe board for EVERY board, all inside InDesign
Owner's words: "The vibe board is going to be made for all, not only for the already existed InDesign ones. So new inspiration boards and old boards all will have a vibe board inside indesign"

Decisions (root, as CTO). These supersede REQ-1310 and REQ-1320 to REQ-1323 where they conflict:
- **One board for every approved board.** Every approved inspiration board, old and new, gets its own Home vibe board. That covers the 436 MB room boards plus the approved original or editorial boards. The vibe board keeps the source board's title, style, palette, mood words and story, and shows that look across the whole home.
- **How each one is built:**
  - The source board's own hero and pictures fill its own room.
  - Other rooms are filled from approved, credited pictures of the same style whose colours sit close to the board's palette.
  - Rooms come in this order: Living, Master bedroom, Kids room, Kitchen, Dining, then Study, Pooja and Balcony when available.
  - Each picture is used at most once per vibe board. Nothing is padded. If fewer than 4 rooms are covered, the board is listed as "Needs more rooms".
- **Where they appear:**
  - **InDesign:** a new "Home vibe" section lists all approved vibe boards with filters for level, style, room of origin and colour. Each InDesign design also shows the vibe board that best matches its style and palette.
  - **Every room board:** a "See the whole home" button opens its vibe board, in World of Aesthetics, in Present and in the Board library.
  - **Present → Designs:** the same Home vibe section opens inside the meeting, with a full-screen view and the TV mirror.
- **Checking quality at this scale:**
  - **Automatic gates on every board:** each room label matches the picture's room tag, no picture is used twice, nothing crosses the edge, and the title fits.
  - **Review by eye:** rounds of 60 at full resolution, with at most 2 flawed per 60 on an independent spot check. Work is batched and committed after each batch, so it can resume across sessions.
- **Cost:** no AI spend at all.

- REQ-1330 [always] The system shall compose one Home vibe board for each approved inspiration board (MB room boards and approved original or editorial boards), carrying over the source board's title, style, palette, mood words and story.
- REQ-1331 [always] The system shall fill the source board's room from the source board's own pictures, and fill other rooms from approved, credited same-style pictures closest to its palette.
- REQ-1332 [always] The system shall pass every vibe board through the automatic gates (room tag match, no repeat, edge, title fit) before review.
- REQ-1333 [state] While a vibe board covers fewer than 4 rooms, the system shall list it as "Needs more rooms" with the missing rooms named, and keep it unpublished.
- REQ-1334 [always] The system shall show approved vibe boards in a "Home vibe" section inside InDesign (Studio InDesign and Present → Designs), with filters for level, style, room of origin and colour.
- REQ-1335 [always] The system shall show, on each InDesign design, the approved vibe board that best matches its style and palette.
- REQ-1336 [always] The system shall show a "See the whole home" button on every room board that has an approved vibe board.
- REQ-1337 [always] The system shall review vibe boards by eye in rounds of 60 at full resolution, with at most 2 flawed per 60 on the spot check.
- REQ-1338 [always] The system shall make no paid AI call and leave room boards, designs, choices and PDFs unchanged.

## Current state at kickoff (after BOOK1, iteration_73)
- Approved inspiration boards today: 423 (the "436" above is stale). Held: 11 (not in scope).
- Book: "Your beautiful home as imagined" is live in preview; vibe boards must not change it.
- Present → Inspiration (Specific / Inspirational / WoA) exists; vibe boards may also be hearted there via the WoA board payload.
- Superseded requirements: REQ-1310, REQ-1314, REQ-1316, REQ-1320 to REQ-1323 (replaced by REQ-1330 to REQ-1338).

## Pockets (build and commit in order; each independently testable)
- VB1: composer + automatic gates + "Needs more rooms" coverage list, dry-run on all 423 (no publish).
- VB2: review rounds of 60 at full resolution, approve/reject with reasons; resumable.
- VB3: InDesign → Home vibe section with filters; best-match vibe on each InDesign design; Present → Designs → Home vibe with full screen + TV.
- VB4: "See the whole home" on room boards (WoA, Present, Board library); Move to / Report; add-only pack.
