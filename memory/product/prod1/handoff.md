# PROD1 handoff — Product categories + products per space (P35)

## What's built
- **Backend** `backend/prod1.py` (self-contained). It plugs into older code only through hook lists:
  - `mod1.CHECK_HOOKS`: checklist rows.
  - `mod1.PACK_HOOKS`: the flat pack.
  - `vv1.UNDO_HOOKS["products"]`: Undo.
  - Its one other dependency: `pat1.read_image(…, source, label)` gained two optional parameters.
- **Categories** live in `vv_categories`: `{id, owner_kind model|tower|project, owner_id, space_id (model) | None, space_key, name, cat_key, order, allow_several, archived_at, deleted_at, site_id, tower_id}`.
  - The decision note's `space.categories[]` is served in that shape by the APIs and the pack. Storage is separate so MOD1's spaces save never touches it.
- **Products** are `vv_items` with kind `product`: `{cat_id, cat_key, space_id, space_key, owner_kind, owner_id, asset_id, sha, name, w, d, h (cm), material, finish, notes, brand, order, hidden_units, archived_at, deleted_at}`.
  - Defaults are stored in `models.product_defaults.{cat_id}`.
- **Model categories** show their own products first, then shared ones from the tower and then the project, matched by space name + category name, up to 100.
- **Undo kinds:** a bulk add is removed; `archive` restores; `remove_cat` restores the category and its products; `bulk` sets each previous value back.
- **Frontend** is in `src/pages/vv/`:
  - `products.jsx`: `ModelProducts` (space chips, loaded one space at a time) and `SharedProducts` (tower and project pages).
  - `categories.jsx`: `AddCategories`, `CategoryBlock` and its header.
  - `productParts.jsx`: lazy `ProductGrid` (24 at a time plus `loading=lazy`), `ProductSheet`, `BulkBar`, `ArchivedProducts`.
  - Wiring lines were added in `VvModel.jsx`, `VvTower.jsx` and `VeenaVatika.jsx`. `kit.jsx` `Changes` now shows the hook's `message`.

## APIs (all under `/api/vv`)
- **Reading:**
  - `GET /models/{mid}/products`: summary with counts and suggestions.
  - `GET /models/{mid}/spaces/{sid}/products`: one space's categories with their products and archived ones.
- **Categories:**
  - `POST /models/{mid}/spaces/{sid}/categories`: add to a model space.
  - `GET|POST /shared/{kind}/{oid}/products|categories`: shared products and categories on a tower or the project.
  - `PATCH /categories/{cid}`: rename or Allow several.
  - `PUT /categories/order`
  - `DELETE /categories/{cid}`
- **Products:**
  - `POST /categories/{cid}/products`: upload.
  - `PUT /categories/{cid}/products/order`
  - `PUT /categories/{cid}/default`
  - `PATCH /products/{iid}`: details.
  - `POST /products/bulk`
  - `POST /products/{iid}/replace|archive|hide`

## Evidence
- `backend/e1_tests/test_tscheck_prod1.py`: 10/10 pass. The VV suites (VV1, MOD1, PAT1, PAT1 sdet, EXP6, PROD1) total 40/40.
- **Pack speed:** 8 spaces, 30 categories, 1,500 products → median 73 ms, max 124 ms (Must 500).
- **Grid speed:** 5 × 100 products, first row visible in 0.60 s in my check and 0.95 s in the tester's (Must 2).
- **iteration_97:** frontend E2E 13/13 journeys pass. Its one low-priority contrast bug and the polish items are fixed: active-chip counter, one-line badges, "From tower" label at 390 px, field labels, "No details yet", no select overlay on shared cards.
- **Guard:** `scripts/vv1_guard.py` now also hashes `vv_items`, `vv_categories` and `models`. Before/after is unchanged.
- **Leftovers removed:** an orphan PAT1 test asset (`p30.jpg`, 14:33) and the tester's `uitest PAT1` project. The real Veena Vatika project is still uncreated.

## Fixture for testers
- `cd /app/backend && python e1_tests/uitest_prod1_fixture.py` resets the "uitest PROD1" project and prints its ids. About 10 s.
- `--drop` removes it.

## Not done / next
- Upload speed (Q-1722: 50 phone-size JPGs) hasn't been measured with real phone photos.
- Prices are out of scope.
- "Allow several" is stored only. Phase 7's heart rules will use it.
