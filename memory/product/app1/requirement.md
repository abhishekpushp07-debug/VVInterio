# APP1 — VV Studio mobile app (staff companion, Expo)

Version: app1 (17 Dec 2026). Mirrors the existing web app ([../overview.md](../overview.md)) into `/app/mobile/` against the same FastAPI backend. No backend behaviour changes.

## Goal
Consultants and site staff carry VV in their pocket. On the phone they can:
- sign in
- find a family
- take site measurements with photos
- check money, if their role allows
- open a light Present for the family on a phone or tablet
- play walkthroughs and films

## Decisions (root, as CTO)
- The first mobile release is a **staff** app, because staff do daily work on site. A family/client app comes later, since families already get share links. (interpreted)
- Expo (React Native) in `/app/mobile/`, built by e1_expo_frontend_dev, using only existing `/api` endpoints. Any missing endpoint is reported, not invented.
- The same email/password sign-in and role rules apply. Money stays hidden from Designer and Front desk exactly as on web.
- The VV design language carries over: calm neutrals with blue / amber / red status colours and no green UI chrome.
- No paid AI, no prices in Present, and no new backend packages.

## Functional requirements
- REQ-1170 [always] The app shall sign staff in with their existing VV email and password and keep the session until sign-out.
- REQ-1171 [unwanted] If sign-in fails, then the app shall show "Email or password is not right" without revealing which.
- REQ-1172 [always] The app shall show a Families list with search by name, phone or flat code.
- REQ-1173 [event] When staff open a family, the app shall show Home/rooms, Measurements, Documents, Timeline and, for money roles only, Deal, Payments and Quotation summaries.
- REQ-1174 [state] While the user is a Designer or Front desk, the app shall hide every money figure, receipt number and quotation.
- REQ-1175 [event] When staff add a measurement, the app shall let them enter each room's L × W × H in ft-in and attach photos from the camera or gallery, then save through the existing measurements API.
- REQ-1176 [unwanted] If the camera permission is refused, then the app shall offer the gallery and explain how to allow the camera.
- REQ-1177 [event] When staff add a meeting note, the app shall save it to the family Timeline.
- REQ-1178 [event] When staff tap Present, the app shall open the six chapters (Welcome · Your home · Designs · Colours · Choose items · Summary) for that family, with no prices.
- REQ-1179 [always] The app shall show Room by room with the Product sizes / Spacing status words (Comfortable / Tight / Not workable) where the web shows them.
- REQ-1180 [event] When staff open Films & walkthroughs for a family's flat, the app shall play linked films natively and walkthroughs (Pearl, Marine views) in an in-app web view.
- REQ-1181 [event] When staff tap "Share with the family", the app shall create the existing private share link and open WhatsApp with it.
- REQ-1182 [unwanted] If the network drops, then the app shall show "You're offline — changes are not saved" and keep the unsaved form.
- REQ-1183 [always] The app shall leave web behaviour, data and all backend contracts unchanged.

## Quality
```
Q-1170 Tag: Startup
       Scale: seconds from app open (signed in) to Families list visible on a mid-range Android
       Meter: Expo preview timing, 3 trials (emulated); physical device by human
       Must: 4
       Plan: 2 (estimate)
Q-1171 Tag: Privacy
       Scale: money figures visible to Designer / Front desk anywhere in the app
       Meter: browser-run Expo web checks per role
       Must: 0
       Plan: 0
Q-1172 Tag: Touch
       Scale: tappable controls smaller than 44×44 px or overlapping at 360×740
       Meter: Expo web emulation
       Must: 0
       Plan: 0
Q-1173 Tag: Field.Speed
       Scale: minutes to record a 3-room measurement with 3 photos unaided
       Meter: human (consultant)
       Must: 6
       Plan: 3 (estimate)
```
Physical-phone camera, WhatsApp hand-off and real-device speed checks are human-required.
