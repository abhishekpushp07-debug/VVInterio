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
  projects ||--o{ card1_selections : "hearts / keep"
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
| `packages`, `package_revs` | Patterns (reusable choice sets) | `items[]` per space |
| `vv_items` | Per-model items: **custom boards** (`kind: "board"`), legacy styles | `model_id`, `space_key`, `asset_id`, `name`, `order`, `archived` |
| `vibe_boards`, `boards` | World of Vibes boards and their items | `title`, `items[]`, `tags[]` |
| `hj_items` | Home Jewels catalogue | `name`, `category`, `space_types[]`, `asset_id` (price fields exist but are **never** sent to meeting / TV / book endpoints) |
| `assets`, `pictures` | File metadata (the files live in object storage) | `storage_path`, `w`, `h`, `mime` |
| `pdf_jobs`, `pdf_candidates` | PDF cutter jobs and the pictures cut from each page | `status`, `pages`, `bbox`, `accepted`, `target` |
| `card1_selections` | Hearts and Keeps | `family_id`, `kind` (look, board, product, jewel, picture…), `ref_id`, `room` (space key or `whole_home`), `state` (`heart`/`keep`) |
| `step_notes`, `sum_notes` (+ `_audit`) | Notes on an item / on a space in Summary, with an edit history | `family_id`, `room`, `ref`, `text`, `by` (family / staff) |
| `present_sessions` | Meetings | `family_id`, `unit_id`, `chapter`, `cursor`, `started_at` |
| `tv_links` | TV pairing codes | `session_id`, `code`, `token`, `expires_at`, `revoked` |
| `pre5_versions` | Confirmed, frozen versions | `family_id`, `n`, `sel_sig`, `snapshot` (spaces, hearts, notes, item copies) |
| `meet3_pdf_jobs` | Design book builds | `version_id`, `layout` (classic / new design), `status`, `storage_path` |
| `copy_batches` | Copy-between-flats/models batches (for undo) | `from`, `to`, `mode`, `created`, `undo_until` |
| `settings` | Studio switches | e.g. `new_design` (book layout) |
| `users` | Staff accounts and roles | `role` (see `05-roles-privacy.md`) |

## Invariants

- **One look per space.** Hearting a second look in the same space moves the earlier one out. Boards are exempt: a space can hold many hearted boards, and they always file under the board's own space.
- **`sel_sig`** is a signature of the current hearts and notes. Confirm creates a version only when `sel_sig` has changed since the last version.
- **Versions are immutable.** The snapshot copies the item names, image references and dimensions it needs. Later edits to the catalogue never change an old version or its book.
- **Limits:** 20 custom boards per model space. Limits are checked on both the server and the client.
