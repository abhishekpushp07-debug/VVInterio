# HOME H6 — Tester facts (preview only; never deploy)

Sign in: owner@vvinterio.test / VVstudio#2026 (Designer: designer@…, Consultant: consultant@…, same password). `/tmp/hj5.stop` must exist (HJ5 OFF).
Fixture: `memory/product/home1/fixture.json`, test project "uitest HOME1".
- **A**: model `dd6f41d8d983`, T-site link, all features.
- **B**: model `68065e2b30f5`, OLIVE link, no features yet.
- **C**: model `eb099bbda3ea`, no link (the checks set one for a moment, then delete it).

Each test family must end with 6 Home designs; tests remove what they add.

## Production detection (REQ-3149 / REQ-3148)
`gal1.production(request)` (from IND2): production when `APP_URL` or the request host is not a preview, local or emergent host. To fake it in a test, send `Host: vvinterio.com` to `localhost:8001`.

## What to check
| REQ | Where | Expect |
|---|---|---|
| 3148 | PUT `/api/vv/models/{C}/home-link` with `{url}` | Preview: own-origin non-T-site path → 400 "That link points to this app itself…"; `https://127.0.0.1.nip.io/` and `169.254.169.254.nip.io` → 400 private. Production: the T-site and any `*.preview.emergentagent.com` host are refused too. A host that doesn't resolve is allowed (the browser frame just fails). |
| 3149 | GET `/api/home1/tsite`, `/tsite/deny`, `/tsite/hang` with `Host: vvinterio.com` | 404. On the preview host → 200. |
| 3150 | Home iframe | `sandbox="allow-scripts allow-same-origin allow-forms allow-popups"`, `allow="fullscreen; clipboard-write"`. OLIVE ♥ and Zoom still work. |
| 3151 | 31st capture or screenshot in one minute for one meeting | 429 "Too many saves in a minute — wait a moment and try again · Ref …" |
| 3152 | Zoom | Picture only in memory (15 min); 0 new `home_designs` and 0 new files. |
| 3153 | `python tidy_orphans.py` (dry run) | Lists un-hearted Home designs older than 30 days, plus their pictures when nothing else (e.g. a confirmed version) holds them. `--apply` deletes them. |
| 3147 | capture meta | space as a string, colours as `[name,hex]` pairs, hex without `#`, no story, no swatches → all saved cleanly. Junk entries are dropped. |
| 3146 | model / tower Home box → **Test my site** | 11 rows. T-site: all ✓. `?features=0`: features / open space / theme ✗, and the fix line says "Copy update". OLIVE: ready ✓ and features ✗ (and today also "open link" ✗). `/hang`: ready ✗. `/deny`: frame ✗. Nothing is saved (link unchanged). |
| 3154/3155 | Studio → "How Home works · rollout" (`/studio/home-sites`) | 7 guide cards. The board shows the VV towers Aqua, Aries, Marine, Olive, Orion, Pearl. "Show test projects" adds uitest towers (A = ready). Consultant gets 403. |
| 3156 | Studio → Live setup | "Home sites (status only)" with links, connected, last capture and errors (7 d). It never blocks "All done". |
| 3157 | `memory/product/rel1/production_pack.md` §9 | No new keys/env; fonts.css CORS; frame origins. |
| 3158 | PKG1 `pkg1-20261229-1c314de` (stored) | Leak scan 0; 292/292 MANIFEST sha256 match. It has home1–home6, the T-site html, HomeSites, homeTest and `docs/11-home-and-vv-connect.md` with both exact texts. **GitHub push held**: the repo is public now (see report). |
| 3159 | `e1_tests/h6_regression.sh` | One run per area; results in `/tmp/h6reg/summary.txt`. |

Browser: `python e1_tests/home4_browser_check.py test_my_site home_sites` (and the H1–H4 checks). Backend: `pytest -n 0 e1_tests/test_tscheck_home6.py`.
