# APP2a — Mobile app catch-up (staff app, Expo)

Version: app2a (19 Dec 2026). Builds on APP1 ([../app1/requirement.md](../app1/requirement.md)) in `/app/mobile/`. Mirrors what the web gained since APP1: CAT1 categories, SPEC1 Specific pictures, INSP2 Inspiration chapter, POOL1 pool, BOOK1 book, VIBE1 Home vibe. Context: [../overview.md](../overview.md), [../plan_inspiration.md](../plan_inspiration.md) phase 10.

## Goal
Staff can run the newer meeting flow on a phone or tablet (Inspiration chapter, the book Summary, Home vibe on designs) and add site photos straight to a project, tower or flat from the phone camera.

## Owner's words
- "Mobile app catch-up; … Start with mobile app catch up" (19 Dec)
- Plan row approved 18 Dec: "Staff app: the Inspiration chapter with its 3 tabs, plus a site camera upload straight to a tower or flat with category and room."

## Decisions (root, as CTO)
- Built by e1_expo_frontend_dev in `/app/mobile/` only, using existing `/api` endpoints. No backend behaviour change; a missing endpoint is reported, not invented.
- Same roles as web: Specific uploads by Owner/Designer; Consultant/Front desk view only. Money stays hidden as in APP1. No prices anywhere in Present, Inspiration, book or Home vibe.
- Phone camera pictures are converted to JPEG on the device before upload, so HEIC never reaches the server (SPEC1 refuses HEIC). (interpreted)
- Pockets: A1 Inspiration chapter · A2 Summary book · A3 Home vibe on designs · A4 site camera upload · A5 polish + checks.

## Functional requirements
- REQ-1500 [always] The app's Present shall show the chapters in the web order: Welcome · Your home · Designs · Inspiration · Colours · Choose items · Summary.
- REQ-1501 [event] When staff open Inspiration, the app shall show three tabs: "Specific", "Inspirational", "World of Aesthetics".
- REQ-1502 [always] The Specific tab shall list the flat's resolved Specific pictures grouped by room then category, each with its provenance line (e.g. "From tower T1").
- REQ-1503 [always] The Inspirational tab shall show the flat's pool (boards and pictures) with All / Boards / Pictures views and Category, Room, Style filters, using generic source labels only.
- REQ-1504 [always] The World of Aesthetics tab shall show inspiration boards filterable by room.
- REQ-1505 [event] When staff tap any picture or board, the app shall open a full-screen viewer with swipe, pinch-zoom and a heart.
- REQ-1506 [event] When staff heart an item, the app shall save it with the same payload the web sends, so it appears in the web Summary and book.
- REQ-1507 [unwanted] If a heart fails to save, then the app shall show "Couldn't save — try again" and leave the heart un-filled.
- REQ-1508 [event] When staff open Summary, the app shall show the "Your beautiful home as imagined" book with swipeable pages and page dots, plus a List view toggle.
- REQ-1509 [unwanted] If the book cannot load, then the app shall show "Your book is taking a moment" with "Try again" and "See the list".
- REQ-1510 [event] When staff tap "Share the book", the app shall create the existing share link and open WhatsApp with it.
- REQ-1511 [event] When staff tap "Download PDF", the app shall open the existing book PDF in the device viewer or share sheet.
- REQ-1512 [always] A design's detail in Present → Designs shall show its best-match approved Home vibe board as a "Home vibe" card, and nothing when there is none.
- REQ-1513 [event] When staff tap a Home vibe card, the app shall open the tall poster full screen with vertical scroll and pinch-zoom, and its credits.
- REQ-1514 [always] A room board viewer shall show "See the whole home" only where an approved vibe board exists.
- REQ-1515 [always] The app shall offer "Site photos" to browse Projects → Towers → Flats and open that place's Specific pictures.
- REQ-1516 [event] When an Owner or Designer adds site photos, the app shall take or pick several photos, set category, room and optional level for all of them at once, and upload them to that project, tower or flat.
- REQ-1517 [always] The app shall convert every photo to JPEG (long edge ≤ 3000 px) before upload. (interpreted)
- REQ-1518 [event] When an upload finishes, the app shall show "N photos added to <place>" and the new photos in the list.
- REQ-1519 [unwanted] If an upload fails or the network drops, then the app shall keep the unsent photos with "Retry" and never create duplicates on retry.
- REQ-1520 [state] While the user is Consultant or Front desk, the app shall show Site photos read-only with "Only Owner or Designer can add photos".
- REQ-1523 [state] While the user's role cannot read studio pictures on the backend (Estimator, Publisher, finance roles), the app shall hide the Site photos menu entry. (interpreted — backend permissions are deliberately unchanged; supersedes the Estimator part of REQ-1520)
- REQ-1521 [unwanted] If camera permission is refused, then the app shall offer the gallery and explain how to allow the camera.
- REQ-1522 [always] The app shall leave web behaviour, data and every backend contract unchanged.

## Quality
```
Q-1500 Tag: Inspiration.Speed
       Scale: seconds from tapping Inspiration to first 6 pictures visible (thumbnails)
       Meter: Expo web emulation 360×740, 3 trials
       Must: 3
       Plan: 1.5 (estimate)
Q-1501 Tag: Image.Quality
       Scale: pictures shown stretched, squashed or visibly blurry in viewer or book
       Meter: browser screenshots at 390×844 and 1024×1366, by eye
       Must: 0
       Plan: 0
Q-1502 Tag: Privacy.Money
       Scale: prices or money figures visible in Present / Inspiration / book / Home vibe, or to Designer/Front desk anywhere
       Meter: per-role Expo web checks + text scan for ₹
       Must: 0
       Plan: 0
Q-1503 Tag: Privacy.Source
       Scale: other homes' real place names shown on Inspirational cards to the family view
       Meter: Expo web check on pool cards
       Must: 0
       Plan: 0
Q-1504 Tag: Upload.Integrity
       Scale: photos lost or duplicated after a failed then retried upload of 5 photos
       Meter: Expo web check with forced failure, count via API
       Must: 0
       Plan: 0
Q-1505 Tag: Touch
       Scale: tappable controls smaller than 44×44 px or overlapping at 360×740
       Meter: Expo web emulation
       Must: 0
       Plan: 0
Q-1506 Tag: Field.Upload
       Scale: minutes for a designer to add 10 site photos to a flat with category and room, unaided, on a real phone
       Meter: human
       Must: 4
       Plan: 2 (estimate)
```
Real-phone camera, HEIC conversion on iPhone, WhatsApp hand-off and real-device speed are human-required.
