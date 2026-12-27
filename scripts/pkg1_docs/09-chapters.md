# 9 · Chapter-by-chapter guide

This is the heart of the book. Each chapter is described the same way:

- **Purpose**
- **What the family sees**
- **Interactions**
- **Staff control** (switches)
- **Data** (endpoints and collections)
- **TV**
- **Edge cases**
- an ASCII wireframe

Paths are under `/api`. `{sid}` is the meeting (session) id, `{fid}` the family id and `{mid}` the model id.

## 9.0 The meeting frame (all chapters)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [logo]  Welcome · Your home · InDesign · Inspiration · Home Jewels ·         │
│         Heart · Summary                     Notes · 3   ⋯   [End meeting]    │
├──────────────────────────────────────────────────────────────────────────────┤
│  ‹ Back   InDesign › Home ♥ › Living room                (breadcrumb)        │
│                                                                              │
│                         chapter content                                      │
│                                                                              │
│  (TV connected · End TV session)                         toast: Saved · Undo │
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Chapter bar.** Order: Welcome · Your home · InDesign · Inspiration · Home Jewels · Heart · Summary.
  - The internal keys are `welcome`, `flat`, `indesign`, `inspiration`, `jewels`, `customise` (labelled "Heart") and `review` (labelled "Summary").
  - Keys never change, so saved meetings and the TV keep working when labels change.
  - Home Jewels appears only while approved jewels exist and the Owner switch is on.
  - Every chapter tap is saved with `PATCH /present/{sid}` (`chapter`, `sub`, `focus`). Reopening a meeting resumes the chapter, sub-tab and space.
- **Back and breadcrumbs.**
  - Every drill-down (a space, a row's "Show all", a viewer, a board) shows a ‹ Back control and a breadcrumb or title.
  - The phone or browser back button closes one level at a time.
  - Pressing back at the top level of a chapter asks **"Leave the meeting?"** ("Everything chosen so far is saved." Stay / Leave). Leave returns to the family's profile.
- **Notes · N.** Every step except Welcome has a Notes control showing its point count. It opens a light panel of numbered points for that step without leaving it.
  - In room-wise steps (Your home, Pattern, Specific, Inspirational, WoA, Products, Home Jewels, Heart) a new note is filed under the current room, with "Whole home" as the other choice.
  - Data: `GET /note2/{sid}`, `PUT /note2/{sid}/step`, `PUT /note2/{sid}/item`, `POST /note2/{sid}/undo`.
- **⋯ staff menu.** TV pairing, link a flat and other staff-only tools sit here. A chapter shows at most three main buttons.
- **TV pairing.**
  1. ⋯ → Show on TV creates a **6-digit code valid for 10 minutes** (`POST /present/{sid}/tv`).
  2. On the TV, open `/tv` and enter the code (`POST /public/tv/claim`). That returns a read-only token scoped to this meeting.
  3. The TV polls `GET /public/tv/state` about twice a second.
  - "End TV session" (`POST /present/{sid}/tv/end`) or "End meeting" (`POST /present/{sid}/end`) revokes the token.
  - The TV never goes blank: with nothing to mirror it shows "<Family> · Waiting for the presentation".
- **Undo toasts.** Hearts, removals, moves and Keep switches show a toast with Undo for **10 seconds**. Side panels close when their action fires, so the toast can always be clicked.
- **Errors.** Plain words, one action and a Ref, for example "Couldn't save — try again. Ref VV-…". The Ref is in the server log with its stack trace.
- **End meeting.** Shows a meeting summary (minutes, chapters visited) and logs it on the family.

## 9.1 Welcome

**Purpose.** Open the meeting with the family's own tower and project, moving by itself.

**What the family sees.**
- A full-bleed stage.
- A slim **walkthrough bar** on top: the VV logo at the left, "Project · Tower" beside it on one line (truncated with "…"), and full-screen and "Not loading?" at the right.
- Below it, the flat's walkthrough playing in **Auto walk**.
- Nothing sits on the walkthrough itself, so its own controls and 2D mini-plan stay fully visible.

```
┌──────────────────────────────────────────────────────────────────────┐
│ [VV]  Project name · Tower                    Not loading?   ⛶       │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│            walkthrough (iframe, Auto walk, full bleed ≥ 82vh)        │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

**Interactions.**
- Full screen.
- "Not loading?" steps to the next source: the walkthrough, then the stored hosted fallback, then "Walkthrough unavailable" with **Continue**.
- If nothing has loaded after 20 s, it steps on by itself.

**Source resolution.**
- The flat's walkthrough is resolved flat → model → tower → project.
- A VV-hosted Experience collection opens in the in-app viewer. An external link opens with its auto-walk deep link.
- With no walkthrough at all, the studio's own Experience Centre walkthrough plays, and otherwise the welcome film stage.

**Staff control.** The walkthrough links are set on the tower, project or model (`PUT /vv/towers/{tid}/walkthrough`, `PUT /vv/projects/{sid}/walkthrough`, `PUT /vv/models/{mid}/walkthrough`).

**Data.** `GET /present/{sid}` and the pack (`GET /vv/flats/{fid}/pack`).

**TV.** The same walkthrough in the same mode, with the same logo placement and no controls.

**Edge cases.**
- Media fails → fallback, then "unavailable — Continue". The meeting is never blocked.
- Embeds are sandboxed and never open a new tab.

## 9.2 Your home (+ walkthrough bar)

**Purpose.** Show only this flat: what it is, how big each space is, and its plans and photos.

**What the family sees.**
- Code, tower, floor and flat type.
- Spaces with sizes in **ft-in and metres** (for example `12′ 6″ × 10′ · 3.81 × 3.05 m`).
- 2D and 3D plans with download.
- The same walkthrough bar and player as Welcome, opened on **Gallery**.

```
┌──────────────────────────────────────────────────────────────────────┐
│ [VV]  Project · Tower                                   ⛶            │
├──────────────────────────────────────────────────────────────────────┤
│   gallery player (full screen, ≥ 82vh)                               │
├──────────────────────────────────────────────────────────────────────┤
│ Flat T-1203 · Floor 12 · 3 BHK                                       │
│ Living room   14′ × 12′ 6″    Kitchen  10′ × 8′    Master  13′ × 12′ │
│ [2D plan ↓]  [3D plan ↓]                                             │
└──────────────────────────────────────────────────────────────────────┘
```

**Interactions.**
- Play the gallery and open plans.
- Staff can edit room sizes for **this family's copy only**. The model is never changed.
- Lengths are entered as feet + inches in two boxes (`04-measurements.md`).

**Staff control.** The gallery and walkthrough links are on the model. Studio shows each model's photo import status.

**Data.** `GET /present2/{sid}/home`, `GET /present2/{sid}/gallery` and the pack.

**TV.** The gallery, with a calm "Your home" column of spaces and sizes beside it (never on top of it). A space with no size shows "Size to be measured".

**Edge cases.**
- A model with a gallery link but no imported photos starts a background import once. Meanwhile it shows "Getting the photos ready…" full screen and switches to the player when ready, without a reload.
- Three failed imports wait 6 hours before trying again.
- No photos → the embedded walkthrough fills the frame.
- No flat linked → "Link the family's flat" (⋯ → Link flat, `POST /present/{sid}/link-flat`). Everything chosen so far stays.

## 9.3 InDesign — Home ♥ and World of Vibes

**Purpose.** Choose the look of each room, either from boards made for this flat (Home ♥) or from the studio's vibe library (World of Vibes).

**Sub-tabs.**
- **Home ♥** comes first and is the default when the flat's model has any custom boards. Without boards the tab is absent.
- **World of Vibes** is always present.
- The older five sub-tabs (Designs · Inspiration · Home Vibe · Room by Room · Colours) are hidden, not deleted. The Owner can bring them back (`GET/PATCH /vb1/settings` → `legacy_tabs`).

### Home ♥

```
┌──────────────────────────────────────────────────────────────────────┐
│  [Home ♥]  World of Vibes                                            │
│  Living room                                                         │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐  →  (horizontal scroll)         │
│  │board │ │board♥│ │board │ │board │                                 │
│  └──────┘ └──────┘ └──────┘ └──────┘                                 │
│  Master bedroom                                                      │
│  ┌──────┐ ┌──────┐                                                   │
│  └──────┘ └──────┘                                                   │
│  (spaces with no boards are not shown)                               │
└──────────────────────────────────────────────────────────────────────┘
```

- Spaces run vertically in model order and the boards of each space horizontally. Empty spaces are hidden.
- A board opens in the shared board viewer:
  - the image is shown whole (contain, never cropped);
  - tools: ♥, Add note, ‹ › within the space, zoom, full screen, Back.
  - Tools that need data a board doesn't have (for example tagged products) are hidden, not shown empty.
- **♥ on a board saves at once to the board's own space**, with no room picker. Tapping it again offers "Saved for <space>", Remove and Add note.
- **Several boards can be hearted in the same space.** Boards do not follow the one-look rule.
- Data: `GET /vv/families/{fid}/home-boards?unit_id=…`; the heart is `POST /card1/{sid}/heart` with key `hboard:<id>`, and `unheart` / `undo`.
- TV: the open board whole with "Home ♥ · <space> · n of N" and the ♥ chip; otherwise the spaces' rows.

### World of Vibes (Vibe Board)

```
┌──────────────────────────────────────────────────────────────────────┐
│  Home ♥  [World of Vibes]     colour ▾  room ▾  style ▾  🔍 search   │
│  Calm neutrals                                         Show All →    │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐                         │
│  Warm woods                                            Show All →    │
│  ┌────────┐ ┌────────┐ ┌────────┐                                    │
└──────────────────────────────────────────────────────────────────────┘
 board opened:
┌──────────────────────────────────────────────────────────────────────┐
│ ‹ Back   World of Vibes › Calm neutrals › Board name                 │
│ ┌───────────────────────────────┐  Products in this board            │
│ │   board picture (unchanged)   │  Sofa · Coffee table · Rug …       │
│ └───────────────────────────────┘  [ Use this vibe ]                 │
└──────────────────────────────────────────────────────────────────────┘
```

- Boards (curated mood boards, inspirational boards, colour palettes) come in sectioned rows of large cards, each appearing once.
- **Show All** opens a 5 × 5 grid of that row inside the meeting.
- Filters: colour, room and style, plus free search. A search for "burgundy" finds burgundy boards.
- An opened board shows its picture **unchanged** and its products grouped by category (name plus picture, or a neutral name tile). A board with no products says "No products listed for this board".
- **Use this vibe** asks "For which room?" (this flat's rooms plus Whole home):
  - It sets the board as that room's **look**, replacing an earlier look with Undo.
  - A Whole home board fills every room that has no board of its own, using the products that fit the room. A room's own board wins over the Whole home board.
  - A hearted product replaces the board's product of the same category in **that room only**.
  - Palettes carry colours only and add no products.
- Data: `GET /vb1/boards`, `GET /vb1/boards/{code}`, `GET /vb1/{sid}/state`, `GET /vb1/room-fit`. The heart goes through card1 as a look.
- TV: the same row, Show All page or open board within 2 s.
- Edge cases: a board without a loadable picture, or one under 800 px, is not shown, and Studio lists it with the reason.

**Staff control (InDesign).**
- InDesign view (classic or cards), legacy tabs and the content itself are all set in Studio.
- Home ♥ boards are set up per model space (`06-staff-setup.md`).

## 9.4 Inspiration — Pattern

The Inspiration chapter has a sticky toggle bar **Pattern · Specific · Inspirational · World of Aesthetics** (Pattern first). Its section tabs stay visible in every drill-down.

**Purpose.** Pick the overall look of each space from its overview pictures.

```
┌──────────────────────────────────────────────────────────────────────┐
│ [Pattern] Specific  Inspirational  World of Aesthetics               │
│ Living room ✓   Kitchen Default   Master bedroom   Kids room   …     │
│ ┌─────────────────────┐ ┌─────────────────────┐                      │
│ │ overview picture  ♥ │ │ overview picture ⓘ♥ │   (≥ 460 px cards)   │
│ └─────────────────────┘ └─────────────────────┘                      │
│ Auto-advance to next space  [on]                                     │
└──────────────────────────────────────────────────────────────────────┘
```

**What the family sees.**
- The flat's spaces as chips, in model order:
  - "✓" when the space has a hearted pattern;
  - "Default" while it uses the In-walkthrough pattern.
- The chosen space's 3–10 pattern cards. Cards are image-only with ⓘ and ♥.

**Interactions.**
- Tap a card → full-screen viewer (swipe or ←/→, with 3 items prefetched on each side).
- ⓘ → details: title, notes, space, size, source. Only fields that exist are shown, else "No details yet".
- ♥ → saved as that space's pattern with the chip "♥ <space>". A second pattern **replaces** the first with "Replaced · Undo".
- **Auto-advance** (on by default) moves to the next space without a pattern 600 ms after a heart.
- Add note on a hearted card.

**Staff control.** Patterns are uploaded per model space, shared at tower or project for a space name, and can be hidden per flat (`06-staff-setup.md`).

**Data.** `GET /card1/{sid}/inspo?space=<id>`, `POST /card1/{sid}/heart | unheart | undo`.

**TV.** Same tab, space and open card within 2 s.

**Edge cases.**
- An empty space shows "No patterns for this room yet".
- A flat with no model or no VV content shows the older Inspiration content with "Patterns for this home are coming soon".
- Archived patterns are not offered. An earlier heart on one stays, with the chip "No longer available".

## 9.5 Inspiration — Specific

**Purpose.** For each space, choose a product in each of its product categories.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Pattern [Specific] Inspirational  World of Aesthetics                │
│ Living room 3/6   Kitchen 1/4   Master bedroom 0/5  …   Hearted only │
│ ┌─────┐ chosen pattern (small)                                       │
│ Sofa ▾ │ TV unit │ Coffee table │ Rug │ …    (category bar, WoA style)│
│ Sofa                                                   Show all (37) │
│ ┌────┐┌────┐┌────┐┌────┐┌────┐  →                     (≥ 286 px)    │
│ TV unit                                                Show all (12) │
│ ┌────┐┌────┐┌────┐  →                                                │
└──────────────────────────────────────────────────────────────────────┘
```

**What the family sees.**
- The same space chips, with progress "<chosen>/<categories>".
- The space's chosen (or default) pattern as a small card at the top.
- The categories in the same horizontal category bar and row style as World of Aesthetics.
- Each category is a row of compact cards. Rows can be minimised or maximised one at a time.
- The first 12 cards load at once; the rest load on scroll or with "Show all (n)".

**Interactions.**
- ♥ a product → saved for that space and category ("♥ <space>").
- In a category that is not "allow several", a second pick **replaces** the first with Undo.
- **Also use in…** saves the same product for other spaces.
- **Hearted only** filters each row to hearted cards.
- ⓘ details show size W × D × H in ft-in and m, material/finish, notes and source.

**Data.** `GET /card1/{sid}/inspo`, plus heart / unheart / undo. The categories come from the model space (`allow_several` per category).

**TV.** Same space, row and card.

**Edge cases.**
- A category with no items shows "No items in this category yet", with the staff-only hint "Add in Studio".
- A category with no pick shows its In-walkthrough item as "Default"; with neither it shows "Not chosen".

## 9.6 Inspiration — Inspirational (+ False ceiling swap)

**Purpose.** Ideas from the shared picture pool and from other homes, outside what was made for this flat.

**What the family sees.**
- Cards grouped by product category, each with a small source label: "Pool", "From <tower> · <model>" or "World of Aesthetics".
- Items already resolved for this flat are left out.
- Duplicates (same file sha256) show once.
- The default order puts items for this flat's spaces and its chosen patterns' style first.

**Interactions.**
- ♥ opens the heart sheet with the current room on and a product-category picker, prefilled when the category is known.
  - If no category is known, Save stays disabled until one is chosen.
  - Boards and vibes also offer "Use as room look" and "Whole home".
- A pick made here counts in Specific's progress for that room and category, and shows in Heart and Summary with its source label.

**False ceiling swap (Owner switch, default ON).**
- While ON, Inspirational's *False ceiling* row shows the WoA false-ceiling cards, and WoA's *False ceiling* row shows the former Inspirational pictures.
- While OFF, both show their own content.
- It applies only to the Inspiration chapter (`insp6`).

**Data.** `GET /card1/{sid}/inspirational?warm=true` (opens fast), heart / unheart / undo, `insp6` settings.

**TV.** Same tab, filter and open card. No family names or flat codes.

**Edge cases.** An empty category row is hidden. A broken image shows a neutral placeholder with the title.

## 9.7 Inspiration — World of Aesthetics

**Purpose.** Browse the studio's full catalogue of room scenes and products inside the meeting.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Pattern  Specific  Inspirational [World of Aesthetics]  🔍 category  │
│ Sofa · TV unit · Bed · Headboard · False ceiling · Kitchen · …       │
│ Sofa                                                   Show all (80) │
│ ┌────┐┌────┐┌────┐┌────┐  →                                          │
└──────────────────────────────────────────────────────────────────────┘
```

**What the family sees.**
- Category aisles in a fixed, room-friendly order. Main items come first: Sofa, TV unit, Bed, Headboard, False ceiling, Kitchen, Wardrobe, Dining, Pooja, Study, Crockery, Shoe rack, then the rest.
- Look-alike aisles (synonyms) are merged.
- The category chips stay visible under the chapter bar while scrolling, and tapping a chip scrolls to its aisle.

**Interactions.**
- The **category search** suggests matching categories, including synonyms, main items first. With no match it shows "No category matches '<text>'" with Clear.
- ♥ uses the same heart sheet (room plus category). The heart appears in Heart and Summary for that room.

**Data.** `GET /card1/{sid}/cards/woa` and heart / unheart / undo.

**TV.** Same aisle and open item.

**Edge cases.** Items hidden by a content review (CONT1) don't show, except to a family that hearted them before the hide.

## 9.8 Products / Customise ("Items & swaps")

**Purpose.** For families whose flat comes from an older layout (a flat type rather than a VV model), adjust the chosen design item by item.

**Where.**
- Heart chapter → sub-tab **Items & swaps**. Its notes step is `products`.
- VV families choose products in Specific and WoA instead.

```
┌──────────────────────────────────────────────────────────────────────┐
│ [Heart]  Items & swaps                                               │
│ Living room                                                          │
│  Sofa — 3-seater fabric              [on]   Options ▾                │
│  TV unit — fluted walnut             [off]  Not taking               │
│  + Add  (pick a category → library items, or a custom item by name)  │
└──────────────────────────────────────────────────────────────────────┘
```

**Interactions.**
- Every item has an on/off switch. Off keeps it greyed as "Not taking" and leaves it out of the book.
- **Options** offers fitting alternatives:
  - "Matches this design" first, then "More from our library";
  - only sizes that fit the room, or "Size to be confirmed".
- **+ Add** picks a category and then an item, or adds a **Custom item** by name, with remarks and an optional photo.

**Data.** The customise endpoints of the older layout flow (`customise`, `fit`). Choices are stored on the family's selection record and never rewritten by the Heart hub.

**TV.** The room and item in focus. No amounts.

## 9.9 Colours

**Purpose.** Choose a colour palette per room.

**Where.**
- Older (flat-type) families get the Colours chapter (key `moodboards`).
- For VV families, colours come with vibe boards (palettes in World of Vibes), or from the legacy InDesign → Colours sub-tab when the Owner restores the legacy tabs.

**What the family sees.**
- "Colours for your home — the design comes from InDesign, the colours from these boards".
- Each room in scope with a row of mood boards. Tapping one sets its 4–6 named colours for that room, shown as large swatches.
- Staff can remove a colour or add one from the board.

**Data.** The mood-board chapter endpoints. The room palette is carried into Summary and the book as a colours line or swatch strip.

**TV.** The chosen board and its swatches.

**Edge cases.** With no design chosen, colours can still be picked. Staff alone see "Choose a design to match colours to it".

## 9.10 Home Jewels

**Purpose.** The finishing touches: decor accessories per room.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Living room · Master bedroom · Kitchen · … · Whole home   ▦ grid     │
│ ┌──────────── hero ────────────┐  Little things that make           │
│ └──────────────────────────────┘  Living room yours                  │
│ Brass urli                                            Show all (14)  │
│ ┌────┐┌────┐┌────┐┌────┐  →                                          │
│ Lamps                                                 Show all (22)  │
│ ┌────┐┌────┐┌────┐  →                                                │
│ Your jewels: ○ ○ ○                                                   │
└──────────────────────────────────────────────────────────────────────┘
 Show all:  ‹ Back   Home Jewels › Lamps      (grid of every lamp)
```

**What the family sees.**
- Room chips (the flat's rooms plus Whole home).
- A hero image with "Little things that make <Room> yours".
- **One horizontal row per category** (Brass urli, Candles, Clocks, Lamps, Mirrors, Sculptures, Trays, Vases, Wall art…). Each row is ordered best first: quality, then newest, with Pinterest-reviewed and Owner uploads ahead of weaker free-source items.
- Each row has **Show all (N)**. A row with 0 jewels for the room is hidden.
- "Goes with your pattern" ranks jewels matching the room's pattern style and palette first.
- A "Your jewels" tray of the room's hearted jewels.

**Interactions.**
- **Show all** opens a grid of that category with the breadcrumb "Home Jewels › <Category>". Back returns to the rows at the same scroll position.
- Category chip → that category's row with its Show all.
- Filter chips; with no match it shows "Nothing matches — Clear filters". The grid toggle gives an editorial grid.
- The viewer shows title, description and "Photo: <author> · <licence>".
- ♥ opens the room picker with the room on screen preselected. **A room accepts many jewels.** Save and remove have Undo for 10 s.
- **Room complete:** when a family action brings a room with at least one heart to 0 "to choose", the TV shows "<Room> is complete" for 4 s. This happens at most once per room per meeting and never on page load.

**Staff control.**
- Owner switches: "Home Jewels chapter" (hiding it never deletes hearts; a meeting on the chapter keeps it until it moves on), "Room complete moment" and "Show Pinterest jewels".
- Only approved jewels appear.

**Data.** `GET /hj3/{sid}/store`, `GET/PUT /hj3/settings`, card1 heart / unheart / undo.

**TV.** The same rows and Show all layout, read-only.

**Edge cases.** A room with no matching jewels shows "No jewels for this room yet".

## 9.11 Heart

**Purpose.** One hub of every heart, room by room.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Heart                     24 hearts · 3 to choose   [Confirm]        │
│ Living room                                   5 ♥ · 1 to choose      │
│   Look:     Board "Calm neutrals"             Change                 │
│   Pattern:  ♥ overview 3                      Change                 │
│   Sofa:     ♥ 3-seater                        Change                 │
│   TV unit:  Default (In walkthrough)          Choose                 │
│   Rug:      Not chosen                        Choose                 │
│   Jewels:   ○ ○        See Home Jewels for Living room               │
│ Whole home                                                           │
│   ♥ palette "Sand & sage"                                            │
│                                   [Confirm]  Confirmed · version 2   │
└──────────────────────────────────────────────────────────────────────┘
```

**What the family sees.**
- One section per room in model order, then Whole home.
- Each room has: hearted looks (boards, vibes, palettes, WoA boards); the Pattern and each product category as chosen, "Default" or "Not chosen"; hearted Inspiration picks; and jewels.
- Headers show "<n> ♥" and "<m> to choose". The top shows "<N> hearts · <M> to choose".
- Older (legacy) picks carry an "Earlier pick" tag.

**Interactions.**
- **Choose / Change** opens Inspiration at that room and category. "Back to Heart" returns to the same room and scroll position.
- Tap a pick → large viewer stepping within the room.
- Remove (Undo 10 s).
- **Move** to another room (Undo). If the move would break the one-pattern or one-per-category rule, it asks "Replace <old> in <room>?".
- **Confirm** (header and bottom) is the shared confirm (9.12). It is never hidden or silently disabled.

**Data.** `GET /hrt1/{sid}/heart`, `POST /hrt1/{sid}/remove | move | undo`, `POST /card1/{sid}/confirm`.

**TV.** The room in view and the open pick within 2 s.

**Edge cases.**
- With no hearts: "No hearts yet — tap ♥ on anything you love".
- Older families keep their own rooms (from the layout) and the "Items & swaps" sub-tab. Their data is never rewritten.

## 9.12 Summary + Final confirmation

**Purpose.** A calm read-back of everything, then freeze it.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Summary — Your choices                                               │
│ Living room                                                          │
│   Look · Pattern · Products …                                        │
│   Products from the vibe                                             │
│     Sofa — linen 3-seater                    Keep [on]               │
│     Floor lamp — brass arc                   Keep [off]  Rejected    │
│ Notes (Living room)  1. … 2. …                       Saved · 11:42   │
│ Remarks             1. …                                             │
│ From the family     (uploads: pictures / PDFs)                       │
│                                       [ Final confirmation ]         │
└──────────────────────────────────────────────────────────────────────┘
```

**What the family sees.**
- "Your choices" per room, with each product's source (the room's vibe first).
- Under each room, **Products from the vibe** with a **Keep** switch per product.
- Step and item notes grouped by step and room; the per-room Notes; numbered **Remarks**.
- "From the family" uploads.
- Friendly category names, never raw upper-case labels.

**Interactions.**
- **Keep** is ON by default. OFF marks the product **Rejected** and drops it from the room plan. ON restores it. Both have Undo and both re-enable Confirm. (`POST /roomplan/{sid}/skip | tick`)
- **Notes:**
  - Enter starts the next numbered point, and Backspace on an empty point removes it.
  - Each room has its own Save ("Saved · <time>") and an "Unsaved changes" mark.
  - Leaving with unsaved notes asks "Save <Room> notes?".
  - A point with an amount is stored as typed, with the hint "Amounts never print in the book or show on TV". (`GET /note1/{sid}`, `PUT /note1/{sid}/{key}`)
- **Final confirmation** opens a sheet ("Confirm these choices?"). Accepting freezes version N exactly as Heart's Confirm does: the same endpoint, `POST /card1/{sid}/confirm`.
  - If items are "Not chosen", the sheet lists them with **Confirm anyway** and **Keep choosing**.
  - Success: "Confirmed · version N". Unchanged since the last version: "Confirmed · version N · nothing new to confirm", with the button visibly disabled.
  - Double taps or two devices create exactly one version.
- No PDF is built in the meeting. The book is made later on the family profile (Confirmed selections → Create PDF, Download, Make again).
- With the Owner switch "PDF in meeting" ON, the older in-meeting draft and book controls come back (`GET/PATCH /meet3/settings`).

**TV.** The Summary choices and the version badge. **Never notes or remarks.**

**Edge cases.**
- No flat linked → "Link the family's flat to this meeting to confirm" with a Link flat button.
- A flat but no model, or no hearts at all, still confirms.
- Server failure → "Couldn't confirm · Ref <x> · Retry", with every selection unchanged.
- Confirm from the TV or a non-staff session → 403.
- A new version shows in the family profile's Confirmed selections within 5 s.
