# APP6 · tester facts (mobile — Expo staff app, Phase 42)

Credentials: `/app/memory/test_credentials.md` (Owner, Designer, Front desk). 0 paid AI calls. Never tap "Read with AI". Not deployed.

## Open the app
- Expo web preview: https://vv-interiors--7a7aqah4.expo.preview.emergentagent.com (phone: Expo Go → the tunnel QR, or the same URL in a phone browser).
- Check at 390 × 844 and 820 × 1180.
- **Browser back = hardware back in the preview** only for in-app navigation. Open the meeting by tapping **Present** on the profile, not by typing the /present URL, because a typed URL is a new page load that the app can't hold.

## Fixtures (exact IDs)
| What | ID |
|---|---|
| Meeting family "tscheck GAL2 SEL1 Olive" | profile `/customers/64b2b99c2cb9` → Present resumes `/present/1a5ab5c416c1` |
| HJ4 fixture files | `/app/memory/product/hj4/files/` (brass-table-lamp.jpg, ceramic-vase.png, tiny-tray.jpg, wall-mirror-small.jpg, IMG_2041.jpg, near-brass-table-lamp.jpg, decor-catalogue.pdf, broken.pdf) |
| HJ4 switch | `settings.hj4.upload`. It is ON on preview; restore it to exactly what it was. |

## HJ4 upload test runs (fake store only)
1. Run `python /app/memory/product/app6/app6_key.py start` (pattern from `e1_tests/hj4_shots.py`). It refuses to start if any real upload row exists (`source:"upload"` without `uitest`). It writes a 1-hour `settings.uitest_key:<8>` row, snapshots the hj4 switch row, and counts AI calls.
2. In the browser, add `x-vv-uitest-key: <key>` to `**/api/hj4/**` only, using Playwright `page.route`. Also fulfil `**/api/live1/missing` locally, because fake-store pictures don't load and would otherwise create LIVE1 "missing" rows.
3. Do ONE run at a time. `python /app/memory/product/app6/app6_key.py guard` must show `real_rows: 0`.
4. Run `python /app/memory/product/app6/app6_key.py cleanup`. It deletes, by exact id, the uitest `hj_items` created since t0, their audit / undo rows, the `media_missing` rows for those assets, the PDF jobs / candidates / pages, and the key. It then puts the hj4 switch row back exactly. Both APP6 runs ended with real_rows 0, uitest_rows 0 and paid_ai_calls 0.

## Steps per journey
- **JRN-1960:** Sign in, double-tapping "Enter the studio". The network log shows one `POST /auth/login`. The full logo (dark badge, own ratio 1599×1066) shows on sign-in (`signin-logo`), the staff home (`home-logo`) and the meeting Welcome (`welcome-logo`). The mark shows in the header (`topbar-brand-mark`) and the meeting header (`present-brand-mark`).
- **JRN-1961:** Return 503 for `/api/families?…` (or go offline), then type in search. The "Connection lost · Retry" pill appears (`connection-lost`) and you stay signed in. Retry (`connection-lost-retry`) clears it. Only a real 401 returns you to sign-in.
- **JRN-1962:** Meeting → Inspiration → World of Aesthetics. The section tabs and category bar stay in the sticky slot. Tap a row title (`p4-open-<id>`) to see the crumbs "‹ Back · Inspiration › World of Aesthetics › Sofas & Sectionals". Tap a card to open the viewer with its top-left "‹ Back" (`card-viewer-back`). Then go back three times: the viewer closes, then the category closes, then "Leave the meeting?" appears. Stay keeps the meeting. Back again, then Leave, opens `/customers/64b2b99c2cb9?project=…`.
- **JRN-1963:** Vibe Board → Show All (crumbs `vb-showall-crumbs`) → a board (`vb-detail-crumbs`). Each back closes one level. In Home Jewels, pick a Style filter, then Grid (`jewels-crumbs`). Each back closes one level, then "Leave the meeting?" appears.
- **JRN-1964:** Owner → menu → "Studio · Home Jewels" (`menu-home-jewels-btn`) → Upload. Use "Photo library" (`hj4-choose`) to pick brass-table-lamp, ceramic-vase and tiny-tray. The toast reads "tiny-tray.jpg: Too small (520×400) — the short side must be at least 600 px". The two remaining cards get their categories guessed (Table & floor lamps, Vases) and a palette. Add room and style tags, then "Save 2 to Home Jewels". Both cards show "✓ Added · approved" and the toast reads "Added 2 to Home Jewels · Undo this upload". Pick brass-table-lamp again: "Already in Home Jewels · Open · not added again". wall-mirror-small shows "Small picture — fine, but sharper is better". IMG_2041 has no guess, so Save stays disabled ("1 need a category").
- **JRN-1965:** Tap PDF (`hj4-pdf-choose`, document picker) and choose decor-catalogue.pdf. It shows "Reading page x of y", then the review grid: 5 pictures, 4 ticked, and "p2 · too small" on one. "Add 4 to Home Jewels" gives "Added 4". broken.pdf gives the toast "Couldn't read this PDF — broken.pdf has no pages · Ref VV-…". In My uploads, "Undo this upload" gives "Upload undone — 4 jewels hidden" and the tiles read "undone". Restore gives "Restored 4 jewels". Edit → Save gives "Saved — the meeting shows it now".
- **JRN-1966:** Front desk: the menu has no Home Jewels entry, and `/studio/home-jewels` shows "No access". As Owner with the switch OFF there is no `hj-tab-upload`; turn it back ON after. APP5 regression at 820: 504 vibes, "almirah" gives 1 category, 25 confirmed rows, the Summary Keep switches and NOTE1.

## Known test limits
- The server never shows uitest (test) jewels in the meeting chapter on preview (`hj3.py`: "a meeting never shows a test jewel"). So "shown in the meeting's Home Jewels" can only be proven by a real upload or by the backend's local HJ4 test.
- Pictures stored in the fake store don't load, which is expected for test rows. On staff screens they show the LIVE1 "Picture missing" tile.
