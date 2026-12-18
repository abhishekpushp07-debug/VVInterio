# Mobile iteration 2 — APP2a (JRN-1100..1117)

## Results in the Expo web preview (390×844, 360×740, 1024×1366)
- JRN-1100 chapter bar order matches the web. JRN-1101 Specific grouped room → category; provenance uses the web's provenance() wording ("Made for this flat / tower / project"; raw `from` "From tower TS1" in the site photos viewer).
- JRN-1102 pool Room=Kitchen → only Kitchen cards, labels "VV library" / "Inspiration board" / "From another VV home"; first 6 thumbnails 1.3 s; Specific 0.3 s.
- JRN-1103 WoA room filter + viewer; "See the whole home" shows for approved boards (MB-011 tested) and not for MB-206. MB-099 is NOT in /vibe/codes in the preview DB right now (43 approved codes; another builder is redrawing posters), so it shows no button today.
- JRN-1104 hearts (specific, pool picture, board) → book Living / Balcony room pages via the same API.
- JRN-1105 offline heart → "Couldn't save — try again", label stays "Heart".
- JRN-1106/1108 book cover → 16/17 via next, dots follow, List view toggles, 0 ₹; share link + wa.me opens; PDF opens (blob tab on web; share sheet on phones).
- JRN-1109 every one of the 72 designs currently has an approved best vibe (best-all = 72), so the "no card" case can't be shown with today's data; the code renders nothing when missing.
- JRN-1110/1112 5 photos, uploads 3–5 aborted → "2 photos added to TS1-101 … 3 not sent … Retry" → retry → exactly 5 on the server, category/room set; 4000×3000 test photo stored as JPEG 3000×2250.
- JRN-1111 tower photos show in TS1-101's resolved list as "From tower TS1" (identical bytes are de-duplicated by sha256 server-side — use different photos when testing).
- JRN-1114 Consultant / Front desk: "Only Owner or Designer can add photos", no add buttons.
- JRN-1116/1117 Front desk walk of profile, 7 chapters, Inspiration tabs, viewer, book, sites: 0 ₹, no control < 44 px, no overlaps (the scan's only hits were controls hidden under the full-screen viewer).
- Screenshots: /app/memory/mobile/app2_screens/*.jpeg

## Test data (all archived/revoked after)
- Family tscheck-app2 Mobile family (FS-2026-09485, 13f1ffe6bbec, C-1102) — 3 hearts, 1 share link (revoked), Present sessions; archived.
- 9 tscheck-site-*/tscheck-tower-* spec items on TS1-101 (9544700e8afc) and tscheck-fm1-tower (2a94f379da4c) — archived.

## Not on the phone (web-only staff tools)
- SpecViewer "Show on TV", "Move to…", "Hide from this flat"; pool "Show on TV"; PDF catalogue upload; per-photo caption/category overrides (one setting applies to all photos).
