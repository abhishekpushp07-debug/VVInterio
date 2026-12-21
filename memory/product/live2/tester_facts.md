# LIVE2 · Phase 41: tester facts

Credentials: see `/app/memory/test_credentials.md`. Fixture sessions are in `/app/memory/product/sel1/fixture.json`: VV `vv.session`, and the older (legacy) family `older.session`. 0 paid AI calls. Not deployed.

## (a) Staying signed in
- `lib/api.js`: `BASE` is the page's own origin (`window.location.origin`) everywhere except localhost, where it is `REACT_APP_BACKEND_URL`. No other file reads `REACT_APP_BACKEND_URL`; 16 files now import `BASE`.
- `lib/auth.jsx`: only a real 401 signs the user out. A network error, timeout or 5xx keeps the user and shows the pill `connection-lost` ("Connection lost · Retry", button `connection-lost-retry`).
- Sliding session (`core._slide` plus the server middleware `live2_session_renew`):
  - When less than 6 h of the 12 h remain, the same session id gets a new expiry of now + 12 h, capped at sign-in + 7 days.
  - The cookie stays httponly, secure and lax.
- Sign in is double-tap safe: a ref guard means a second tap never sends a second login.
- `GET /api/health` returns `{ok, host, page_host, origin_ok}`. Live setup has a step `origin`; when it is not ticked, its detail says "ask Emergent Support to check the domain setting".

## (b) Way back in the presentation
- Section tabs are sticky under the meeting header for VV families (`p3-tabs`) and legacy families (`insp2-tabs`). The CatBar stacks below them (`headTop` / `stickTop`).
- Breadcrumbs (`present2/backstack.jsx`):
  - Inspiration room / category: `p4-crumbs`, e.g. "Back · Inspiration › World of Aesthetics › Living room".
  - Home Jewels grid / filter: `jewels-crumbs`.
  - Vibe Board Show All: `vb-showall-crumbs`. Board detail: `vb-detail-crumbs`.
- Viewers have a visible top-left Back:
  - `card-viewer-back` (product viewer)
  - `insp2-viewer-back` (legacy SpecViewer)
  - Details and the heart sheet close on back as well.
- Phone or browser back closes one level per press. At a chapter's top level it shows `leave-meeting` with `leave-meeting-stay` / `leave-meeting-leave`.
- Your home and Heart room plan have no drill-down screens of their own beyond the viewers and sheets above, which all close with Back.

## (c) VV Interio logo
- `POST /api/brand/logo-vv` (Owner only; Designer gets 403) fetches the logo once and stores it in Supabase-first storage under `brand/vv/<sha>/`:
  - full logo, PNG 1599×1066 (its original shape)
  - square mark, 512×512, black background
  - favicons at 32, 180 and 512
- It becomes the light and dark brand logo. On preview it is already set (`brand.vv_logo`).
- Public URLs: `/api/public/brand/logo/{light|dark}`, `/api/public/brand/mark`, `/api/public/brand/favicon/{32|180|512}`.
- Live setup step `logo`: "Brand logo · Use the VV Interio logo", with action button `live-step-logo-action`.
- `BrandLogo` sits in a dark rounded badge (`data-vv-logo="true"`). Below about 56 px it shows the mark (`BrandMark`) instead.
- Where it appears:
  - Sign-in `signin-logo`, staff home `home-logo`, sidebar `sidebar-brand-mark`, mobile top bar `topbar-brand-mark`.
  - Public site: header (mark) and footer (full).
  - Meeting header `present-brand-mark`, Welcome `welcome-logo`.
  - TV idle screen (full) and the TV corner mark `tv-corner-mark`.
  - Shared favourites and estimate pages: full logo, at h-16.
  - Favicon links in `index.html`.
- PDFs, new only; old frozen PDFs are not rebuilt:
  - Book: full logo on the cover and the mark in every page footer, which covers the Home Jewels page.
  - Quotation: full logo in the head.
  - Receipts and agreements (`cus2.render`): the mark top-right.
  - Estimates and editorial cards: already used the brand logo, so they now show it.

## Evidence
- `e1_tests/test_tscheck_live2.py`: 4 tests (health, sliding session, logo files, new PDFs carry the logo). LIVE1 Live setup steps updated.
- `e1_tests/live2_shots.py` → `live2/shots/` and `results.json`, at 1280, 1024 and 390, on the VV and the legacy family:
  - Before the fix: with position:static the tabs were off-screen after a deep jump. Now they are visible.
  - Breadcrumbs work, back closes room → viewer → asks to leave, Stay keeps the meeting, and nothing scrolls sideways.
  - The connection-lost pill shows on a network drop and on a 503 without signing out. Reloads and a new tab stay signed in, with 0 sign-outs.
- Third-party static requests only: Unsplash pictures, cdn.tailwindcss.com, assets.emergent.sh. Every API and media request goes to the page's own host.
- Snapshot `live2/snap_before.json` / `snap_diff.json`:
  - Families, deals, agreements, documents, visits, boards, hearts and approved jewels are unchanged.
  - The changed rows are all on test families: 3 `tscheck-app5-money` receipt payments, 1 version of a test family, test meeting sessions, and 2 LIVE1 fixture missing-picture rows.
  - The brand row changed (the logo). Sessions only grew.
