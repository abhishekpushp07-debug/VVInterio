# REL3 tester facts (preview; nothing deployed)

## Accounts
- Accounts are in `/app/memory/test_credentials.md`. Every seeded `*@vvinterio.test` account uses the shared password.
- Roles crawled: owner, consultant, designer, estimator, frontdesk, plus public pages.

## Run heavy jobs one at a time
- The pod has an 8 GB memory limit and only 1,024 ephemeral ports.
- Running the full suite, the crawl and a browser test together restarted the pod twice. Run them one after another.

## P1 crawl
- Command: `cd /app/backend && python3 e1_tests/rel3_crawl.py <public|owner|consultant|designer|estimator|frontdesk> [path-filter]`. Writes `/app/memory/product/rel3/crawl/<role>.json`.
- Pages are served from inside the pod: the browser keeps the preview URL and cookies, so the preview edge's bot check never rate-limits the crawl.
  - Every non-GET `/api` call is answered with a fake 204 and counted as `writes_blocked`, so nothing real changes.
  - Login (`/api/auth/*`) is the only real write.
- Each page is visited at 1280 and 390. Recorded per page:
  - `console`: errors and page errors;
  - `calls`: unexpected 4xx/5xx. Role refusals (401/403) are excluded; designed 404/410 on invalid-token probes are excluded;
  - `broken` images; `overflow` (horizontal px); `first_s` (time to first content).
  - A 404 on `/api/media/...` is counted separately as `missing_pictures`, because the calm tile handles it.
- Param routes are resolved from links on the pages. The ones never linked are seeded with a real id of the right kind (`seeds()`).
  - `/vv/meet/:sid` and `/vv/customers/:fid` can't be seeded: preview has no Veena Vatika family.
  - `/share/favourites/:token` can't be seeded either: no plain favourites token.
- Final run: public 42 pages and 0 issues; owner, consultant, designer, estimator and frontdesk each about 230 page visits. Details are in findings.md.

## P2 logs
- Startup since the last restart: 0 tracebacks.
- The 5xx sources found in `backend.err.log` were fixed one by one: F2–F4, F11–F13 in findings.md.

## Fixtures and exact-id rules
- `test_tscheck_fix1_public` makes its own model with `uitest_fix1_fixture.make("tscheck FIX1 model", family=False, catalogue=True, complex=False)` and drops it by that exact name. It no longer uses the stale real id `07e6b8ade998`.
- `uitest_card1_fixture.drop()` also removes the test site's `pdf_jobs`, its picture records and its library rows, as long as no other site's item uses them.
- Both suite folders' conftest put the `brand` row back after every session (`keep_brand`).
- `pdf_in_meeting_on` (e1 conftest) turns MEET3 "PDF in meeting" on for the TV book-mirror tests and puts the setting back.
- Spend checks count only real calls: `ai_calls` with `mock != True`. Suite guard: 0 non-mock `ai_calls` were added during the REL3 suite runs.

## Fixes to try by hand
- Signed out, open `/`: the console is clean. `GET /api/auth/session` returns `{"user": null, "studio": null}` with 200.
- As Estimator, open `/families`; as Front desk, open `/studio/tags`: one toast with the server's reason, and no uncaught error.
- Studio → Image library: missing pictures show the calm tile. The media call answers 404, not 502.
- `/api/projects/<deleted family id>` → 404.
- Studio → Home Jewels → **From Pinterest**: if the Pinterest session ended, it says "reconnect Pinterest". It is never a 500.

## P5 hygiene
- Dry run: `cd /app/backend && set -a && . ./.env && set +a && PYTHONPATH=. python scripts/rel3_tidy.py`. Add `--apply` to archive and delete.
- Archives are at `archive/rel3-{pdf-jobs,inventory,assets}/<stamp>-NNN.json.gz` in Supabase.

## HJ5 state
- **Free sources:** stopped by the Owner. The `hj5` paid switch is off.
- **Pinterest sheet 1:** the CEO review was applied as one batch, audited "CEO review, Pinterest sheet 1", undo `aad752c1fa0543fa993f40b4033f39a8`.
  - 23 approved and 14 rejected.
  - 395 jewels are approved in the published bundle. "Show Pinterest jewels" is ON.
- **Pinterest-only gates:** the no_item and deity gates are relaxed. Size ≥ 736, text/watermark/phone and dedupe still apply.
- **Approve batches** write the audit and undo rows before any status change. `test_approve_is_audit_first` proves it.

## Steps 0–6 (REL3 round 2)
- **Fresh meetings to try by hand:**
  - Open an ended meeting whose family was deleted: you get a calm "This family isn't available" card.
  - A guest meeting with no flat shows "nothing chosen yet" with no 400 in the console.
- **A frozen Selection PDF whose stored file is gone** answers 404 `file_missing` ("This file is missing from storage"), never a 500.
- **Films → Check all** finishes inside the gateway timeout: 11 tours, checked 8 at a time.
- **Speed (first content, 1280 / 390):** posters 0.77 / 1.14 s, fresh-start 0.81 / 1.00 s (API 0.07 s), fit 0.87 / 1.25 s.
- **Shared-state suites:** modules with `SERIAL = "<name>"` take a file lock (`/tmp/e1_serial_<name>.lock`, `/tmp/legacy_serial_<name>.lock`), so the two xdist workers never interleave on one live setting.
- **Full suite:** `cd /app/backend && SUITE_OUT=/app/test_reports/<dir> python3 e1_tests/rel2_full_suite.py` (about 100 min, resumable; it exports REACT_APP_BACKEND_URL for the legacy tests).
