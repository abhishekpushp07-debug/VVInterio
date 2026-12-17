# Mobile iteration 1 — APP1 VV Studio staff app

## Routes (expo-router, /app/mobile/app)
| Route | Screen | Web source | API |
|---|---|---|---|
| /signin | Sign-in | pages/SignIn.jsx | POST /auth/login (token → SecureStore `vv_session_token`), GET /auth/me, POST /auth/logout |
| /(staff)/_layout | session guard (web `<Private>`) | StaffRoutes.jsx | — |
| /families | Families list | p5/Families.jsx Families | GET /families?q&status&archived, GET /cus2/summary (Owner/Consultant only), POST /families/{id}/present |
| /families/[id] | Family profile (tabs) | p5/Families.jsx FamilyProfile + cus/ProfileSections, Money, Quotation | GET /families/{id}, GET /cus/families/{id}/homes, /cus/families/{id}/measurements, POST /cus/measurements/{mid}/apply, GET/POST /cus/families/{id}/docs, GET /cus/docs/{did}/file, GET /families/{id}/review, GET /families/{id}/selections/{ref}/pdf (money roles), GET /families/{id}/quotations (Owner/Consultant/Estimator), GET /cus2/families/{id}/money (Owner/Consultant), POST /families/{id}/notes, GET/POST /families/{id}/shares, POST /families/{id}/shares/{sid}/revoke |
| /families/[id]/measure | Site measurement form | ProfileSections MeasureForm | POST /cus/families/{id}/docs (category Photos, multipart → Object Storage), POST /cus/families/{id}/measurements |
| /families/[id]/films | Films & walkthroughs for the flat | p5/YourFlat.jsx | GET /families/{id}/your-flat?unit_id |
| /present/[sid] | Light Present, six chapters | p5/Present.jsx, Stage.jsx, p6/InDesignChapter + FitViews, space/Space.jsx, p7/ColoursChapter, p6/CustomiseChapter, p7/ReviewChapter | GET/PATCH /present/{sid}, POST /present/{sid}/end, GET /films, GET /families/{id}?meeting=true, /your-flat, /indesign?theme&unit_id (never prices=true), /fit, /colours, /customise, /review |
| /library | FM1 library (Owner/Designer) | fm1/MediaHub.jsx | GET /fm1/library |
| /player | Film / walkthrough player | fm1/Walkthrough.jsx, meeting/Cinema.jsx | POST /fm1/media/tour/{id}/open + /watch, POST /films/{id}/play (welcome film only) |

## Decisions
- Auth: same session JWT the web keeps in the httpOnly cookie, sent as `Authorization: Bearer` (backend accepts it). Cached user lets the app open offline.
- Role rules copied from the web: money = Owner/Consultant, quotation = Owner/Consultant/Estimator, library = Owner/Designer. Money endpoints are never called for other roles. Extra guard: Timeline lines with ₹ / receipt / quotation words are hidden for non-money roles (the backend already filters them). Selection PDFs (older ones may carry a price range) are listed for money roles only.
- Present on the phone is read-mostly: chapter changes PATCH the session (TV follows); no reactions/choose/confirm writes. No price field is requested or rendered.
- Staff images (/api/media, /api/cus/docs/.../file) load with the Bearer header (native) or as blobs (web preview) — src/AuthImage.tsx.
- Walkthroughs: react-native-webview on phones, sandboxed iframe on the Expo web preview (WebFrame.web.tsx). Film files (.mp4, e.g. tour1-atelier) play natively with expo-video + ±10 s seek; YouTube films play in the web view embed.
- Offline: fetch failure → ApiError(offline) → "You're offline — changes are not saved"; measurement form keeps typed values and photos picked offline upload on Save.
- Meeting notes use POST /families/{fid}/notes (FM5) everywhere (the web profile's quick note uses /cus/families/{fid}/notes; both land on the same Timeline).

## Dependencies added (yarn)
expo-image-picker, expo-video, expo-file-system, expo-sharing, @react-native-community/netinfo, @expo/vector-icons, expo-clipboard, @expo-google-fonts/cormorant-garamond, @expo-google-fonts/manrope

## Test data
- Created family `tscheck-app1 Mobile family` (FS-2026-06431, id bc25d283b84b, flat C-1102) — measurement (2 rooms, 1 photo), a share link, a meeting note, one Present session.

## Known / deferred
- Library is Owner/Designer only (web rule) — a Consultant cannot open the Atelier film from the library; it plays from any flat it is linked to.
- Writes not mirrored on the phone (web-only): deal/payment/agreement edits, quotation edits, new family, room scope edits, design choose/confirm.
- Expo web preview cannot show the NetInfo offline banner under Playwright offline emulation; the save-time offline message works.
