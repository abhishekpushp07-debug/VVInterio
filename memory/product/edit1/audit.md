# EDIT1 audit: every place staff upload a file or paste a link (web Studio)

Delete always reuses the item's existing soft-delete or archive; there is no second delete system.

- **Delete flow:** "Delete <name>?" → a where-used warning (it never blocks) → the item is gone from every staff and customer screen → Undo for 10 s in the toast → Restore later from History / Recently deleted / Archived.
- **Frozen copies:** confirmed versions and PDFs already made keep their own copy. A delete never touches them.
- **Roles:** Owner and Designer, unless a row says otherwise. Consultant and Front desk can view only.
- **Shared component:** `components/edit1/ItemActions.jsx`.

| # | Place (screen → section) | What is uploaded / linked | Before EDIT1 | Now |
|---|---|---|---|---|
| 1 | VV model → Upload custom InDesigns (Home ♥) | board pictures / PDF-cut boards | Edit and Archive only inside the ⓘ sheet; nothing visible on the card | **Visible ✎ + 🗑 on every card.** Delete = FIX1 soft delete (boards added to it), with the where-used warning ("Hearted by N families"). Undo, plus Recently deleted on the model page |
| 2 | VV model → Patterns (per space) | pattern pictures | Edit / Archive / Delete icons, but Delete was **refused** while a family used the pattern | Same icons. Delete now asks first, shows where it is used (hearted, In-walkthrough default, shared), then is allowed. Undo, plus Recently deleted |
| 3 | VV model → Products (per category) | product pictures | Same as patterns | Same as patterns; the warning also covers "package default" |
| 4 | Tower / project / model → Walkthrough | walkthrough link | Edit only (retype it); **no Delete** | **Edit + Delete.** Undo in the toast or History (30 days); the model's copy is restored too |
| 5 | VV model → Gallery | gallery link | Edit only; clearing needed an empty save | **Edit + Delete**, Undo / History (30 days) |
| 6 | VV model → 2D / 3D plan | plan file | Replace; remove only via API, with no Undo | **Edit (= replace) + Delete**, Undo / History (30 days); the stored file is kept |
| 7 | Family profile → Documents | customer files | Rename + Delete with toast Undo, **no confirm** | Rename + Delete now asks "Delete <name>?"; Undo kept |
| 8 | Home Jewels → My uploads | jewel pictures / PDF-cut jewels | Edit per jewel; Delete only per **whole upload** (Undo this upload) | **Edit + Delete per jewel** (same soft "undone"), plus a Restore button on the deleted jewel; whole-upload Undo kept. Owner, or the person who uploaded |
| 9 | Specific panel (flat / model / tower / project pictures) | Specific pictures | Edit, Hide, Archive (icon, no confirm), Restore for 30 days | Edit, Hide; the archive icon is now **Delete** with confirm + toast Undo; Restore for 30 days kept |
| 10 | VV model → Catalogue PDFs (PDF cutter) | PDFs | Review; each cut picture lands in its row (1–3) | Covered through the items they created (1–3) |
| 11 | VV model → Categories | category names (no files) | Rename / Delete / Undo already present | unchanged |
| 12 | Studio → Films | welcome film links / files | Remove + Undo present | unchanged (already OK) |
| 13 | Studio → Brand | logo | Replace / Undo present | unchanged (already OK) |
| 14 | Meeting → Plans (PlanManager), Uploads (sim), Your flat | meeting files, family dream uploads | Remove + Undo present | unchanged (already OK) |
| 15 | Studio → Vibe sources | source folders / links | Recheck only | **Not changed.** Sources are scanned folders, not uploads; deleting a vibe board is a separate decision → backlog |
| 16 | Layouts (older flow) | layout pictures | Edit only | **Not changed.** Older flat-type flow → backlog |
| 17 | Money / estimates attachments | receipts | Edit | **Not changed.** Finance records need their own audit trail → backlog |

## Phone app (Expo): what it needs, for the Expo dev

The phone app shows these items read-only in meetings. Deletes take effect there automatically, because the same API filters out deleted items. Only staff editing screens need changes.

1. **Home ♥ boards** (`mobile/src/p2/homeboards.tsx`): a deleted board disappears from the API list, and a hearted board that was deleted drops out of Home ♥. Nothing to build; check that the list refreshes on focus.
2. **If the phone app has staff upload screens** (patterns, products, boards, walkthrough links, documents, jewels), add the same visible Edit + Delete:
   - Delete calls the same endpoints: `DELETE /api/vv/items/{id}?force=true` (patterns / products / boards), `DELETE /api/vv/{tower|project|model}s/{id}/walkthrough`, `DELETE /api/vv/models/{id}/media/{gallery|plan2d|plan3d}`, `POST /api/cus/docs/{id}/delete`, `POST /api/hj4/items/{id}/delete`.
   - Before Delete, show the where-used lines from `GET /api/vv/usage/{board|pattern|product|jewel}/{id}`.
   - Undo calls `POST /api/vv/items/{id}/restore`, `POST /api/vv/changes/{undo_id}/undo`, `POST /api/cus/docs/{id}/restore` or `POST /api/hj4/items/{id}/restore`.
3. **Roles:** hide Edit / Delete for Consultant and Front desk; the API also answers 403.
