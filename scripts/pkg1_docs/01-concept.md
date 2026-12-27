# 1 · Concept

## The idea

Furnishing a new flat means making hundreds of small choices, and families get lost in catalogues. The presentation module turns those choices into a **guided meeting about their own home**:

- Everything shown is resolved for **their flat**: its model (layout), its spaces in order, its measurements, and the content prepared for that flat, its tower or its project.
- The family reacts as they go:
  - a **heart ♥** means "this is what I want for this space";
  - a **note** says what they want changed;
  - in the Summary, products that came with a chosen vibe can be kept or rejected (**Keep** / **Rejected**).
- At the end staff press **Confirm** (or **Final confirmation** in the Summary). That freezes a numbered **version** of every choice and note.
- From any version, staff can later make a **design book** PDF on the family's profile.
- **Amounts never appear** in the meeting, on the TV or in the book. Money is a separate conversation that lives outside this module.

The meeting is run by a staff member on a tablet or laptop, usually with a paired **TV** in the showroom. The TV mirrors what the tablet shows, read-only.

## Vocabulary

Every definition below has been checked against the code (module names in brackets).

| Word | Meaning |
|---|---|
| **Project** | A residential development (a "society"). It has towers. Shared content can sit at project level. |
| **Tower** | A building in a project. It has flats, and can hold a walkthrough link and shared content. |
| **Model** | A flat layout (for example "3 BHK Type C"). Many flats of a tower share one model. Most staff setup happens on the model. (`mod1`) |
| **Flat (unit)** | One home: tower plus number, linked to a model and, once sold, to a family. A flat can hide individual items of its model. |
| **Space** | A room or zone of a model (Living room, Kitchen, Master bedroom, Balcony…), with an order and a size (L × W in feet). The meeting, the Summary and the book follow this order. |
| **Pack** | Everything resolved for one flat: walkthrough, gallery, plans, spaces, patterns, products, boards. Resolution runs flat → model → tower → project. (`GET /api/vv/flats/{id}/pack`) |
| **Family** | The customer household linked to a flat (stored as a `projects` record of kind `family`). |
| **Meeting (session)** | One presentation for one family: current chapter, sub-tab and focus. Saved, so it can be reopened where it stopped. (`present_sessions`) |
| **Walkthrough** | The tower's or model's virtual tour (360°, guided walk, gallery, plans, film). Welcome plays it in *Auto walk*; Your home opens it on *Gallery*. |
| **Home ♥ (custom boards)** | Design boards a designer made in InDesign for one model space, uploaded as pictures or cut out of a PDF. Up to 20 per space, and several may be hearted. Shown first in the InDesign chapter when the flat has any. (`ind4`, `vv_items` kind `board`) |
| **World of Vibes (Vibe Board)** | The library of curated mood boards, inspirational boards and colour palettes. "Use this vibe" sets a board as the **look** of one room or of the whole home, and the board's products then fill that room's plan. (`vb1`, `vb2`) |
| **Look** | The overall design direction chosen for a room: a vibe board, design, palette or other "room look". Only **one look per room**; a new look replaces the old one with Undo. Home ♥ boards are exempt. |
| **Pattern** | The **Pattern** step of the Inspiration chapter: overview pictures of a whole space (sofa, TV unit, wardrobe… all in one image), uploaded per **model space**, 3 to 10 per space. Spaces run vertically and pictures horizontally. One picture can be marked "In walkthrough" as the default. Patterns can be shared at tower or project level for a space name and hidden for individual flats. **One pattern per space** can be hearted. (`pat1`, `vv_items` kind `pattern`) |
| **Specific** | Products made or chosen for this flat, grouped by the space's **product categories** (Sofa, TV unit, Bed…). One pick per category per space unless the category "allows several". A category with no pick shows its In-walkthrough item as "Default". (`spec1`, `prod1`) |
| **Inspirational** | Pictures from the shared pool and "From other homes" (other towers and models), grouped by product category, each with a source label. Never shows another family. (`pool1`, `insp1`) |
| **World of Aesthetics (WoA)** | The studio's large catalogue of room scenes and products, in category aisles (main items first). Items can be hearted for a room and category. |
| **Home Jewels** | Decor accessories (urli, lamps, clocks, mirrors, wall art…) per room, in one horizontal row per category with "Show all". A room accepts many jewels. (`hj1`, `hj3`) |
| **Heart ♥** | Selecting an item for a room (or "Whole home"). Saved at once, with Undo for 10 s. Stored per family, flat and room. (`card1`) |
| **Keep / Rejected** | The Summary's per-product switch for **products that came with a vibe**. Under each room, "Products from the vibe" lists them with Keep ON by default. Switching it OFF marks the product **Rejected** and drops it from the room plan; switching it back restores it. Both come with Undo. It is not a "save for later". (`meet3`, `card1_vibe_skips`) |
| **Heart (chapter)** | The hub of every heart, room by room in model order, then Whole home. Each VV room also shows its pattern and every product category as chosen, "Default" or "Not chosen". (`hrt1`) |
| **Summary** | The calm read-back: "Your choices" per room (with the vibe products' Keep switches), notes, remarks, family uploads and **Final confirmation**. (`book2`, `note1`, `note2`) |
| **Notes** | Numbered points. They can be filed under a step and room ("Notes · 3" control), attached to an item ("Add note"), or written in the Summary as per-room notes and Remarks. **Notes never show on the TV or a share link.** (`note1`, `note2`) |
| **Confirm / Final confirmation** | One shared action that freezes **version N** (with every heart, Keep switch, note and room plan). It is enabled again only when something has changed since. (`card1 /confirm`, `conf2`) |
| **Version** | An immutable snapshot of a confirmation. Old versions and their PDFs never change. |
| **Design book** | The PDF made from one version on the family's profile (Confirmed selections → Create PDF). It has no amounts. Two layouts exist, "New design book" (default) and classic. (`meet3`, `design3`, `book1`) |
| **TV** | A second browser opened at `/tv` and paired with a short code. It follows the meeting within 2 s and shows no staff controls, notes or amounts. |

## Shape of the system

```mermaid
flowchart LR
  subgraph Staff setup (Studio)
    P[Project / Tower / Model / Flat] --> S[Spaces + sizes]
    S --> PAT[Patterns per space]
    S --> SPEC[Specific products per category]
    S --> HB[Home ♥ boards<br/>pictures or PDF cutter]
    HJ[Home Jewels]
    VB[Vibe boards]
    CP[Copy to another flat / model]
  end
  subgraph Meeting (tablet)
    W[Welcome] --> YH[Your home]
    YH --> ID[InDesign<br/>Home ♥ · World of Vibes]
    ID --> IN[Inspiration<br/>Pattern · Specific · Inspirational · WoA]
    IN --> J[Home Jewels]
    J --> H[Heart]
    H --> SU[Summary<br/>Keep / Rejected · notes]
  end
  SU --> C[Confirm → version N<br/>frozen]
  H --> C
  C --> BK[Design book PDF<br/>family profile]
  ID -. mirrors .-> TV[TV /tv]
  IN -. mirrors .-> TV
  P --> W
```

## Principles to keep on the consumer site

1. **Their flat only.** Show only what resolves for the family's flat, and never content, names or hearts from another family.
2. **No amounts** in any presentation surface, the TV or the book (`10-business-rules.md`).
3. **Frozen means frozen.** Versions and books never change. A change becomes version N+1.
4. **Big pictures, few words.** One space at a time. Images are never stretched or cropped in viewers.
5. **Undo instead of "are you sure?".** Hearts, removals, Keep switches, copies and archives can all be undone.
6. **Plain errors.** Every failure says what happened in plain words, gives one action and carries a Ref code for support.
