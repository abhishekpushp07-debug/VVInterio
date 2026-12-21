# LIVE1 · Phase 38 — tester facts

Credentials: /app/memory/test_credentials.md (Owner, Designer). 0 paid AI calls anywhere. No deploy.

## Surfaces
- `/studio/live-setup` (Owner only; Designer sees "Only the owner can open Live setup · Ref …"). Steps in order:
  owner, supabase, import (Import library), hj_import (Import Home Jewels), vibe_import (Import Vibe boards),
  vibe_504 (Vibe Board shows 504 vibes), hj_372 (Home Jewels shows 372), reader, fresh, looked (manual tick).
  Each auto-ticks from live state: testids `live-step-<id>-done|todo`, summary `live-setup-state`. Preview today: 6 of 9 auto steps done.
- Auto-show: Shell mounts `LiveSetupAutoShow` — Owner is sent to Live setup once after a new deploy (`auto_show` from /api/live1/setup) until "Close until the next deploy" (`live-setup-dismiss`).
- `/studio/missing-pictures` (Owner, Designer): rows `missing-row-<asset>`, thumbnail uses SafeImg so the staff tile shows.
- Studio home banner `home-missing-banner` ("N pictures are missing") when count > 0.
- SafeImg staff variant: on staff routes (not /present /tv /share /s /m /p /book) a broken picture becomes `img-missing` "Picture missing · Re-upload" tile (re-upload for Owner/Designer) and reports once per asset to POST /api/live1/missing. Customer surfaces unchanged.
- Import cards (Studio → Library import): `library-import-state`, `hj-import-state`, `vibe-import-state` show Working… (library with % + stage via background job) / Done / Stopped · Ref without reload.

## Create PDF · Home Jewels
- Page "Home Jewels · <room>": hearted jewels only, photo + name + credit ("Photo: <author> · <licence>") , no prices. Omitted when the family hearted no jewels.
- Test: e1_tests/test_tscheck_live1_p38.py (borrowed exact-ID VV flat; hearts one approved jewel; checks title + credit + no ₹; second flat with no jewel → no page).

## Fixtures / hygiene
- e1_tests/uitest_vvc1_fixture.py now registers exact ids (site + every family) and drop() deletes only those ids; families are also put in test_registry so the test-write guard allows them.
- `test_tscheck_vvc2::test_visit_booking…` 409 = test-write guard refusing an unregistered fixture family → fixed by the registration above (passes).
- `test_tscheck_fix1_public` "Model not found" = test hard-codes real model id 07e6b8ade998 which no longer exists in preview; not an app bug. Needs a fixture model (not changed this phase).

## Evidence
- Shots + results.json: /app/memory/product/live1/shots/ (overflow 0 at 390 and 1280 on Live setup and Missing pictures).
- Snapshot (id, name, site per record): snap_p38_before.json / snap_p38_diff.json.
- Trash: scripts/trash_tidy.py streams ≤200-row gzip chunks to Supabase, checks disk guard each chunk. 4,021 test rows archived; 3,579 rows remain (all non-test; untouched). Container never restarted.
