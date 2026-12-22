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

## HJ5 state (stopped by the Owner)
- Run `hj5-a840b550` stopped with "Owner: wait for Pinterest boards". The `hj5` paid switch is off and `/tmp/hj5.stop` is in place.
- 2 pieces ready, 342 rejected; ₹1.16 spent on HJ5. Nothing approved.
