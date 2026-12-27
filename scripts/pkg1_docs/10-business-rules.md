# 10 · Business rules

This is the full rule list the module enforces, numbered so the consumer site can reference each rule. Where a rule is enforced on the server, the consumer site must keep it on the server too.

## A. Money

- **A1 — No amounts, ever,** on any presentation surface (all chapters, cards, ⓘ details, viewers, heart sheets, Heart, Summary), on the TV, on share links or in the design book and PDFs. Endpoints that serve these surfaces leave price fields out (for example `hj_items` keeps price fields for estimating, and meeting endpoints never send them).
- **A2 — Amounts typed into notes** are stored exactly as typed.
  - The Summary shows the hint "Amounts never print in the book or show on TV".
  - The book prints any amount in notes or remarks as "(amount discussed)".
- **A3 — The older estimating view's `show_prices` session flag** belongs to the old (non-VV) flow only. Do not carry it into the consumer site.

## B. Notes

- **B1 — Notes never show** on the TV, share links, public pages or any microsite. `/public/tv/state` never carries notes.
- **B2 — Where notes go.**
  - Step notes are filed under the current step and room (or Whole home).
  - Item notes attach to a hearted or selected item. A small mark shows on any item with a note.
- **B3 — Un-hearting an item with a note** asks "Keep the note on this item?" (Keep / Delete).
- **B4 — Saving a note** stores it and shows "Saved · <time>". A failed save keeps the typed text and shows "Not saved · Retry" (or "Couldn't save — try again. Ref …").
- **B5 — Estimator** sees notes read-only.
- **B6 — Notes are frozen into each version**, and any note change after a confirmation enables Confirm for N+1.
- **B7 — Older remarks text** appears as point 1 of Remarks and is never deleted.

## C. Hearts and selections

- **C1 — One look per room.**
  - A room has at most one look: a vibe board "Use this vibe", a "Use as room look" board, a design or a palette. Choosing another replaces it with "Replaced · Undo".
  - **Exception:** Home ♥ custom boards. A space can hold many hearted boards, and they always file under the board's own space, even if "Whole home" is sent.
- **C2 — One pattern per space.** A second pattern replaces the first (Undo).
- **C3 — One product per category per space**, unless the category is marked "allow several".
- **C4 — Many jewels per room** are allowed.
- **C5 — Undo.** Every heart, replace and remove has Undo for **10 s**, which restores the exact previous state. The server keeps the undo record 3 s longer to allow for the network.
- **C6 — Whole home.** Designs, boards, vibes and colour palettes can be hearted for "Whole home". Product-like items need a room and a category; Save stays disabled until a category is known.
- **C7 — Vibe fill.**
  - A room uses its own vibe board if it has one, otherwise the Whole home board (only the products that fit the room).
  - A hearted product replaces the board's product of the same category in that room only.
  - Palettes add colours, never products.
- **C8 — Keep / Rejected.** Each vibe product in the Summary has Keep ON by default. OFF means **Rejected**: the product is left out of the room plan, Heart, the next version and the book. ON restores it.
- **C9 — Defaults.**
  - A space with no pattern heart uses its "In walkthrough" pattern, or the first pattern in order, labelled "Default".
  - A category with no pick shows its In-walkthrough item as "Default", else "Not chosen".
- **C10 — Earlier hearts.** Hearts from older flows are read as selections (with their rooms, or "Whole home") and are **never rewritten**.
- **C11 — Archived items.** They are never offered as new cards. An existing heart on one stays and shows "No longer available".
- **C12 — Privacy of selections.** Only the family's own staff session, its paired TV and its share token can read its selections and versions. One family never sees another's hearts.
- **C13 — Audit.** Every heart, replace, move and confirm writes an audit entry (who, family, item, room, time).

## D. Limits

- **D1 — 20 custom boards per model space.** The 21st is refused with "20 boards is the limit for a space". Copies respect the limit.
- **D2 — Patterns: 3 to 10 per space** (own plus shared).
  - An 11th is refused with "<Space> already has 10 patterns".
  - Fewer than 3 shows in the model checklist as "<Space>: N of min 3 patterns".
  - A model can be confirmed (made ready) only when every space has at least 3. A model that later drops below stays confirmed and shows "Needs attention".
- **D3 — Upload types.** Images only (JPG, PNG, WebP). HEIC is refused with "Save it as JPG"; a non-image with "Not a picture". PDFs go through the cutter.
- **D4 — Rows load 12 cards first**, then more on scroll or "Show all (n)".
- **D5 — Recovery windows.** Archive / restore and copy undo last **30 days**. Heart undo lasts 10 s.

## E. Measurements

- **E1 — Lengths are entered as feet + inches** in two boxes. 10 ft 6 in is stored as `10.5` ft and shown as `10′ 6″`.
- **E2 — Inches of 12 or more roll into feet.**
- **E3 — Display rounding.** Round to the nearest inch, and drop "0″". A missing size shows "Size to be measured", never `0′`.
- **E4 — Sizes saved earlier in metres** are shown in ft-in without changing the stored value until edited.
- **E5 — The same length entered as ft + in or as decimal feet** gives identical results everywhere.
- **E6 — The TV and the book show ft-in and metres.**

## F. Versions and confirmation

- **F1 — One shared confirm path.** Heart's Confirm and the Summary's Final confirmation call the same endpoint and behave identically.
- **F2 — Confirm always works.** It works for older families, VV families with a model and VV families with a flat but no model; with no hearts; and with any mix of kinds (Home Jewels, AI concept pictures, hidden pictures, vibe looks, WoA, Inspirational, custom items, Keep-OFF products).
- **F3 — `sel_sig`.** The server signs the current choices (hearts, Keep switches, notes, room plan, vibe).
  - If the signature equals the latest version's, Confirm shows "Confirmed · version N · nothing new to confirm" with the button visibly disabled.
  - Any change enables Confirm for N+1.
- **F4 — Exactly one version per confirmation.** Double taps or two devices produce one new version.
- **F5 — Frozen.** A version's snapshot, book data and PDFs never change after confirmation. "Make again" creates a new PDF revision and keeps earlier ones downloadable. Versions made before a layout change keep their PDFs byte-identical.
- **F6 — No PDF in the meeting** (unless the Owner switch "PDF in meeting" is ON). PDFs are made on the family profile.
- **F7 — Who can confirm.** Only staff in a staff session (Owner, Consultant, Designer, Front desk). The TV or a non-staff session gets 403.
- **F8 — Failure.** "Couldn't confirm · Ref <x> · Retry". Selections stay unchanged, and the Ref is logged with its stack trace.
- **F9 — "Not chosen" items at Confirm** are listed first with "Confirm anyway" / "Keep choosing".

## G. Content display rules

- **G1 — CONT1 display hides.**
  - A content review can hide chosen items from Presentation, TV, book and public Inspiration, in one audited batch with an Undo id. If the audit record can't be saved, nothing changes.
  - **A hidden item keeps showing to any family that hearted it before the hide.**
- **G2 — AI concept labels.**
  - AI-generated imagery is labelled **"AI concept — VV Interio"** (renders) or **"AI visualisation"** wherever it shows.
  - It stays private until a Designer approves it.
  - It must never be presented as a photograph of a completed installation.
- **G3 — Photography truth.** Labels distinguish "Completed installation", "Matched VV render", "Illustrative reference" and "Physical sample". Never imply that a newly selected item is visible in an unchanged photograph.
- **G4 — Pinterest switch.** The Owner switch **"Show Pinterest jewels"** (on by default). OFF hides Home Jewels whose source is a Pinterest-reviewed import from meetings. Existing hearts stay.
- **G5 — Rights.** Third-party inspiration (Pinterest, other studios, image searches) is private reference only and never shown to clients. Free-licence sources are allowed with the licence and credit recorded, and the viewer shows "Photo: <author> · <licence>".
- **G6 — False ceiling swap** (Owner, default ON): the Inspirational and WoA false-ceiling content swap places in the Inspiration chapter. It is a display rule only, and no record moves.
- **G7 — Images are never stretched or altered.** Board pictures are shown unchanged, viewers use contain, and cards use right-sized thumbnails with skeletons of the final size.
- **G8 — Duplicates collapse** by file sha256. A board appears once in World of Vibes.
- **G9 — An empty category or row is hidden** (or shows its calm empty line) and never appears as a broken block.
- **G10 — Boards under 800 px, or without a loadable picture,** are kept out of the meeting and listed in Studio with the reason.

## H. Meeting behaviour

- **H1 — Their flat only.** No detail from another flat appears in Your home, and Inspirational excludes items already resolved for this flat.
- **H2 — The TV follows within 2 s.** It is read-only and shows no staff controls, notes, amounts or family lists.
- **H3 — Back closes one level.** At a chapter's top level it asks "Leave the meeting?".
- **H4 — Errors carry a Ref** and use plain words with one action.
- **H5 — Saved meetings reopen** on the same chapter, sub-tab and space. Old chapter keys stay valid (`moodboards`, `customise`).
- **H6 — Plain words.** No jargon such as "matrix" or "package" in the meeting. Touch targets are at least 44 px. Layouts are checked at 390, 768, 1024 and 1440 px and on the TV.

## I. Roles matrix (staff platform)

| Action | Owner | Designer | Consultant | Front desk | Estimator | Publisher / Finance |
|---|---|---|---|---|---|---|
| Run a meeting, heart, notes, Keep | ✓ | ✓ | ✓ | ✓ | — | — |
| Pair TV, end meeting | ✓ | ✓ | ✓ | ✓ | — | — |
| Confirm / Final confirmation | ✓ | ✓ | ✓ | ✓ | — | — |
| Read notes | ✓ | ✓ | ✓ | ✓ | read-only | — |
| Create / Download design book PDF (family profile) | ✓ | ✓ | ✓ | — | — | — |
| Staff setup view (projects, towers, models, spaces) | ✓ | ✓ | ✓ (view) | ✓ (view) | — | — |
| Staff setup edit (spaces, patterns, boards, PDF cutter, copy) | ✓ | ✓ | — | — | — | — |
| Home Jewels review | ✓ | ✓ | — | — | — | — |
| Home Jewels import runs, Pinterest switch | ✓ | — | — | — | — | — |
| Studio switches (book layout, PDF in meeting, legacy tabs, False ceiling swap, jewels chapter) | ✓ | — | — | — | — | — |
| Coverage report, Downloads (this package) | ✓ | — | — | — | — | — |

Every check runs on the server. The client only hides what a role can't use, and a refused request answers **403** with a plain message and a Ref.

For the consumer site, replace this matrix with a single **family** principal (see `integration.md`):

- it reads its own flat's content;
- it writes its own hearts, Keep switches and notes;
- it confirms;
- it downloads its own books.
