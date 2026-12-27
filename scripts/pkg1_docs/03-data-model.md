# 3 · Data model

MongoDB collections (via `motor`). Every document has a string `id`, and timestamps are ISO-8601 UTC. MongoDB `_id` values are never returned by the API. The list below shows the collections the module reads or writes and how they link up. Field lists are trimmed to what matters; the code is the full reference.

```mermaid
erDiagram
  projects ||--o{ towers : has
  towers ||--o{ units : has
  models ||--o{ units : "layout of"
  models ||--o{ spaces : "embedded list"
  projects ||--o| units : "family → flat (kind=family)"
  models ||--o{ vv_items : "custom boards per space"
  units ||--o{ present_sessions : meetings
  projects ||--o{ card1_selections : hearts
  projects ||--o{ card1_vibe_skips : "Keep OFF"
  projects ||--o{ step_notes : "item notes"
  projects ||--o{ sum_notes : "space notes"
  projects ||--o{ pre5_versions : "confirmed versions"
  pre5_versions ||--o| meet3_pdf_jobs : "design book"
  pdf_jobs ||--o{ pdf_candidates : "cut pictures"
  present_sessions ||--o| tv_links : "TV follow"
```

| Collection | Holds | Key fields |
|---|---|---|
| `projects` | Projects **and** family records (`kind: "family"`) | `id`, `kind`, `name`, family: `unit_id`, `stage` |
| `towers`, `units` | Towers and flats | `project_id`, `tower_id`, `number`, `model_id`, `family_id` |
| `models` | Flat layouts | `name`, `flat_type`, `spaces[]` (`key`, `name`, `type`, `order`, `L`, `W`, `H`) |
| `layouts`, `layout_revs` | Furniture layouts per space, with revisions | `model_id`, `space_key`, `rev` |
| `spec_items` | **Specific** products made for a flat / model / tower / project, per space and product category (In-walkthrough default per category) | `place_kind` + `place_id` (flat / model / tower / project), `room_id`, `category_id`, `asset_id`, `sha256`, `name`, `caption`, `hidden_flats[]`, `archived` |
| `packages`, `package_revs` | Older design packages (ready-made designs per flat type) used by the older flow | `items[]` per room |
| `vv_items` | Per-model-space items: **patterns** (`kind: "pattern"`, 3–10 per space, one marked In walkthrough, shared at tower / project by space name, hidable per flat) and **custom boards** (`kind: "board"`, ≤ 20 per space) | `kind`, `owner_kind` + `owner_id` (model, or tower / project for shared), `space_id`, `space_key`, `asset_id`, `sha`, `title`, `notes`, `order`, `hidden_units[]`, `archived_at`, `deleted_at`; boards cut from a PDF also keep `pdf_job`, `pdf_page`, `pdf_candidate` |
| `vibe_boards`, `boards` | World of Vibes boards and their items | `title`, `items[]`, `tags[]` |
| `hj_items` | Home Jewels catalogue | `name`, `category`, `space_types[]`, `asset_id` (price fields exist but are **never** sent to meeting / TV / book endpoints) |
| `assets`, `pictures` | File metadata (the files live in object storage) | `storage_path`, `w`, `h`, `mime` |
| `pdf_jobs`, `pdf_candidates` | PDF cutter jobs and the pictures cut from each page | `status`, `pages`, `bbox`, `accepted`, `target` |
| `card1_selections` | Hearts (one row per item per room) | `family_id`, `unit_id`, `key` (e.g. `hboard:<id>`), `kind` (pattern, product, board, vibe, jewel, picture…), `room_id` (null = Whole home), `category_id`, `look`, `source`, `by`, `at` |
| `card1_undo`, `card1_audit` | 10-second undo records; audit of every heart / replace / confirm | `expires_at`; `who`, `family`, `item`, `room`, `time` |
| `card1_vibe_skips` | **Keep OFF = Rejected** vibe products per room (Summary) | `family_id`, `unit_id`, `room_id`, `category`, `item_ref`, `session_id`, `by`, `at` |
| `roomplan_edits`, `roomplan_board_overrides` | Staff edits to a room's plan (vibe products, picked pictures) | `session_id`, `room_id` |
| `drm1_uploads` | "From the family" dream uploads (pictures / PDFs) shown in Summary | `family_id`, `asset_id`, `caption`, `tags[]` |
| `step_notes`, `sum_notes` (+ `_audit`) | Notes on an item / on a space in Summary, with an edit history | `family_id`, `room`, `ref`, `text`, `by` (family / staff) |
| `present_sessions` | Meetings | `family_id`, `unit_id`, `chapter`, `cursor`, `started_at` |
| `tv_links` | TV pairing codes | `session_id`, `code`, `token`, `expires_at`, `revoked` |
| `pre5_versions` | Confirmed, frozen versions | `family_id`, `unit_id`, `n`, `hash` (choices) + `sel_sig` (notes, Keep / Rejected, heart fields), `snapshot` (spaces, sizes, hearts, Keep switches, room plans, notes, item copies), `book`, `counts`, `by`, `at` |
| `meet3_pdf_jobs` | Design book builds per version (revisions: Make again) | `version_id`, `rev`, `layout` (classic / new design), `status`, `storage_path`, `error_ref` |
| `copy_batches` | Copy-between-flats/models batches (for undo) | `from`, `to`, `mode`, `created`, `undo_until` |
| `settings` | Studio switches | e.g. `new_design` (book layout) |
| `users` | Staff accounts and roles | `role` (see `05-roles-privacy.md`) |

## Invariants

- **One look per room, one pattern per space, one product per category per space** (unless "allow several"). Home ♥ boards and jewels are many-per-space. See `10-business-rules.md` §C.
- **`hash` + `sel_sig`** sign the current choices (hearts, room plans) and everything else that counts (notes, Keep / Rejected, heart fields). While both equal the latest version's, Confirm shows "nothing new to confirm" (disabled); any change enables version N+1.
- **Versions are immutable.** The snapshot copies the item names, image references and dimensions it needs. Later edits to the catalogue never change an old version or its book.
- **Limits:** 20 custom boards per model space. Limits are checked on both the server and the client.
