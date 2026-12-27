# 6 · Staff setup

Everything a family sees is prepared on the **model** (flat type). Flats inherit from their model. Code entry points: `pages/vv/VeenaVatika.jsx` (project / tower overview), `pages/vv/VvTower.jsx`, `pages/vv/VvModel.jsx` (model and spaces), `pages/vv/VvCustomer.jsx` (family profile).

## Spaces

- A model has an ordered list of spaces (`key`, `name`, `type`, `L`, `W`, `H`).
- The order drives the meeting, Summary and book.
- The type (living, bedroom, kitchen…) drives what fits: looks, products, jewels.
- Renaming a space keeps its `key`, so hearts and notes stay attached.

## Patterns

A pattern is a reusable set of choices per space type (looks, products, finishes, colours). Applying a pattern to a model fills its spaces. Each pattern has revisions (`package_revs`), so one model can move to a newer revision while others stay put.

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

A catalogue of decor accessories (`hj_items`), each tagged with the space types it suits. Staff curate which jewels show for a model. In the meeting, jewels appear per space and can be hearted like everything else. Price fields exist in the catalogue for estimating but never leave the server on meeting endpoints.

## Vibe boards ("World of Vibes")

General inspiration boards (`vibe_boards`) that are not tied to a flat, imported from sources in Studio (`pages/studio/VibeSources.jsx`). They appear as the second tab in the meeting's InDesign chapter.

## Copy

Setup can be copied from one model or flat to another (`copy1.py`). Spaces are matched by name.

1. **Preview** shows what will happen in each space.
2. **Conflict mode** decides what to do when the target space already has items: **Skip**, **Replace** or **Alongside**.
3. Files are reused, not duplicated.
4. Limits still apply (20 boards per space).
5. Every copy can be **undone for 30 days** (`copy_batches`).
