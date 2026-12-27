# 8 · Hearts, Keep, notes, Confirm, versions, design book

## Reactions

| Action | Effect | Stored in |
|---|---|---|
| Heart ♥ | "I love this" for a space (or Whole home) | `card1_selections` (`state: heart`) |
| Keep | "Save for later", not part of Confirm | `card1_selections` (`state: keep`) |
| Note | Text on a space or an item (family or staff voice) | `step_notes` / `sum_notes` |

Rules:
- Only one look can be hearted per space. Boards, products and jewels can be hearted many times.
- Board hearts always file under the board's space.
- Undo restores the exact previous state.

## Heart hub & Summary

The **Heart hub** (`present2/HeartHub.jsx`) groups everything hearted by space, in model order, with notes inline. **Summary** (`present2/VvSummary.jsx`) is the calm read-back before Confirm: per space, the chosen look, boards, products, jewels and colours, plus notes and the family's own words. No prices.

## Confirm → version

```mermaid
flowchart LR
  H[hearts + notes] --> SIG[sel_sig]
  SIG -->|changed since last version| V[new version n+1<br/>snapshot frozen]
  SIG -->|unchanged| SAME[stay on version n]
  V --> B[design book job]
```

- **Confirm** computes `sel_sig`. A new version is created only if `sel_sig` has changed since the last version.
- The version stores a **snapshot** (spaces, sizes, hearts, notes and the item names and image references needed) so nothing later can change it.
- Older versions stay readable.

## Design book

The book is built only from a frozen version (`meet3.py` → `design3.py` + `design3_pdf.py` for the current layout; `book1*.py` / `book2.py` is the classic layout). A Studio switch (`settings.new_design`) chooses the layout, which is on by default. Books already built never change.

The book has these parts, in order:
- Cover: a hero image not used elsewhere in the book.
- Contents.
- Home table: spaces with ft-in and metre sizes.
- For each space:
  - an opener with a hero, one image per book with no repeats;
  - "The look", which is the space's own chosen look and is left out if none was chosen;
  - details of the chosen items;
  - "Chosen colours & finishes", a strip of labelled colour swatches (colour-only items never get photo blocks).
- Family feedback (notes).
- Closing / contact page.

Boards:
- The most recently hearted board in a space is that space's hero.
- Other hearted boards follow in the space's section.

Typical size: about 25 pages and 5 MB, built in about 5–7 s. There are **no amounts anywhere.**

Flow on the family profile (`components/cus/ConfirmedSelections.jsx`): **Confirmed selections → Create PDF → Download / Make again**. The PDF streams through an authenticated endpoint.
