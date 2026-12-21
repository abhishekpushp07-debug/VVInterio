# APP5 · tester facts (mobile — Expo staff app)

Credentials: `/app/memory/test_credentials.md` (Owner / Consultant / Designer / Front desk / Estimator). Never use real families.

## Open the app
- Expo web preview: https://vv-interiors--7a7aqah4.expo.preview.emergentagent.com (sign in, then use the paths below).
- Phone: Expo Go → scan the QR from the Expo tunnel, or open the same URL in a phone browser.
- Check at 390 × 844 (phone) and 820 × 1180 (tablet).

## Fixtures (exact IDs — from meet3 / vbl1 / insp6 / vvc3 / live1 / note1 / drm1 / gal1 tester facts)
| What | ID / path |
|---|---|
| VV project (Families of Veena Vatika list) | `/customers?project=ffc6b02ece33` |
| MEET3 fixture family "tscheck GAL2 SEL1 Olive" | profile `/customers/64b2b99c2cb9`, meeting `/present/1a5ab5c416c1` |
| — Living room (vibe USEL1) | room `2cce3910e3`: Coffee table kept, Rug rejected (baseline) |
| Vibe Board grouped board | `LUX-22` "Burgundy Club" (Luxe · Living room, 3 room products) |
| GAL1 gallery family "uitest GAL1 Olive family" | profile `/customers/2e6a9889db73` → Present (9 imported photos); session used `fbf9d7e7fb3c` |
| INSP6 Specific chip bar | `python e1_tests/uitest_pre3_fixture.py` → family A session (printed) — drop with `--drop` |
| NOTE1 / DRM1 meeting "Moonlight" | `/present/2a030eed3feb` (Summary) — restore with `uitest_note1_fixture.py` / `uitest_drm1_fixture.py` |
| VVC3 payment | borrow a fixture family with `gal2_borrow.borrow(...)` (see `/tmp/app5_borrow.py` pattern), give it back after |
| Server switches (do not change) | `/api/meet3/settings` pdf_in_meeting = false; fc_swap ON |

## Test steps per journey
- **JRN-1920** Families list title reads "Families of Veena Vatika". GAL1 family → Present → Your home: big stage, ‹ › / swipe, thumbnails, ⤢ Full screen (`gal-full`) → black full screen with ‹ ›, thumbnails, ♥ (`gal-fs-heart` opens the ♥ sheet on top), ✕. Plans below.
- **JRN-1921** `/present/1a5ab5c416c1` → InDesign: "504 vibes" (`vb-count`), Colour / Room / Style chips, search. Grouped cards show "N looks". "Show All 504" (`vb-show-all-everything`) pages 10 (phone) / 12 (tablet); every card has its picture. Search "burgundy" → 22 → Show All → `LUX-22` → detail: picture, swatches, "Also in this vibe" (3 tiles). Use this vibe → Living room → Save → toast with Undo → **tap Undo** (Living goes back to USEL1).
- **JRN-1922** Inspiration → Specific: horizontal chip bar under the chapter bar (tap a chip → jumps to that row). Inspirational: False ceiling 559 (fc_swap). WoA: first chips Sofa · TV unit · Bed · Headboard · False ceiling · Kitchen · Wardrobe…; search "almirah" → Wardrobe; "xyzq" → "No category matches 'xyzq'" + Clear.
- **JRN-1923** Home Jewels: approved-only, labels incl. "Bookends & Showpieces". ♥ a jewel → Heart shows it → **remove it again** (♥ sheet → Remove).
- **JRN-1924** Summary (meeting, PDF switch OFF): no book/PDF/versions. Living room → "Products from the vibe": switch Coffee table OFF → "Rejected" + Undo toast → **switch back ON**. Final confirmation confirms a new version (only when changed).
- **JRN-1925** Heart: Confirm works with nothing chosen ("Confirmed vN"); second tap → "Already confirmed as version N"; no Download in the meeting.
- **JRN-1926** Profile `/customers/64b2b99c2cb9` → Confirmed selections: Create PDF (Owner/Consultant/Designer) → "Making PDF…" → "PDF ready" → Download / Share; Make again adds r2.
- **JRN-1927** Owner profile → Payments: Add payment with GST → card + Receipt PDF. Front desk: no Payments / Agreement / ₹ at all. Summary also has Notes per space, Remarks and Upload your dream.
- **LIVE1** Customer screens (Present) show a calm grey tile + title when a picture is gone; staff screens show "Picture missing" (+ "Re-upload" for Owner/Designer, toast with Undo). Reported once per asset to `/api/live1/missing`.

## Data touched by the APP5 self-test (all restored)
- MEET3 fixture: Keep toggles flipped and restored (Coffee kept / Rug rejected); versions v18, v19 confirmed (expected by JRN-1925); v19 PDF made + r2.
- Vibe "Use this vibe" for Living → Undone (USEL1 again).
- Jewel ♥ added → removed.
- NOTE1 point saved → Undone; fixture script re-run. DRM1 one picture uploaded → `uitest_drm1_fixture.py` removed it.
- Payment on a borrowed family → payment, deal deleted; family given back.
- PRE3 fixture created → dropped. GAL1 family got a new Present session (fbf9d7e7fb3c).
- PDF-in-meeting switch never touched. 0 paid AI calls.
