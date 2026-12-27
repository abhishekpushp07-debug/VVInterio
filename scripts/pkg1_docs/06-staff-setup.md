# 6 · Staff setup

Everything a family sees is prepared on the **model** (flat layout). Flats inherit from their model. Code entry points: `pages/vv/VeenaVatika.jsx` (project / tower overview), `pages/vv/VvTower.jsx`, `pages/vv/VvModel.jsx` (model and spaces), `components/cus/ConfirmedSelections.jsx` (family profile → Confirmed selections).

## Spaces

- A model has an ordered list of spaces (`key`, `name`, `type`, `L`, `W`, `H`).
- The order drives the meeting, Summary and book.
- The type (living, bedroom, kitchen…) drives what fits: looks, products, jewels.
- Renaming a space keeps its `key`, so hearts and notes stay attached.

## Patterns

Patterns feed the **Pattern** step of the Inspiration chapter.

- **What a pattern is.** An overview picture of a whole space: the living room with its sofa seating, TV unit, temple or trophy cabinet, all in one image.
- **Where they live.** Patterns are uploaded **per model space** (`vv_items`, kind `pattern`).
- **Model page layout.** Spaces run vertically. Each space has a Patterns row of pictures running horizontally, with a counter "n / 10" and **Add patterns**.
- **Count.** 3 to 10 per space, counting the space's own patterns plus shared ones.
  - An 11th upload is refused with "<Space> already has 10 patterns".
  - A space under 3 shows in the model checklist as "<Space>: N of min 3 patterns".
  - A model can be confirmed (made ready for meetings) only when every space has 3 or more. A confirmed model that drops below shows "Needs attention" and is never un-confirmed silently.
- **Default.**
  - Exactly one pattern per space can be marked **In walkthrough**: the look the family saw in the walkthrough, used when they don't choose.
  - With none marked, the first in order is the default, labelled "First pattern".
- **Details.** Optional title (for example "L-shaped sofa, TV in front, trophy wall") and notes. The space size comes from the model. Cards are image-only, and details open in a sheet (ⓘ).
- **Shared at tower or project level.**
  - Patterns added on a tower or project for a space **name** (for example "Living room") appear on every model of that tower or project with a matching space.
  - They are labelled "From tower" or "From project".
- **Hide per flat.** A pattern can be hidden from chosen flats of the model. Their packs exclude it until it is restored.
- **Upload rules.**
  - Many images at once (JPG / PNG / WebP); HEIC is refused with "Save it as JPG".
  - Files go to private storage with thumbnails.
  - Order by drag or up / down.
  - Replacing an image keeps the details and the default mark.
- **History.** Archive / restore for 30 days. Every change goes to Recent changes, and bulk uploads and archives can be undone for 30 days.
- **Roles.** Owner and Designer edit; Consultant and Front desk view only.
- **Endpoints.** `GET /vv/models/{mid}/patterns`, `POST /vv/models/{mid}/spaces/{sid}/patterns`, `GET/POST /vv/shared/{kind}/{oid}/patterns`, `PATCH /vv/patterns/{iid}`, plus `…/replace`, `…/archive` and `…/hide`.

```
Model · 3 BHK Type C                         Checklist: Kitchen 2 of min 3
Living room   (14′ × 12′ 6″)          4 / 10   [Add patterns]
  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐
  │ ★ IW│ │     │ │From │ │     │     ★ IW = In walkthrough (default)
  └─────┘ └─────┘ │tower│ └─────┘
                  └─────┘
Kitchen       (10′ × 8′)              2 / 10   [Add patterns]
  ┌─────┐ ┌─────┐
```

## Specific products

**Specific** products (`spec_items`) are made for a flat, model, tower or project and filed per space and **product category**.

- Each category has an In-walkthrough default and an "allow several" switch.
- Items can be hidden per flat, as patterns can.
- They feed the **Specific** step of the Inspiration chapter.
- Older design packages (`packages`, `package_revs`) are ready-made designs per flat type, used only by the older flow.

## Custom boards ("Home ♥") and the PDF cutter

Designers make boards for a model in InDesign and export them to PDF. The board screen (`pages/vv/boards.jsx`) shows each space with its boards and a counter `n / 20`.

```mermaid
sequenceDiagram
  participant D as Designer
  participant UI as Board screen
  participant C as PDF cutter (pdf2)
  participant S as Object storage
  D->>UI: drop PDF (or images) on a space
  UI->>C: upload → job
  C->>C: render pages · find picture regions · OCR captions
  C-->>UI: progress, then review grid
  D->>UI: accept / adjust crop / whole page / reject
  UI->>C: confirm with target = model + space
  C->>S: store crops (private)
  C-->>UI: boards created (name from caption, order kept)
```

- The cutter is **shared**: the library and other importers use the same backend (`pdf2.py`, with `pdf1*.py` and `pdf3_*.py` helpers) and the same review UI (`VvPdf.jsx`, `pdfParts.jsx`, `pdfDrop.jsx`, `pdfPage.jsx`).
- It cuts automatically, with OCR, crop adjustment, a whole-page option and retry.
- A "Read with AI" step is available but **optional and paid**. It sits behind its own cap and is off unless a staff member taps it.
- Direct image upload skips the cutter.
- Boards can be renamed, reordered and archived. Archived boards are hidden from meetings.

## Home Jewels

Home Jewels are decor accessories (urli, candles, clocks, lamps, mirrors, sculptures, trays, vases, wall art…) kept in their own library (`hj_items`), outside Specific and World of Aesthetics. Staff screen: Studio → Home Jewels (`pages/hj1/HomeJewels.jsx`).

**Sources**
- Owner and Designer uploads: pictures, each with a category and tags, or PDFs that go through the shared cutter.
- Pinterest-reviewed imports.
- Free-licence sources (licence and credit recorded per picture).

**Understanding.** Each jewel has a title, a one-line description and seven tags (category, room(s), style, material, colour palette, placement — ceiling / wall / table / floor / entry — and size — small / medium / statement), plus a quality score. Duplicates are found by file hash and look-alikes.

**Review queue.**
- Nothing reaches a family until a jewel is **approved** in the Studio review queue (Owner / Designer).
- A content review (CONT1) can hide weak items in one audited batch with Undo. Families who hearted them keep seeing them.

**Order in the meeting.** Within a category row, jewels go best first: quality, then newest, with Pinterest-reviewed and Owner uploads before free-source items.

**Owner switches**
- "Home Jewels chapter": shows or hides the whole chapter.
- "Room complete moment".
- "Show Pinterest jewels": OFF hides Pinterest-sourced jewels from meetings.

**Prices.** The catalogue can carry price fields for estimating. They never leave the server on meeting, TV or book endpoints.

```
Studio › Home Jewels            [Upload pictures] [Upload PDF]  Show Pinterest jewels [on]
Review queue (42)   Approved (1,9xx)   Hidden (…)
┌────┐ ┌────┐ ┌────┐   Lamp · brass arc · Living room, Bedroom · warm · metal
│    │ │    │ │    │   [Approve] [Hide] [Edit tags]
└────┘ └────┘ └────┘
```

## Vibe boards ("World of Vibes")

The Vibe Board library brings together **every presentable board**: curated mood boards, Home Vibe boards, design boards, inspirational boards and colour palettes (`vibe_boards`, `boards`). Sources are managed in Studio (`pages/studio/VibeSources.jsx`, `GET /vb2/sources`, `POST /vb2/sources/recheck`).

- **Presentable only.** A board without a loadable picture, or one under 800 px, is left out of the meeting and listed in Studio with the reason.
- **Once only.** Duplicates by picture are collapsed (`vb1_lookalikes`).
- **Board products.** A board's products are grouped by category. A product with no picture shows as a neutral name tile, and staff can pick a picture for a board item from WoA once, for everyone (`/roomplan/{sid}/board-pick`).
- **Usage search.** Searching a vibe in Studio lists the families who chose it, with rooms and dates. Front desk sees masked phone numbers.
- **Board pictures are never altered.**

## Copy

Staff can take content from any flat, model, tower or project and put it into one or many targets (`copy1.py`, `/vv/copy/*`). The content can be all of it or a chosen part: spaces, categories, patterns, products, custom boards, links, plans.

```mermaid
flowchart LR
  SRC[Source: flat / model / tower / project] --> PICK[Choose parts]
  PICK --> TGT[Choose targets]
  TGT --> PRE[Preview per target space]
  PRE --> MODE{Conflict?}
  MODE -->|Skip| APPLY
  MODE -->|Replace| APPLY
  MODE -->|Alongside| APPLY
  APPLY[Apply · batch id] --> UNDO[Undo ≤ 30 days]
```

1. **Preview** (`POST /vv/copy/preview`) shows what will happen in each target space. Spaces are matched by name.
2. **Conflict mode** for spaces that already have items: **Skip**, **Replace** or **Alongside**.
3. **Apply** (`POST /vv/copy/apply`) reuses files and never duplicates them. Limits still apply: 20 boards and 10 patterns per space, with the overflow reported.
4. **History and Undo** (`GET /vv/copy/history`, `POST /vv/copy/batches/{bid}/undo`): every batch can be undone for 30 days, and a failed batch can be retried.
5. **Where used** (`GET /vv/copy/used-in/{iid}`) shows every target an item reached.
