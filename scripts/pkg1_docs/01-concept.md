# 1 · Concept

## The idea

Buying the interior of a new flat is a series of choices: which look for the living room, which wardrobe, which colour for the kids' room. Families get lost in catalogues. The presentation module turns those choices into a **guided meeting about their own home**:

- Everything shown belongs to **their flat**: its model, its spaces and its measurements.
- The family reacts as they go. A **heart** means "I love this", a **note** says what they want changed, and **Keep** saves something for later.
- At the end they **Confirm**. That freezes a **version** of their choices, and the version becomes a printable **design book**.
- **Prices never appear** in the meeting, on the TV or in the book. Money is a separate conversation, handled by estimating screens that sit outside this module.

## Vocabulary

| Word | Meaning |
|---|---|
| Project | A residential development. It has towers. |
| Tower | A building in a project. It has flats. |
| Model | A flat layout type (for example a 3 BHK of a given size). Many flats share one model. |
| Flat (unit) | One home: tower + number, linked to a model, optionally to a family. |
| Space | A room or zone of a model (Living, Kitchen, Master bedroom…). Spaces have an order, a type and dimensions. |
| Family | The customer household linked to a flat. |
| Pattern | A reusable setup of choices (looks, products, finishes) applied to a model's spaces. |
| Look | A styled design direction for a space (a picture plus a name and a description). Only one look per space can be hearted. |
| Custom board ("Home ♥") | A design board made for a model space, usually cut out of a designer's PDF. A space can hold up to 20, and several can be hearted. |
| Vibe board ("World of Vibes") | A general inspiration board, not tied to a flat. |
| Home Jewels | Decor accessories (lamps, art, rugs…) a family can heart for a space. |
| Heart | "I love this" on a look, board, product, jewel or picture, filed under a space or "Whole home". |
| Keep | "Save for later" without committing. |
| Note | Free text from the family or staff, attached to a space or to an item. |
| Confirm | Freezes the current hearts and notes into a numbered **version**. |
| Version | An immutable snapshot. Each version can produce a design book. |
| Design book | A PDF built only from one frozen version (cover, contents, home table, rooms, colours and finishes, family feedback, closing page). |
| Meeting / session | A live presentation for one family, run by staff on a tablet or laptop. |
| TV | A second screen that follows the meeting through a link code, read-only. |

## Shape of the system

```mermaid
flowchart LR
  subgraph Staff setup
    P[Project / Tower / Model] --> S[Spaces]
    S --> PAT[Patterns]
    S --> B[Custom boards<br/>PDF cutter]
    HJ[Home Jewels] --- S
    VB[Vibe boards]
  end
  subgraph Meeting
    M[Meeting for a family] --> CH[Chapters: Welcome · Home · InDesign · Inspiration · Jewels · Plans]
    CH --> H[Hearts / Keep / Notes]
    H --> SUM[Summary]
    SUM --> C[Confirm]
  end
  C --> V[Version n<br/>frozen]
  V --> BK[Design book PDF]
  M -. link code .-> TV[TV mirror]
  P --> M
  B --> CH
  VB --> CH
  HJ --> CH
```

## Principles to keep on the consumer site

1. **Everything belongs to their flat.** Only show what fits the family's own model, spaces and sizes.
2. **No prices** anywhere in this module (see `05-roles-privacy.md`).
3. **Frozen means frozen.** Old versions and old books never change. Changes create a new version.
4. **Fewer, larger choices.** Show one space at a time, with big imagery and the image never cropped.
5. **Undo instead of "are you sure?".** Every heart, removal and copy can be undone.
