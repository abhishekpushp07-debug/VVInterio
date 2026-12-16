# QA1: whole-suite health check (preview)

Classes:
- **(a)** real regression, fixed in app code.
- **(b)** stale expectation after an intended change (phase cited), test updated.
- **(c)** isolation, ordering, shared state or environment, fixed with fixtures, snapshots or waits.

No test was deleted.

## 1 · Paid-AI and zero spend
- **The 3 'narrative' rows (1485 → 1488):** none was a paid call. Each was a *forced failure* from the `X-VV-Force-AI-Failure` test hook (`ok: False`, `ms: 0`, detail "forced AI failure (test hook)"), from `tests/test_pres4.py` and `tests/test_vv_phase7_iter14.py`. The hook raises before any client exists.
- **(a) fix** in `selprice.py`: test-hook failures (narrative and band) no longer write an `ai_calls` row, because no AI call happened.
- **Real paid calls were already gated** by `backend/conftest.py` (`VV_ALLOW_PAID_TESTS=1`), which wraps requests, httpx and urllib for both `tests/` and `e1_tests/`. Those tests skip by default; see §4.
- **New zero-spend layer** in `backend/conftest.py` (default on):
  - provider keys are removed from the test env (EMERGENT_LLM_KEY, OPENAI, ANTHROPIC, GEMINI, GOOGLE, FAL);
  - AI provider hosts (OpenAI, Anthropic, Google AI, fal) and Universal Key paths are blocked before any network I/O;
  - `emergentintegrations` LlmChat is replaced by a fake that returns canned text;
  - a blocked attempt **fails its test even when the test catches the exception** (autouse guard).
- **Proof:** `e1_tests/test_qa1_zero_spend.py`.
  - It runs an inner test that catches a blocked `api.openai.com` call; the inner run fails with "QA1: test attempted an AI provider call".
  - It also checks that there are no keys, the fake client is in place, and other hosts still resolve.
  - It never makes a paid request.
- **What the guard covers:** the test process only. The backend server keeps its key. Paid routes are refused by the HTTP gate before the request is sent, and the Owner paid-AI switch stays off.
- **`test_tscheck_fm4a_http`:** the exact-1485 check is now relative: `ai_calls` count and spend are unchanged during the test.
- **Ledger:** `ai_calls` was **1488 / ₹1446.05 before and after** every full run of both suites (runs 1–3).

## 2 · Test → class → fix
| Test | Class | Fix |
|---|---|---|
| `GET /enquiries` 500 (`estimates_enquiry`, `phase3_calculator`) | (a) | One archived proof row had no phone, so the whole inbox crashed. `routes_calc.enquiries` now hides archived rows, the same as Leads. |
| Room-recipe "looks using" 500 (`phase4b` override) | (a) | It crashed when a look's flat type had been deleted. `looks.looks_using` now skips orphaned looks. |
| `p4b` create looks KeyError / race | (a) + (c) | `create_looks` raced the HOT1 background preparer (DuplicateKey → 500). It now reports that look as skipped. Tests accept created + skipped = every Live design. |
| `fm4a` placements (Bedroom 2 12′×10′ got a band-M ceiling) | (a) | "Rooms like yours" groups were matched at the anchor size (+4″). Size checks now use the group's smallest room. `fit.MATCH_V` m7 → m8. Real flat types lost 3 of 3,717 options. |
| `p6_selection` check_fit | (a) | PRES3 passed an empty slot to `compatible()`, so "Check fit" never showed. `pres3.option` now gets the slot. On C-1102 no slot has a width rule now, so the test checks fit states instead. |
| `fm2_tag_cov_safety` tag fix | (a) | Since FM4-A, reviewed cards match on `reviewed.type`, so the Owner's tag fix had no effect. `fm2` tag fix now also updates `reviewed.type`. |
| `phase10a` x1001 films 13–19 s | (a) | ID2 designs with few pictures made films shorter than 20 s. `lookfilm` now holds every slide a little longer so a film is never under 20 s. |
| `migration` ×4, `p8 editorial` gallery, `phase1` ×3, `c10_2_step0` | (c) env | `/opt/vv_source` was lost when the container moved. Restored from the Owner's uploads (catalogues, Master PDF, 9 mood-board references), plus the in-repo source_data. |
| `p8 editorial` styles, `p4b` styles/flat view, `p6` 5 styles / compare 3 | (b) ID2 | 72 designs (24 per level); compare up to 4. |
| `p6` / `phase6_iter12` Champagne Mist greyed out, `hot1` "being prepared" | (b) HOT1 / SIM2 | Unprepared designs are hidden; the note reads "Getting designs ready…". |
| `p6` price_label, `p7` snapshot price, `p7_confirm_pdf`, `p8 selection_v2`, `phase7` PDF, `phase7_iter14`, `phase8a`, `phase6` TV price, `phase5_iter9` show_prices | (b) PRES4 | Prices are out of the meeting, TV and Selection PDF. |
| `phase7` price = hand formula | (b) PRES3 | The engine adds "Finishing touch" lines. The hand formula covers the look, and touches are tested in PRES3. |
| `phase6_iter13` apply_rooms "unapproved" | (b) PRES3 | Every non-draft item is offered ("More from our library"). The rejected case is now a draft item. |
| `p8 / phase7 / phase8b ×2` 6 collections | (b) MB23 | "Board library" collection added. |
| `p10_public` Aranya 404 | (b) X1011 | Aranya Heights is on the website unless hidden. The test follows `show_on_website`. |
| `p10_public` WhatsApp None | (b) | The studio phone was set later. WhatsApp follows the phone. |
| `id2` q447, `pres2` ai_calls 979 | (b) ENG0 / FM2b | Owner-approved generation (eng0_*, fm2b_*) and the user-triggered price explanation are excluded. |
| `eng0_proof` totals / 10 per cell / fill % / ai_made | (b) | Owner minimums of Dec 15 (15·15·10·10), the FM4 categories, and later owner-approved ENG0 waves. |
| `c10_2_step0` renderer 3 | (b) | The renderer is now 4. |
| `phase10a_films` mp4 409 | (b) | Film continuity: the previous film is served with `X-Film-Current: 0` while the new one renders. |
| `id1_auto_v2` decided_by / unsure | (b) FM4 / FM2 | FM4 visual approvals; the unsure Candidates were all reviewed, so the test seeds one. |
| `c10_5a` demo list / demo-site count | (b) + (c) | Real projects were added later (superset check); demo-site count is snapshotted; tscheck projects made in-run are ignored. |
| `phase9b` x920 50 looks | (b) | Fewer flat types now. Every re-published look stays active at rev ≥ 2. |
| `phase10a` all looks in range (hung the suite) | (b) | About 15,000 looks now. The test checks one per design (72) plus every look of one flat type. |
| `phase4b_iter8` activate tests ×7 | (c) HOT1 | The preparer activates complete looks, so the fixture opens a fresh draft that differs. |
| `phase4b` six-room looks incomplete | (c) | The test waits for the background preparer to finish filling. |
| `pres3` delete blocked, `pres3_iter48`, `t1_c10_3` referrals | (c) | They pointed at tscheck families archived as residue. Now the seeded TEST P7 Demo (Confirmed) family. |
| `p102_leads` other consultant | (c) | It relied on the hardening suite's user. It now creates its own (via `/people`, because tscheck users are hidden from the picker). |
| `p8 selection_v2` frozen v1 PDFs 404 | (c) | Archived families' PDFs are checked from storage. All 18 hashes are unchanged. |
| `p5_films` 409 duplicate | (c) | The SIM1 retest left films. It now archives the films it pasted, and p5 archives stale copies of its test links. |
| `fm2_retest` tscheck-fm2 layouts left | (c) | The e1 fm2_tag and fm2_reuse tests now delete their layouts. |
| `sim1_archived_family_delete`, several 404s | (c) | **Root cause:** each xdist worker's teardown archived *all* tscheck data while the other worker was mid-test. Archiving now runs once, after all workers. The in-suite archive test only touches records older than 10 minutes (by `_id` time). |
| `phase9a` x912 guard | (c) | The Motor client was bound to another event loop. The guard now runs in its own process. |
| `phase8b_iter18` brand absent | (c) | Another module saves test brand details and restores them; the test waits for the restore. |
| `phase1` unauth sweep timeout | (c) | 30 s → 90 s under the parallel run. Every request also gets a 240 s default timeout: a request with none hung a worker. |

### 2b · Second round (16 Dec, runs 8–18)
Environment incidents first (not code): run 8 died when MongoDB stopped because `/data/db`'s volume was full (pip / npm caches removed, 1 GB free since; no data touched). The container was later moved: `/opt/vv_source` (catalogues, Master PDF, 9 mood-board references) vanished again and was restored from the Owner's uploads. Run 10 started without the backend URL in its environment (runner fixed). Run 16 died because a test-file edit made the backend reload, and the reload hung (so: no edits under `/app/backend` while a run is going).

| Test | Class | Fix |
|---|---|---|
| `fm2/needed` 502s (`TestKitBulkVV`, `TestBulkDrop`) | (c) app-side residue | 518 `tscheck` flat types from today's runs had piled up; "Most needed" walked each (>200 s). Session-end archiving now also archives `tscheck` flat types, and "Most needed" skips archived ones (5.9 s). `test_residue_archived_not_deleted` expects the new `flat_types` key. |
| `test_fifteen_looks_and_no_duplicates`, `test_override_and_recipe_update` | (c) | The override test changed the seeded `modern-2:living` sofa and never put it back: it toggled each run, and on alternate runs matched Graphite Line's sofa (duplicate). It now restores the recipe; its "all other looks need the update" check accepts looks that already hold the new sofa (made by earlier runs). Seeded recipe restored to `sofas:13` (seed rule); GM 3C Slate Studio's rev 2 (left active by the disk-full crash) superseded, seeded rev 1 active again. |
| `TestShare` ×2 | (c) | An interrupted run left a choice on the test option; the test now starts from no choice. |
| `test_no_tscheck_fm2_layouts…` / `fm2_reuse` | (c) | `fm2_reuse` now always trashes its two flat types (fixture), and asserts the trash call; archived residue counts as put away. |
| `test_seeded_projects_and_search` | (c) | Another worker's transient flat type in Green Meadows; the seeded six must stay and the count must add up. |
| `test_rights_bulk_confirm…` | (c) | Another worker holds its own upload Public for a moment; poll up to 10 s. One `tscheck.png` left Public by run 10 set back to Private. |
| `TestCustomerRegression` 409 | (c) | Other tests call `random.seed()`, so the "random" mobile repeated across runs; now `SystemRandom`. |
| `test_films` | (c) | Another run's film can be listed first; find this film by id. |
| `test_find_flat_not_found_prices` | (c) | The Aranya page (25 flat types × looks) takes 10–25 s while the other worker loads Mongo; 180 s for that one call. |
| `test_enquiry_fields_and_roles` | (c) | Re-sign-in if another worker ended the session; the status is shown on failure. |
| `fm1b` upload `Connection reset by peer` | (c) | One retry when the preview ingress resets an upload. |

## 3 · Done criteria (final, 16 Dec)
Default parallel run (`pytest.ini`: `-n 2 --dist loadscope`), runner `/root/qa1_run.sh` (e1_tests then tests/, with ai_calls count and ₹ spend before / between / after). Logs: `/root/R_e1_N.log`, `/root/R_t_N.log`.

| Run | e1_tests | tests/ | ai_calls / ₹ before → after |
|---|---|---|---|
| 17 | **233 passed, 8 skipped** (397 s) | 1 failed (video-visit slot race → fixed) | 1488 / 1446.05 → 1488 / 1446.05 |
| 18 | **233 passed, 8 skipped** (503 s) | **1007 passed, 30 skipped** (1232 s) | 1488 / 1446.05 → 1488 / 1446.05 |
| 19 | — | **1007 passed, 30 skipped** (1254 s) | 1488 / 1446.05 → 1488 / 1446.05 |

- **Both suites green twice in a row:** e1_tests runs 17 + 18, tests/ runs 18 + 19. Zero paid-AI rows and zero spend added across all of them.
- **Frozen PDFs unchanged:** every PDF record that existed at the FM2b-R snapshot (15 Dec 23:12) still has the same path + hash: plan files 130, poster renders 1,010, payments 835, agreements 52 — 0 changed, 0 missing (`frozen_after_run19.json`, `frozen_compare_run19.json`).
- **Chosen designs:** 274 of 277 families' selections byte-identical. The 3 that changed are the suites' own fixture families (`c2e14e50a00b` quiz FID, `1741ed7d2279` iter40 FID, `64591245f038` FIT1 proof): reaction / compare / version counters those tests write each run. No real family changed.
- `/api/health` and `/api/openapi.json` return 200 after every run.
- Git clean after the final commit (test runs rewrite `test_reports/` screenshots; restored with `git checkout -- test_reports`).

## 4 · Skips (all listed, with reasons)
See `skips.txt` (from `-rs`):
- **PAID AI** (Live Helper, AI price band job, Gemini/Claude narrative, AI tag job): these need `VV_ALLOW_PAID_TESTS=1` and the Owner's paid-AI switch.
- **No data in this preview:** tests that skip themselves when there is nothing to check, each with its reason line.
- Counts in the accepted runs: tests/ 30, e1_tests 8 (38). New since run 7: `test_vv_id1_pictures` skips when Wikimedia returns no free-licence picture at that moment (external). The Sunday walk-in skip's reason text describes an old bug: `walk_in` now checks weekly hours / leave / branch (`works()`); the test still skips because it cannot set "now".
