# REL3 findings — fixed and open (preview, not deployed)

How each fix was found: **C** = crawl (`e1_tests/rel3_crawl.py`), **L** = backend log sweep, **S** = suite.
Fixes are small, separate commits, each with its own test (mostly in `e1_tests/test_tscheck_rel3_robust.py`).

## Fixed
| # | Found | What the user saw | Fix | Commit | Test |
|---|---|---|---|---|---|
| F1 | C | Every public page logged two console errors (401 on `/auth/me` when signed out) | `GET /api/auth/session` answers 200 `{user: null}` when signed out; the web app uses it. A real 401 mid-session still signs out (LIVE2) | e6a92e5 | rel3_robust::test_session_signed_out_is_200_null |
| F2 | L | Society matrix, public `sitemap.xml` and the mood-board gallery gave 500 because of one odd row (a flat with no tower, a board with no colour roles) | Odd rows are skipped | e6a92e5 | rel3_robust::test_odd_rows_never_500 |
| F3 | L | "Same as flat…" (`/sim/flats-like`) gave 500 on a flat with no tower | `.get()` on tower and label | cbdfcb2 | rel3_robust::test_odd_rows_never_500 |
| F4 | L | The HJ5 "From Pinterest" card gave 500 when the Pinterest session ended | Calm "reconnect Pinterest" message. A failed read is remembered for 10 minutes (protects the shared trial budget) | cbdfcb2 | hj5_pinterest::test_session_ended_is_a_calm_error_cached_10_min |
| F5 | C | A picture whose file is gone gave a 502 ("store not answering"), which looks like an outage | `supa1.NotStored` → 404, so the calm "Picture missing" tile shows. A real outage is still 502 | 0114ab3 | rel3_robust::test_missing_file_is_404_outage_is_502 |
| F6 | C | Image library: React "button inside button" error on missing-picture tiles | The SafeImg "Re-upload" control is a `span role=button` with keyboard support | 0114ab3 | rel3_robust::test_safeimg_reupload_is_not_a_nested_button |
| F7 | C | Films: broken `<img>` for a film with no poster | Poster goes through SafeImg | 64e8d36 | crawl re-run (0 broken) |
| F8 | C | ENG0 proof page crashed at 390 on a judge with no scores | `Object.entries(j.scores \|\| {})` | 2294333 | crawl re-run |
| F9 | C | Opening a deleted family from Projects gave 500 | Deleted families are no longer listed as package projects; opening one gives 404 | 55da986 | rel3_robust::test_deleted_family_is_not_a_package_project |
| F10 | C | Poster list took 3.7 s (summaries ran one after another) | Summaries run side by side, 16 at a time: 2.6 s | 55da986 | timing check |
| F11 | L | Month pack (`/cus4/pack.zip`) gave 500 on a receipt whose PDF was never stored | That receipt is named in summary.txt; the pack still builds | d1dadc7 | cus4::test_month_pack |
| F12 | L | Startup traceback: a fit group removed mid-build → KeyError `room_def` | Skipped, no traceback | d1dadc7 | boot log clean |
| F13 | L | `/public/brand/logo/light` gave 500 when the logo file was gone | Falls back to the interim wordmark | d1dadc7 | manual curl 200 |
| F14 | S/L | A legacy test replaced the real preview logo with a test SVG | Logo restored to the VV logo. Both suite folders now put the brand row back after every session | d1dadc7 | conftest keep_brand |
| F15 | C | A role-refused page (403) threw an uncaught error, e.g. Estimator on Families, Front desk on Tags | One global handler shows the server's plain reason once (toast). 401 stays silent | d704bca | crawl re-run (0 pageerror) |
| F16 | C | Pricing: React "non-boolean attribute `loading`" warning | QuietButton takes `loading` (spinner + disabled) | d704bca | crawl re-run |
| F17 | S | Spec pictures: a HEIC that won't open said "not a photo" (HEIC is readable now) | Plain words: "couldn't be read as a HEIC photo — save it as JPG…" | 540a43c | spec1 8/8 |
| F18 | — | Live setup line was fixed at "Home Jewels shows 372" | "Home Jewels shows N" (N comes from the published bundle on live) | 3be667d | live1_p38 + rel3_robust |
| F19 | S | Book credits read hj_items directly (outside HJ3's approved-only door) | Credits come via `hj3.approved()` | d1dadc7 | hj1/hj2 client-surface tests |

## Hygiene (P5)
- **Test leftovers archived:** in ≤50-row gzip chunks to Supabase `archive/rel3-*`, then deleted by exact id (`scripts/rel3_tidy.py`; dry run by default):
  - 86 orphan test `pdf_jobs` (fix1-catalogue.pdf);
  - 783 orphan test picture records (audit-/tscheck-/uitest- files, already gone from storage);
  - 360 library rows built only from them. These had shown as "Picture missing" in the Image library.
- **Fixture drop now cleans up fully:** `uitest_card1_fixture.drop()` also removes a test site's `pdf_jobs`, its picture records and its library rows.
- **Leftovers from the pod restart** (the earlier suite was killed mid-run) were registered and dropped by exact id:
  - 3 "tscheck GAL1" sites and their families;
  - `usel1-older-unit`;
  - the rel2-orphan package.
- **Two pictures were left Public by a test:** unreferenced upload records `593ca1ff…` and `436c6975…`, Public since a test on 2026-12-20. Set back to Private, with a `rights_audit` row (batch `rel3-hygiene`).
- **Restore bin:** 0 test rows (`trash_tidy` dry run).
- **Disk headroom:**

| Disk | Size | Used | Free |
|---|---|---|---|
| `/app` + `/data/db` (shared) | 9.8 GB | 7.3 GB (75%) | **2.5 GB** |
| Overlay | 154 GB | — | 120 GB |

  - The disk guard pauses below 1.5 GB and resumes above 2 GB.
  - Biggest items on the shared disk: Mongo 1.1 GB, node_modules 645 MB, .git 611 MB, memory/ 367 MB.

## Open — not fixed, with reason
| # | What | Why not fixed now |
|---|---|---|
| O1 | **Pod memory: 8 GB limit.** Full suite + crawl + frontend dev server together restarted the pod twice (~6 GB anon is normal load). With the backend under that load, `/api/health` stalled for more than 20 s while a GAL1 link import rendered PDFs | Infra (preview pod size). Production runs no tests or crawls. Mitigation: suites and crawls run one at a time (now documented) |
| O2 | **Ephemeral ports: only 1,024** (32768–33791). The crawl and tests together briefly hit "Cannot assign requested address" | Infra setting. Same mitigation: one heavy job at a time |
| O3 | **`/vv/meet/:sid`, `/vv/customers/:fid` and `/share/favourites/:token` were not crawled with a real id.** Preview has no Veena Vatika family and no favourites share | Covered by MEET3/VVC3 suites. Crawl them after the Owner's first VV family exists |
| O4 | `/present/<test session>`: 400 "This flat has no flat type yet" for a test family (tscheck-insp2) | Designed refusal on test data, shown calmly. Not a real family |
| O5 | ENG0 proof sheet (Owner-only diagnostic, 619 KB) takes about 6 s to render at 390 | Internal QA page, not on any client or meeting path |
| O6 | Poster list still 2.6 s, rendering 4–5 s at 390 (611 boards) | Needs paging. Studio-only tool |
| O7 | VV flat without a model now confirms like a regular family (since VVC3 shared profiles). Two older tests expected "This flat has no model yet": `sel1::test_vv_flat_without_model_still_says_so`, `gal2_errors::test_every_confirm_path` | **Product decision for CTO**: is confirming from the plan right for a VV flat without a model? Not changed |
| O8 | Supervisor `lib1-clip` (its `/root/vv-curation-venv` is gone) and `hj2-collect` (one-shot, finished) flapped as FATAL at boot | Set to `autostart=false` (preview-only programs). Needed only to run LIB1 CLIP or HJ2 by hand. `ops1_deploy::test_models_endpoint` stays red until the curation venv is rebuilt |
| O9 | Remaining suite failures | See "Suite (P4)" below. Each one is listed with its reason |

## Mobile (`/app/mobile` — not mine; for routing)
- `e1_tests/test_tscheck_app3_mobile.py` fails with `KeyError: 'vv'` on the hub shape (the same VV-flat-without-model change as O7). I didn't touch it.
