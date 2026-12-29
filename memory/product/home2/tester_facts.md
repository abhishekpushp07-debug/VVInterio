# HOME H2 · tester facts (TEST-ONLY; uses the H1 fixture, see `home1/tester_facts.md` and `home1/fixture.json`)

## Who and where
- **Sign in:** owner@vvinterio.test / VVstudio#2026. Other roles are in `/app/memory/test_credentials.md`. Estimator gets 403; Consultant and Front desk can heart.
- **Model A** (T-site, connected): meeting `/vv/meet/f1471d28b087?chapter=home`. Its family already holds many test Home designs from earlier checks.
- **Model B** (real OLIVE): meeting `/vv/meet/f9c5e77306ec?chapter=home`.
  - The Owner added VV Connect to the live OLIVE site on 29 Dec, so OLIVE now answers `ready` / `state` / `capture` → `design`.
  - Model B's check shows Connected · 6 spaces after "Check again" on its model page.
- **Model C** (no own link): meeting `/vv/meet/12f34a28c431`. Use it with the tower link.
- **Test tower:** Aqua, `/vv/towers/c368b55c1af4`. Its "Home link" box sits right after Walkthrough (REQ-3082).
  - Leave the tower link empty after testing; the checks clear it.
  - The Owner's real Olive tower was not touched.

## T-site test switches (query string on the Home link, TEST-ONLY)
| Switch | What it does |
|---|---|
| `?noreply=1` | never answers `capture` → after 6 s "Couldn't take this design — try again" + Retry |
| `?slow=<s>` | answers after s seconds: `slow=2` saves, `slow=8` times out |
| `?badpic=1` | sends a picture that is not an image → refused with a Ref |
| `?bigpic=1` | sends a ~9 MB PNG → "larger than 8 MB · Ref …" |
| `?silent=1` | sends no messages at all, so it behaves as an unconnected site → the ♥ opens "Add screenshot of the final design" |
| `?noready=1` | from H1 |

## Server-fail switch (TEST-ONLY, Owner only, not in openapi)
- `PUT /api/home2/test/fail-switch {"fail_save": true}`: the next saves fail with "Couldn't save — Ref VV-…". The Ref is in Studio → Error log.
- Always set it back to `false`; the checks do this in `finally`.

## API
- `GET /api/home2/{sid}/designs` returns the hearted Home designs plus the flat's spaces.
- `POST /api/home2/{sid}/designs` (multipart): `meta` = the VV Connect reply without the picture; `picture` = the image file; `room_id` is optional.
  - 409 `which_space` means the site space has no match yet → "Which space is this for?". The answer is remembered for that model.
- `POST /api/home2/{sid}/screenshots`: `file`, `room_id`, `name`.
- `DELETE /api/home2/{sid}/designs/{id}` returns `undo_id`; undo with `POST /api/hrt1/{sid}/undo`.

## Storage
- A Home design heart = a `card1_selections` row (key `hdesign:<id>`, kind `home`) plus a `home_designs` row.
- Pictures and swatches are re-encoded to JPEG and stored once per sha in `db.assets` (source `home2`). No Base64 is stored in MongoDB.

## Test ids
- **Home:** `home-heart` (`data-state` empty / busy / filled; `aria-label` "Heart this design · …" or "Saved for <space>"), `home-heart-error`, `home-heart-retry`.
- **Filled ♥ menu:** `home-heart-menu`, `home-heart-remove`, `home-heart-note-btn`.
- **Which space:** `home-which-space`, `home-which-space-<spaceId>`.
- **Screenshot:** `home-shot`, `home-shot-file`, `home-shot-space`, `home-shot-name`, `home-shot-error`, `home-shot-save`.
- **Heart page tile:** `heart-<…>-home`, `-colours`, `-finishes`, `-finishes-sheet`, `-open` (viewer), `-open-home`.
- **Share link:** `share-homes`, `share-home-<n>`.
- **Model page:** `vv-home-inherited`, `vv-home-set-own`, `vv-tower-home-link`.
- **Toast Undo:** click it with `[data-sonner-toast] button` (History has its own Undo buttons).

## Runs
- `pytest -n 0 e1_tests/test_tscheck_home2.py`: 19 tests.
- `pytest -n 0 e1_tests/test_tscheck_home1.py`: includes the tower-link test.
- `python e1_tests/home2_browser_check.py [function …]`
- `python e1_tests/home1_browser_check.py`
