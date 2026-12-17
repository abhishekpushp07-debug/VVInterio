# CAT1 handoff (builder session 2 → next session)

Status: C1.1–C1.10 are builder-done (see plan_master P22). The independent tester runs were iteration_80, then iteration_81, and both findings are fixed. Waiting for root's independent CAT1 e2e. Code: `backend/cat1.py`, `scripts/cat1_migrate.py`, `frontend/src/pages/cat1/TagsStudio.jsx`, and the tests in `e1_tests/test_tscheck_cat1.py`.

## Design (decided, root rules applied)
- **New collections only:**
  - `tag_groups`: 5 fixed groups. `categories` is the primary group, then `rooms`, `styles`, `materials`, `colours`.
  - `tags`: `{id "tg-…" stable, group, name, name_hi, rooms[] (categories only, tag ids of room tags), order, aliases[], fit_room bool, archived_at, created_*}`.
  - `tag_usage`: `{kind: picture|fit_card|eng0_picture|board|asset_card, ref_id, field, value, tag_id}`.
  - `tag_history`: `{id, at, by, action, tag_id, before, after, undo_of}`.
- **Existing documents are NEVER written.** The string fields stay exactly as they are, so every string-returning API stays byte-compatible (REQ-1350). Labels resolve via `tag_usage` → `tags`, which is how a rename "rewrites no picture". Delete-with-move and merge only re-point `tag_usage` rows. This also makes the guard trivial: placements, meetings and fit results are untouched.
- **Fit-engine rooms** get `fit_room: true`. Their source is eng0_fit / asset1.ROOMS keys: living, dining, kitchen, guest, master, balcony, bath, bedroom, kids, study, pooja, foyer. They can be renamed but not deleted (REQ-1346 message).
- **Seed** from memory/product/asset1/vv_option_types.json (`categories_by_room` plus `optionTypes[].category`) and the Owner's list in plan_inspiration.md: Bed, Wardrobe, False ceiling, TV unit, Kitchen, Study, Pooja, Dining, Sofa, Crockery, Shoe rack, Dresser, Lighting, Wall panel, Flooring, Curtains, Decor. The JSON stays as seed and export; add an export endpoint that regenerates it from the live list.
- **Rights:** writes use `owner_only(...)` (see asset1.py). Reads use `editor` from routes_studio, which lets the Designer read. Check that the consultant gets 403 and signed-out gets 401 on writes.

## Tag-value inventory (DB scan, 17 Dec)
- **Rooms:**
  - `pictures.room_class` and `fit_cards.room_class` have 20 values: balcony, bath, bedroom, ceiling, dining, foyer, kids, kitchen_island/_l/_parallel/_straight/_u, living, master_bedroom, pooja, study, tv_wall, utility, wardrobe_wall, None.
  - `fit_cards.room` has 11 values.
  - `boards.hero_room` has 10 display names (Living room, Master bedroom, Kids room…).
  - `eng0_pictures.room` is free text: Bedroom, Bedroom1, Living and Dining, Master Bedroom… These need aliases. "Living and Dining" maps to two tags.
  - ceiling, tv_wall and wardrobe_wall are really CATEGORIES (False ceiling, TV unit, Wardrobe), not rooms. Map them to category tags and list them in the migration report.
- **Styles:**
  - `pictures.style_tags` is a list of 45 display names.
  - `boards.style` has 40.
  - `fit_cards.style` has 30 slugs (minimal-1…5, royal-1…5, modern-1…5, indo-boho, new-deco…). Numbered slugs are level variants: alias them to their base style.
- **Materials:** `pictures.materials` and `fit_cards.materials` hold the same 18 values (black metal, brass, …).
- **Colours:** `fit_cards.colours` has 63 names.
- **Categories:**
  - `eng0_pictures.category` has 9 values (Beds, Crockery / bar, Dining, False ceiling, Kitchen, Pooja, Sofa, Storage…).
  - `fit_cards.bed_type / storage_type / sofa_type / ceiling_type / kitchen_shape` are classifier DICTS `{v, p, v2, p2}`. Map by the field's presence plus `v` (ignore 'none'). **Never call `distinct()` on them: the output is huge.**
- `asset_cards` nest their tags under `card.*`. There are few or none.

## Watch-outs
- Migration must write only `tag_usage`. Prove it with the guard: `scripts/mbr2_guard.py snap` before and after, plus a fit / placement hash. The gate is 0 changes.
- INSP1 gallery filters (`insp1.py`) and Move to… (`cardmove.py`) currently build their room and style lists in code. C1.6 switches them to the live order and names without changing their response strings.
- Mobile stays untouched. openapi is current through the new router.

## Built (session 2)
- `tag_usage` uses the unique key `(kind, ref_id, field, value, tag_id_seed)`. The `tag_id` field is mutable: delete-with-move and merge re-point it, and undo restores it from the refs kept in the history entry.
- A rename adds the old name as an alias, so existing string values still resolve to the same tag.
- The migration is also a boot step, which only writes `tag_usage` and `tag_unmapped`. 21 `fit_cards.style` slugs are unmapped, waiting for the Owner.
- **Not done / next:**
  - The Hindi name shows in the Studio only.
  - Production pack: tags are seeded on boot with deterministic ids, so no pack change is needed. A re-seed never overwrites the Owner's edits (insert-only).
