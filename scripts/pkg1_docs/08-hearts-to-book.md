# 8 · Hearts, Keep, notes, Confirm, versions, design book

## Reactions

| Action | Effect | Stored in |
|---|---|---|
| Heart ♥ | Select an item for a room (or Whole home); saved at once with Undo 10 s | `card1_selections` (one row per item per room) |
| Keep / Rejected | Summary switch per vibe product: ON (default) = in the room plan, OFF = Rejected, Undo | `card1_vibe_skips` via `/roomplan/{sid}/skip · tick` |
| Note | Numbered points per step + room, per item, per room in Summary, and Remarks | `step_notes`, `sum_notes` (+ audit), NOTE1 room notes |

Rules (full list in `10-business-rules.md` §C):
- **One look per room**: a vibe board, room-look board, design or palette. A new look replaces the old one with Undo.
- **One pattern per space.**
- **One product per category per space**, unless the category "allows several".
- **Many** Home ♥ boards per space; they always file under the board's own space.
- **Many** jewels per room.
- Undo restores the exact previous state.

## Heart hub & Summary

**Heart** (`present2/HeartHub.jsx`, `GET /hrt1/{sid}/heart`) groups everything room by room in model order, then Whole home. Each room shows:
- its look;
- its Pattern and each product category as chosen, "Default" or "Not chosen";
- Inspiration picks;
- jewels.

Counters "<n> ♥ · <m> to choose" sit on each room and at the top. Remove and Move have Undo, and Choose / Change jump to Inspiration at that room and category.

**Summary** (`present2/VvSummary.jsx`, `present2/BookDraft.jsx`) is the calm read-back. It holds:
- "Your choices" per room, with each product's source (the room's vibe board first);
- "Products from the vibe" with the **Keep** switches;
- step and item notes, room notes and Remarks;
- "From the family" uploads (`drm1_uploads`);
- **Final confirmation**.

There are no amounts anywhere. See `09-chapters.md` §9.11–9.12 for wireframes.

## Confirm → version

```mermaid
flowchart LR
  H[hearts + notes] --> SIG[sel_sig]
  SIG -->|changed since last version| V[new version n+1<br/>snapshot frozen]
  SIG -->|unchanged| SAME["Confirmed · version n · nothing new to confirm"]
  V --> B[design book job]
```

- **Confirm** (Heart) and **Final confirmation** (Summary) share one path, `POST /card1/{sid}/confirm`. The server compares `hash` + `sel_sig` with the latest version. If nothing has changed, the button is disabled with "nothing new to confirm". Otherwise version N+1 is frozen, exactly one even on double taps.
- The version stores a **snapshot** (spaces, sizes, hearts, notes and the item names and image references needed) so nothing later can change it.
- Older versions stay readable.

## Design book

The book is built only from a frozen version (`meet3.py` → `design3.py` + `design3_pdf.py` for the current layout; `book1*.py` / `book2.py` is the classic layout). The Studio switch "New design book" (`settings` id `book3`, field `new_design`, `GET/PATCH /design3/settings`) chooses the layout. It is ON by default; classic stays as the fallback. Books already built never change.

The book has these parts, in order:
- Cover: a hero image not used elsewhere in the book.
- Contents.
- Home table: spaces with ft-in and metre sizes.
- For each space:
  - an opener with a hero, one image per book with no repeats;
  - "The look", which is the space's own chosen look and is left out if none was chosen;
  - details of the chosen items;
  - "Chosen colours & finishes", a strip of labelled colour swatches (colour-only items never get photo blocks).
- Home Jewels per room (hearted jewels).
- Family feedback: each room's numbered notes, step and item notes, and a final numbered Remarks page. Any amount typed in a note prints as "(amount discussed)".
- Closing / contact page.

Boards:
- The most recently hearted board in a space is that space's hero.
- Other hearted boards follow in the space's section.

Typical size: about 25 pages and 5 MB, built in about 5–7 s. There are **no amounts anywhere.**

### Flow on the family profile

The flow lives in `components/cus/ConfirmedSelections.jsx`:

1. The profile lists every confirmed version with its PDF status (`GET /meet3/families/{fid}/confirmed`). The Families list shows the chip "PDF to make" while a version has no PDF (`GET /meet3/to-make`).
2. **Create PDF** (Owner, Consultant, Designer; `POST /meet3/families/{fid}/versions/{vid}/pdf`) builds the book from that version's frozen snapshot, then shows "PDF ready" with **Download** (`GET …/pdf/{rev}`, an authenticated stream).
3. If the build fails, it shows "Couldn't make the PDF · Ref …" with Retry. The version is unchanged.
4. **Make again** creates a new revision. Earlier revisions stay downloadable, and versions made before a layout change keep their PDFs byte-identical.
5. When a page image fails to load, the book skips that image and still renders the page.
6. The family's share link shows the latest confirmed version's book. Before any version exists it says "Your selections will appear here after confirmation".

### PDF in the meeting

The Owner switch "PDF in meeting" (`GET/PATCH /meet3/settings`) is OFF by default. While it is off, the meeting (Heart, Summary, versions list, book draft, TV) shows no PDF create, download, share or link control. Switching it ON brings back the older in-meeting draft and book controls (`/book2/{sid}/book`, `/book2/{sid}/draft.pdf`).

```
Family profile › Confirmed selections
┌──────────────────────────────────────────────────────────────┐
│ Version 3 · 24 Dec, 18:40 · 41 choices     PDF ready  [Download] [Make again] │
│ Version 2 · 22 Dec, 12:05 · 33 choices     [Create PDF]                        │
│ Version 1 · 20 Dec, 16:30 · 12 choices     PDF ready (r2)  [Download]          │
└──────────────────────────────────────────────────────────────┘
```
